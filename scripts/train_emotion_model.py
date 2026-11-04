"""
train_emotion_model.py – DistilBERT Fine-Tuning, Threshold Calibration, and Benchmark Evaluation for MoodMentor.

Experiment: Multi-Label Focal Loss Fine-Tuning & Minority Oversampling
- Model base: backend/models/trained_emotion_model (warm-started checkpoint)
- Focal Loss (gamma=1.5) to directly penalize borderline ambiguity between Sadness/Surprise and Neutral
- 100% of all train Sadness (3,263) and 2x oversampled Fear (1,452)
- Learning rate = 1.5e-5 with AdamW and linear warmup
- Decision thresholds calibrated strictly on validation split
- Untouched held-out 500-sample test benchmark
"""

import os
import sys
import json
import time
import random
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    classification_report,
    accuracy_score,
    hamming_loss,
)
from transformers import AutoTokenizer, AutoModelForSequenceClassification, get_linear_schedule_with_warmup
from datasets import Dataset as HFDataset

# Enforce strict offline execution
os.environ["HF_DATASETS_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
torch.set_num_threads(12)

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.services.emotion_constants import (
    EMOTION_LABELS,
    EMOTION_TO_ID,
    GOEMOTIONS_MAPPING,
)

OUTPUT_DIR = ROOT_DIR / "backend" / "models" / "trained_emotion_model"
BASE_MODEL_NAME = "distilbert-base-uncased"
ARROW_CACHE_DIR = Path(r"D:\hf_cache\datasets\google-research-datasets___go_emotions\simplified\0.0.0\add492243ff905527e67aeb8b80c082af02207c3")

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)


class MultiLabelFocalLoss(nn.Module):
    """Multi-label Focal Loss to focus gradients on hard/borderline emotion examples."""

    def __init__(self, gamma=1.5, pos_weight=None):
        super().__init__()
        self.gamma = gamma
        self.pos_weight = pos_weight

    def forward(self, logits, targets):
        bce = F.binary_cross_entropy_with_logits(
            logits, targets, reduction="none", pos_weight=self.pos_weight
        )
        probs = torch.sigmoid(logits)
        p_t = probs * targets + (1.0 - probs) * (1.0 - targets)
        focal_factor = (1.0 - p_t) ** self.gamma
        loss = focal_factor * bce
        return loss.mean()


class PretokenizedEmotionDataset(Dataset):
    """Memory-resident pre-tokenized tensor dataset."""

    def __init__(self, encodings, labels):
        self.input_ids = encodings["input_ids"]
        self.attention_mask = encodings["attention_mask"]
        self.labels = torch.tensor(labels, dtype=torch.float)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        return {
            "input_ids": self.input_ids[idx],
            "attention_mask": self.attention_mask[idx],
            "labels": self.labels[idx],
        }


def load_goemotions_direct():
    """Load train, validation, and test splits directly from local arrow files."""
    print("Loading GoEmotions from local Arrow cache...")
    raw_splits = {}
    for s in ["train", "validation", "test"]:
        p = ARROW_CACHE_DIR / f"go_emotions-{s}.arrow"
        if not p.exists():
            raise FileNotFoundError(f"Missing arrow file: {p}")
        raw_splits[s] = HFDataset.from_file(str(p))

    raw_label_names = raw_splits["train"].features["labels"].feature.names

    raw_to_canon = {}
    for idx, raw_name in enumerate(raw_label_names):
        canon_name = GOEMOTIONS_MAPPING.get(raw_name, "neutral")
        raw_to_canon[idx] = EMOTION_TO_ID[canon_name]

    splits = {}
    for s_name in ["train", "validation", "test"]:
        texts = []
        labels = []
        for row in raw_splits[s_name]:
            t = row["text"].strip()
            if not t:
                continue
            vec = [0.0] * len(EMOTION_LABELS)
            for raw_idx in row["labels"]:
                vec[raw_to_canon[raw_idx]] = 1.0
            if sum(vec) == 0.0:
                vec[EMOTION_TO_ID["neutral"]] = 1.0
            texts.append(t)
            labels.append(vec)
        splits[s_name] = (texts, labels)
        print(f"  -> Mapped {s_name}: {len(texts)} samples")

    return splits


def select_focal_training_subset(train_texts, train_labels, seed=SEED):
    """
    Select an expanded, focused training subset:
    - 100% of fear samples (726 samples) with 2x oversampling (1,452 samples)
    - 100% of all sadness samples (3,263 samples)
    - 3,500 samples for anger, surprise, joy, neutral
    Total unique samples: ~14,500.
    """
    labels_arr = np.array(train_labels)
    n = len(train_texts)
    selected_indices = []
    rng = random.Random(seed)

    # 1. Fear (oversample rare class 2x)
    fear_idx = EMOTION_TO_ID["fear"]
    fear_indices = [i for i in range(n) if labels_arr[i, fear_idx] == 1.0]
    selected_indices.extend(fear_indices)
    selected_indices.extend(fear_indices)  # 2x oversampling
    print(f"  -> Selected all {len(fear_indices)} fear samples (2x oversampled to {len(fear_indices)*2}).")

    # 2. All sadness (100% representation)
    sadness_idx = EMOTION_TO_ID["sadness"]
    sadness_indices = [i for i in range(n) if labels_arr[i, sadness_idx] == 1.0]
    selected_indices.extend(sadness_indices)
    print(f"  -> Selected all {len(sadness_indices)} sadness samples.")

    # 3. Add medium/large classes
    for emo, cap in [
        ("anger", 3500),
        ("surprise", 3500),
        ("joy", 3500),
        ("neutral", 3500),
    ]:
        idx = EMOTION_TO_ID[emo]
        pool = [i for i in range(n) if labels_arr[i, idx] == 1.0]
        rng.shuffle(pool)
        selected_indices.extend(pool[:cap])
        print(f"  -> Selected {min(len(pool), cap)} samples for {emo} (pool size: {len(pool)}).")

    rng.shuffle(selected_indices)

    sub_texts = [train_texts[i] for i in selected_indices]
    sub_labels = [train_labels[i] for i in selected_indices]
    print(f"Total samples in training set (including oversampled fear): {len(sub_texts)}")
    return sub_texts, sub_labels


def compute_damped_class_weights(labels_list, max_weight=1.4):
    """Compute damped positive weights to balance recall without collapsing precision."""
    labels_arr = np.array(labels_list)
    n = len(labels_arr)
    pos = labels_arr.sum(axis=0)
    weights = []

    print("\nClass Distribution & Damped Positive Weights in Training Set:")
    for i, label in enumerate(EMOTION_LABELS):
        p_count = float(pos[i])
        n_count = float(n - p_count)
        ratio = n_count / max(1.0, p_count)
        w = float(np.clip(np.sqrt(ratio) * 0.60, 1.0, max_weight))
        weights.append(w)
        pct = (p_count / n) * 100
        print(f"  {label:<10}: {int(p_count):>5} / {n} ({pct:5.2f}%) | PosWeight = {w:.3f}")

    return torch.tensor(weights, dtype=torch.float)


def tune_thresholds_on_validation(model, val_loader, device):
    """Fine-grained threshold grid search on validation data only."""
    model.eval()
    all_probs = []
    all_targets = []

    with torch.no_grad():
        for batch in val_loader:
            outputs = model(
                input_ids=batch["input_ids"].to(device),
                attention_mask=batch["attention_mask"].to(device),
            )
            probs = torch.sigmoid(outputs.logits).cpu().numpy()
            all_probs.append(probs)
            all_targets.append(batch["labels"].cpu().numpy())

    all_probs = np.vstack(all_probs)
    all_targets = np.vstack(all_targets)

    candidate_thresholds = np.arange(0.20, 0.70, 0.02)
    best_thresholds = {}
    best_val_f1s = {}

    print("\n--- Validation Threshold Grid Search ---")
    for i, label in enumerate(EMOTION_LABELS):
        best_t = 0.40
        best_f1 = -1.0
        y_true = all_targets[:, i]

        for t in candidate_thresholds:
            y_pred = (all_probs[:, i] >= t).astype(float)
            score = f1_score(y_true, y_pred, zero_division=0)
            if score > best_f1:
                best_f1 = score
                best_t = round(float(t), 2)

        best_thresholds[label] = best_t
        best_val_f1s[label] = round(float(best_f1), 4)
        print(f"  {label:<10}: Optimal Threshold = {best_t:.2f} (Val F1 = {best_f1 * 100:5.2f}%)")

    return best_thresholds, best_val_f1s


def evaluate_on_test(model, test_loader, device, thresholds=None):
    """Evaluate model on held-out test split."""
    model.eval()
    all_probs = []
    all_targets = []
    total_loss = 0.0
    loss_fn = nn.BCEWithLogitsLoss()

    with torch.no_grad():
        for batch in test_loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            loss = loss_fn(outputs.logits, labels)
            total_loss += loss.item()

            probs = torch.sigmoid(outputs.logits).cpu().numpy()
            all_probs.append(probs)
            all_targets.append(labels.cpu().numpy())

    all_probs = np.vstack(all_probs)
    all_targets = np.vstack(all_targets)
    avg_loss = total_loss / len(test_loader)

    preds = np.zeros_like(all_probs)
    for i, label in enumerate(EMOTION_LABELS):
        t = thresholds.get(label, 0.40) if thresholds else 0.40
        preds[:, i] = (all_probs[:, i] >= t).astype(float)

    for row_idx in range(len(preds)):
        if preds[row_idx].sum() == 0:
            top_class = int(np.argmax(all_probs[row_idx]))
            preds[row_idx, top_class] = 1.0

    macro_f1 = float(f1_score(all_targets, preds, average="macro", zero_division=0))
    micro_f1 = float(f1_score(all_targets, preds, average="micro", zero_division=0))
    macro_prec = float(precision_score(all_targets, preds, average="macro", zero_division=0))
    macro_rec = float(recall_score(all_targets, preds, average="macro", zero_division=0))

    exact_match_acc = float(accuracy_score(all_targets, preds))
    h_loss = float(hamming_loss(all_targets, preds))

    report = classification_report(
        all_targets,
        preds,
        target_names=EMOTION_LABELS,
        output_dict=True,
        zero_division=0,
    )

    return {
        "test_loss": avg_loss,
        "macro_f1": macro_f1,
        "micro_f1": micro_f1,
        "macro_precision": macro_prec,
        "macro_recall": macro_rec,
        "exact_match_accuracy": exact_match_acc,
        "hamming_loss": h_loss,
        "report": report,
        "probabilities": all_probs,
        "targets": all_targets,
        "predictions": preds,
    }


def perform_error_analysis(targets, preds, probs, texts):
    """Analyze confusion pairs and notable error patterns."""
    analysis = {"confusion_pairs": {}, "notable_errors": []}
    counts = {}

    for i in range(len(targets)):
        true_emotions = [EMOTION_LABELS[j] for j in range(len(EMOTION_LABELS)) if targets[i, j] == 1.0]
        pred_emotions = [EMOTION_LABELS[j] for j in range(len(EMOTION_LABELS)) if preds[i, j] == 1.0]

        if set(true_emotions) != set(pred_emotions):
            for t_emo in true_emotions:
                for p_emo in pred_emotions:
                    if t_emo != p_emo:
                        pair = f"{t_emo} -> {p_emo}"
                        counts[pair] = counts.get(pair, 0) + 1

            if len(analysis["notable_errors"]) < 10:
                analysis["notable_errors"].append({
                    "text": texts[i],
                    "true_emotions": true_emotions,
                    "pred_emotions": pred_emotions,
                    "scores": {EMOTION_LABELS[j]: round(float(probs[i, j]), 4) for j in range(len(EMOTION_LABELS))},
                })

    sorted_pairs = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    analysis["confusion_pairs"] = dict(sorted_pairs[:10])
    return analysis


def run_experiment(lr=1.5e-5, epochs=2, batch_size=32, max_len=50, weight_decay=0.02,
                   gamma=1.5, max_pos_weight=1.4, output_checkpoint_dir=OUTPUT_DIR):
    print("=" * 80)
    print("MOODMENTOR MODEL IMPROVEMENT: FOCAL LOSS FINE-TUNING EXPERIMENT")
    print(f"Hyperparameters: epochs={epochs}, lr={lr}, batch_size={batch_size}, max_len={max_len}, weight_decay={weight_decay}, gamma={gamma}")
    print("=" * 80)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Compute Device: {device} (PyTorch threads: {torch.get_num_threads()})")

    # 1. Load Data
    splits = load_goemotions_direct()
    train_texts, train_labels = splits["train"]
    val_texts, val_labels = splits["validation"]
    test_texts, test_labels = splits["test"]

    # 2. Select Subsets
    sub_train_texts, sub_train_labels = select_focal_training_subset(train_texts, train_labels, seed=SEED)

    # Fixed 800 val samples
    rng_val = random.Random(SEED)
    val_idx = list(range(len(val_texts)))
    rng_val.shuffle(val_idx)
    sub_val_texts = [val_texts[i] for i in val_idx[:800]]
    sub_val_labels = [val_labels[i] for i in val_idx[:800]]

    # Untouched 500 test samples (seed 42)
    rng_test = random.Random(SEED)
    test_idx = list(range(len(test_texts)))
    rng_test.shuffle(test_idx)
    sub_test_texts = [test_texts[i] for i in test_idx[:500]]
    sub_test_labels = [test_labels[i] for i in test_idx[:500]]

    print(f"\nDataset Partitions: Train={len(sub_train_texts)}, Val={len(sub_val_texts)}, Test={len(sub_test_texts)}")

    # 3. Class weights & Focal loss
    pos_weights = compute_damped_class_weights(sub_train_labels, max_weight=max_pos_weight)
    loss_fn = MultiLabelFocalLoss(gamma=gamma, pos_weight=pos_weights.to(device))

    # 4. Tokenization
    print(f"\nInitializing tokenizer ({OUTPUT_DIR}, local_files_only=True)...")
    tokenizer = AutoTokenizer.from_pretrained(str(OUTPUT_DIR), local_files_only=True)

    print(f"Pre-tokenizing datasets in memory (max_len={max_len})...")
    t0 = time.time()
    train_enc = tokenizer(sub_train_texts, padding="max_length", truncation=True, max_length=max_len, return_tensors="pt")
    val_enc = tokenizer(sub_val_texts, padding="max_length", truncation=True, max_length=max_len, return_tensors="pt")
    test_enc = tokenizer(sub_test_texts, padding="max_length", truncation=True, max_length=max_len, return_tensors="pt")
    print(f"Tokenization completed in {time.time() - t0:.2f}s.")

    train_dataset = PretokenizedEmotionDataset(train_enc, sub_train_labels)
    val_dataset = PretokenizedEmotionDataset(val_enc, sub_val_labels)
    test_dataset = PretokenizedEmotionDataset(test_enc, sub_test_labels)

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)

    # 5. Initialize Model from current trained checkpoint
    print(f"Loading warm model from {OUTPUT_DIR}...")
    model = AutoModelForSequenceClassification.from_pretrained(
        str(OUTPUT_DIR),
        num_labels=len(EMOTION_LABELS),
        problem_type="multi_label_classification",
        local_files_only=True,
    )
    model.to(device)

    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    total_steps = len(train_loader) * epochs
    warmup_steps = int(total_steps * 0.10)
    scheduler = get_linear_schedule_with_warmup(optimizer, num_warmup_steps=warmup_steps, num_training_steps=total_steps)

    output_checkpoint_dir.mkdir(parents=True, exist_ok=True)
    best_val_macro_f1 = -1.0
    best_epoch = 1
    t_start = time.time()
    training_history = []

    print(f"\nStarting Focal Training Loop: {epochs} epochs, {len(train_loader)} steps per epoch, total {total_steps} steps...")

    for epoch in range(1, epochs + 1):
        ep_t0 = time.time()
        model.train()
        train_loss = 0.0

        for step, batch in enumerate(train_loader, 1):
            optimizer.zero_grad()
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            loss = loss_fn(outputs.logits, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()

            train_loss += loss.item()
            if step % 50 == 0 or step == len(train_loader):
                elapsed = time.time() - ep_t0
                print(f"  [Epoch {epoch}/{epochs} | Step {step}/{len(train_loader)}] Focal Loss: {loss.item():.4f} (Avg: {train_loss / step:.4f}) in {elapsed:.1f}s", flush=True)

        avg_train_loss = train_loss / len(train_loader)

        # Validation Threshold Tuning & Metric Calculation
        print(f"\nEvaluating on validation set after Epoch {epoch}...")
        val_thresholds, val_f1s = tune_thresholds_on_validation(model, val_loader, device)
        val_macro_f1 = float(np.mean(list(val_f1s.values())))
        ep_duration = time.time() - ep_t0

        print(f"Epoch {epoch} Summary: Train Focal Loss = {avg_train_loss:.4f} | Val Macro F1 = {val_macro_f1 * 100:.2f}% | Duration = {ep_duration:.1f}s", flush=True)

        training_history.append({
            "epoch": epoch,
            "train_loss": round(avg_train_loss, 4),
            "val_macro_f1": round(val_macro_f1, 4),
            "val_per_class_f1": val_f1s,
            "val_thresholds": val_thresholds,
            "duration_seconds": round(ep_duration, 1),
        })

        if val_macro_f1 > best_val_macro_f1:
            best_val_macro_f1 = val_macro_f1
            best_epoch = epoch
            print(f"  >>> Best validation Macro F1 achieved ({val_macro_f1 * 100:.2f}%). Saving checkpoint...")
            model.save_pretrained(str(output_checkpoint_dir))
            tokenizer.save_pretrained(str(output_checkpoint_dir))

            with open(output_checkpoint_dir / "label_mapping.json", "w", encoding="utf-8") as f:
                json.dump({
                    "canonical_emotions": EMOTION_LABELS,
                    "optimal_thresholds": val_thresholds,
                    "validation_f1": val_f1s,
                    "best_epoch": best_epoch,
                }, f, indent=2)

    total_time = time.time() - t_start
    print(f"\nTraining completed in {total_time:.1f}s ({total_time / 60:.2f} mins). Best epoch: {best_epoch} with Val Macro F1: {best_val_macro_f1 * 100:.2f}%.")

    # 6. Final Evaluation on Held-Out Test Set using Best Saved Model
    print("\n" + "=" * 80)
    print("FINAL HELD-OUT TEST EVALUATION (500 Samples)")
    print("=" * 80)

    best_model = AutoModelForSequenceClassification.from_pretrained(str(output_checkpoint_dir), local_files_only=True)
    best_model.to(device)

    with open(output_checkpoint_dir / "label_mapping.json", "r", encoding="utf-8") as f:
        mdata = json.load(f)
        optimal_t = mdata.get("optimal_thresholds", {})

    test_res = evaluate_on_test(best_model, test_loader, device, thresholds=optimal_t)

    print(f"\nFinal Test Set Results:")
    print(f"  Test Loss:                {test_res['test_loss']:.4f}")
    print(f"  Test Macro F1:            {test_res['macro_f1'] * 100:.2f}%")
    print(f"  Test Micro F1:            {test_res['micro_f1'] * 100:.2f}%")
    print(f"  Test Macro Precision:     {test_res['macro_precision'] * 100:.2f}%")
    print(f"  Test Macro Recall:        {test_res['macro_recall'] * 100:.2f}%")
    print(f"  Exact-Match Accuracy:     {test_res['exact_match_accuracy'] * 100:.2f}%")
    print(f"  Hamming Loss:             {test_res['hamming_loss']:.4f}")

    print("\nPer-Class Breakdown:")
    for label in EMOTION_LABELS:
        m = test_res["report"][label]
        print(f"  {label:<10} | Precision: {m['precision'] * 100:5.1f}% | Recall: {m['recall'] * 100:5.1f}% | F1: {m['f1-score'] * 100:5.1f}% | Support: {int(m['support'])}")

    error_info = perform_error_analysis(
        test_res["targets"],
        test_res["predictions"],
        test_res["probabilities"],
        sub_test_texts,
    )

    print("\nTop Confusion Pairs:")
    for pair, count in error_info["confusion_pairs"].items():
        print(f"  {pair}: {count} occurrences")

    summary = {
        "base_model": BASE_MODEL_NAME,
        "best_epoch": best_epoch,
        "best_val_macro_f1": best_val_macro_f1,
        "test_macro_f1": test_res["macro_f1"],
        "test_micro_f1": test_res["micro_f1"],
        "test_macro_precision": test_res["macro_precision"],
        "test_macro_recall": test_res["macro_recall"],
        "exact_match_accuracy": test_res["exact_match_accuracy"],
        "hamming_loss": test_res["hamming_loss"],
        "test_loss": test_res["test_loss"],
        "per_class_metrics": test_res["report"],
        "optimal_thresholds": optimal_t,
        "error_analysis": error_info,
        "training_history": training_history,
        "total_training_time_seconds": round(total_time, 1),
    }

    with open(output_checkpoint_dir / "evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    with open(ROOT_DIR / "evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    train_cfg = {
        "model_architecture": "DistilBertForSequenceClassification",
        "base_model": BASE_MODEL_NAME,
        "canonical_emotions": EMOTION_LABELS,
        "num_labels": len(EMOTION_LABELS),
        "loss_function": "MultiLabelFocalLoss",
        "gamma": gamma,
        "pos_weights": {label: round(float(pos_weights[i]), 3) for i, label in enumerate(EMOTION_LABELS)},
        "optimal_thresholds": optimal_t,
        "optimizer": "AdamW",
        "learning_rate": lr,
        "batch_size": batch_size,
        "max_length": max_len,
        "weight_decay": weight_decay,
        "train_samples": len(sub_train_texts),
        "val_samples": len(sub_val_texts),
        "test_samples": len(sub_test_texts),
        "total_training_time_seconds": round(total_time, 1),
        "device": str(device),
        "random_seed": SEED,
    }

    with open(output_checkpoint_dir / "training_config.json", "w", encoding="utf-8") as f:
        json.dump(train_cfg, f, indent=2)

    print(f"\nAll model artifacts successfully saved to: {output_checkpoint_dir.resolve()}")
    return summary


if __name__ == "__main__":
    run_experiment(lr=1.5e-5, epochs=2, batch_size=32, max_len=50, weight_decay=0.02, gamma=1.5)
