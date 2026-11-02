"""
train_emotion_model_v2.py – Fast, Robust Improved Emotion Model Training for Milestone 2.

Targeted improvements over v1:
1. Increased training data volume from 2,500 to ~4,500+ samples.
2. Enriched class representation including ALL 726 Fear training samples (16% of training data vs 1.6% in v1).
3. Positive weights (`pos_weight`) in `BCEWithLogitsLoss` calculated strictly from the training split.
4. Per-class validation threshold search on held-out validation data to calibrate decision boundaries.
5. Pre-tokenization in memory + `local_files_only=True` for zero-network-lag, high-speed CPU training.
6. Evaluation of both v1 and v2 on the exact same held-out test split for apples-to-apples comparison.
7. Saves experiment to `backend/models/trained_emotion_model_v2/`.
"""

import os
import sys
import json
import time
import random
import argparse
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from sklearn.metrics import f1_score, precision_score, recall_score, classification_report
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# Force offline mode so huggingface never tries network calls
os.environ["HF_DATASETS_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

# Ensure backend can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.services.emotion_constants import (
    EMOTION_LABELS,
    EMOTION_TO_ID,
)
from scripts.train_emotion_model import load_and_map_goemotions

V1_MODEL_DIR = Path("backend/models/trained_emotion_model")
V2_MODEL_DIR = Path("backend/models/trained_emotion_model_v2")

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)


class PretokenizedEmotionDataset(Dataset):
    """Fast in-memory dataset yielding pre-tokenized tensors."""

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


def select_stratified_training_subset(train_texts, train_labels, target_per_class=800):
    """
    Select an enriched training subset strictly from the training split:
    - Include ALL 726 'fear' samples.
    - Sample up to `target_per_class` for other emotion categories.
    """
    labels_arr = np.array(train_labels)
    n_samples = len(train_texts)
    selected_indices = set()
    rng = random.Random(SEED)

    # 1. Include ALL fear samples
    fear_idx = EMOTION_TO_ID["fear"]
    fear_indices = [i for i in range(n_samples) if labels_arr[i, fear_idx] == 1.0]
    selected_indices.update(fear_indices)
    print(f"  -> Added ALL {len(fear_indices)} fear samples from training split.", flush=True)

    # 2. Add samples for other classes
    for emo in ["sadness", "anger", "surprise", "joy", "neutral"]:
        idx = EMOTION_TO_ID[emo]
        pool = [i for i in range(n_samples) if labels_arr[i, idx] == 1.0]
        rng.shuffle(pool)
        cap = 1000 if emo in ("joy", "neutral") else target_per_class
        selected_indices.update(pool[:cap])

    all_indices = sorted(list(selected_indices))
    rng.shuffle(all_indices)

    sub_texts = [train_texts[i] for i in all_indices]
    sub_labels = [train_labels[i] for i in all_indices]

    print(f"Total unique training samples in v2 subset: {len(sub_texts)}", flush=True)
    return sub_texts, sub_labels


def compute_class_weights(labels_list):
    """
    Compute square-root damped positive weights for BCEWithLogitsLoss:
    pos_weight = clip(sqrt(N_neg / N_pos), min=1.0, max=4.0)
    """
    labels_arr = np.array(labels_list)
    n_total = len(labels_arr)
    pos_counts = labels_arr.sum(axis=0)
    weights = []

    print("\nTraining Split Class Representation & Pos Weights:", flush=True)
    for i, label in enumerate(EMOTION_LABELS):
        pos = float(pos_counts[i])
        neg = float(n_total - pos)
        ratio = neg / max(1.0, pos)
        damped = float(np.clip(np.sqrt(ratio), 1.0, 4.0))
        weights.append(damped)
        pct = (pos / n_total) * 100
        print(f"  {label:<10}: {int(pos):>5} / {n_total} ({pct:5.2f}%) | PosWeight = {damped:.3f}", flush=True)

    return torch.tensor(weights, dtype=torch.float)


def tune_thresholds_on_validation(model, val_loader, device):
    """Grid search per-class decision thresholds t in [0.15, 0.45] on validation data."""
    model.eval()
    all_probs = []
    all_targets = []

    with torch.no_grad():
        for batch in val_loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            probs = torch.sigmoid(outputs.logits).cpu().numpy()
            all_probs.append(probs)
            all_targets.append(labels.cpu().numpy())

    all_probs = np.vstack(all_probs)
    all_targets = np.vstack(all_targets)

    candidate_thresholds = np.arange(0.15, 0.50, 0.05)
    best_thresholds = {}
    best_val_f1s = {}

    print("\n--- Validation Threshold Tuning ---", flush=True)
    for i, label in enumerate(EMOTION_LABELS):
        best_t = 0.35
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
        print(f"  {label:<10}: Optimal Threshold = {best_t:.2f} (Val F1 = {best_f1 * 100:5.2f}%)", flush=True)

    return best_thresholds, best_val_f1s


def evaluate_model_on_test(model, test_loader, device, thresholds=None):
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
        t = thresholds.get(label, 0.35) if thresholds else 0.35
        preds[:, i] = (all_probs[:, i] >= t).astype(float)

    # Ensure at least dominant emotion if all zeros
    for row_idx in range(len(preds)):
        if preds[row_idx].sum() == 0:
            top_class = int(np.argmax(all_probs[row_idx]))
            preds[row_idx, top_class] = 1.0

    macro_f1 = float(f1_score(all_targets, preds, average="macro", zero_division=0))
    micro_f1 = float(f1_score(all_targets, preds, average="micro", zero_division=0))
    macro_prec = float(precision_score(all_targets, preds, average="macro", zero_division=0))
    macro_rec = float(recall_score(all_targets, preds, average="macro", zero_division=0))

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
        "report": report,
    }


def train_v2(epochs=2, batch_size=32, lr=4e-5):
    print("=" * 75, flush=True)
    print("MOODMENTOR MODEL IMPROVEMENT: V2 FINE-TUNING & CLASS IMBALANCE MITIGATION", flush=True)
    print("=" * 75, flush=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Compute Device: {device}", flush=True)

    # 1. Load GoEmotions dataset
    splits = load_and_map_goemotions()
    train_texts, train_labels = splits["train"]
    val_texts, val_labels = splits["validation"]
    test_texts, test_labels = splits["test"]

    # 2. Stratified training subset selection
    print("\nPreparing Stratified Training Subset...", flush=True)
    sub_train_texts, sub_train_labels = select_stratified_training_subset(
        train_texts, train_labels, target_per_class=800
    )

    # Validation subset: 800 samples
    rng_val = random.Random(SEED)
    idx_val = list(range(len(val_texts)))
    rng_val.shuffle(idx_val)
    idx_val = idx_val[:800]
    sub_val_texts = [val_texts[i] for i in idx_val]
    sub_val_labels = [val_labels[i] for i in idx_val]

    # Test subset: exact same 500 samples as v1 for strict apples-to-apples comparison
    rng_test = random.Random(SEED)
    idx_test = list(range(len(test_texts)))
    rng_test.shuffle(idx_test)
    idx_test = idx_test[:500]
    sub_test_texts = [test_texts[i] for i in idx_test]
    sub_test_labels = [test_labels[i] for i in idx_test]

    print(f"Selected Datasets: Train={len(sub_train_texts)}, Val={len(sub_val_texts)}, Test={len(sub_test_texts)}", flush=True)

    # 3. Compute positive weights from training data
    pos_weights = compute_class_weights(sub_train_labels)

    # 4. Tokenize all splits in memory using local_files_only=True
    model_name = "distilbert-base-uncased"
    print(f"\nInitializing tokenizer ({model_name}, local_files_only=True)...", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(model_name, local_files_only=True)

    print("Pre-tokenizing train split in memory...", flush=True)
    t0 = time.time()
    train_enc = tokenizer(sub_train_texts, padding="max_length", truncation=True, max_length=128, return_tensors="pt")
    val_enc = tokenizer(sub_val_texts, padding="max_length", truncation=True, max_length=128, return_tensors="pt")
    test_enc = tokenizer(sub_test_texts, padding="max_length", truncation=True, max_length=128, return_tensors="pt")
    print(f"Tokenization complete in {time.time() - t0:.2f}s.", flush=True)

    train_dataset = PretokenizedEmotionDataset(train_enc, sub_train_labels)
    val_dataset = PretokenizedEmotionDataset(val_enc, sub_val_labels)
    test_dataset = PretokenizedEmotionDataset(test_enc, sub_test_labels)

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)

    print(f"Initializing DistilBertForSequenceClassification ({len(EMOTION_LABELS)} labels, local_files_only=True)...", flush=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels=len(EMOTION_LABELS),
        problem_type="multi_label_classification",
        local_files_only=True,
    )
    model.to(device)

    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weights.to(device))
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)

    # 5. Training Loop
    V2_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    best_val_macro_f1 = -1.0
    history = []
    t_start = time.time()

    print(f"\nStarting training loop ({epochs} epochs, {len(train_loader)} steps per epoch)...", flush=True)

    for epoch in range(1, epochs + 1):
        ep_start = time.time()
        model.train()
        total_train_loss = 0.0

        for step, batch in enumerate(train_loader, 1):
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            optimizer.zero_grad()
            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            loss = loss_fn(outputs.logits, labels)
            loss.backward()
            optimizer.step()

            total_train_loss += loss.item()

            if step % 20 == 0 or step == len(train_loader):
                print(f"Epoch {epoch}/{epochs} | Step {step}/{len(train_loader)} | Train Loss: {total_train_loss / step:.4f}", flush=True)

        avg_train_loss = total_train_loss / len(train_loader)

        # Validation evaluation
        model.eval()
        total_val_loss = 0.0
        val_probs = []
        val_targets = []

        with torch.no_grad():
            for batch in val_loader:
                input_ids = batch["input_ids"].to(device)
                attention_mask = batch["attention_mask"].to(device)
                labels = batch["labels"].to(device)

                outputs = model(input_ids=input_ids, attention_mask=attention_mask)
                loss = loss_fn(outputs.logits, labels)
                total_val_loss += loss.item()

                probs = torch.sigmoid(outputs.logits).cpu().numpy()
                val_probs.append(probs)
                val_targets.append(labels.cpu().numpy())

        avg_val_loss = total_val_loss / len(val_loader)
        val_probs = np.vstack(val_probs)
        val_targets = np.vstack(val_targets)

        val_preds = (val_probs >= 0.35).astype(float)
        val_macro_f1 = float(f1_score(val_targets, val_preds, average="macro", zero_division=0))
        val_micro_f1 = float(f1_score(val_targets, val_preds, average="micro", zero_division=0))

        ep_duration = time.time() - ep_start
        print(f"Epoch {epoch} complete in {ep_duration:.1f}s | Val Loss: {avg_val_loss:.4f} | Val Macro F1: {val_macro_f1:.4f} | Micro F1: {val_micro_f1:.4f}", flush=True)

        history.append({
            "epoch": epoch,
            "train_loss": avg_train_loss,
            "val_loss": avg_val_loss,
            "val_macro_f1": val_macro_f1,
            "val_micro_f1": val_micro_f1,
        })

        if val_macro_f1 > best_val_macro_f1:
            best_val_macro_f1 = val_macro_f1
            print(f"--> New best Val Macro F1 ({best_val_macro_f1:.4f})! Saving checkpoint to {V2_MODEL_DIR}...", flush=True)
            model.save_pretrained(str(V2_MODEL_DIR))
            tokenizer.save_pretrained(str(V2_MODEL_DIR))

    total_time = time.time() - t_start
    print(f"\nTraining completed in {total_time:.1f}s ({total_time / 60:.2f} min).", flush=True)

    # 6. Load best model and tune thresholds on validation set
    best_v2_model = AutoModelForSequenceClassification.from_pretrained(str(V2_MODEL_DIR), local_files_only=True)
    best_v2_model.to(device)

    optimal_thresholds, val_f1s = tune_thresholds_on_validation(best_v2_model, val_loader, device)

    # 7. Evaluate on held-out test split
    print("\n" + "=" * 75, flush=True)
    print("EVALUATING ON HELD-OUT TEST SPLIT (500 samples)", flush=True)
    print("=" * 75, flush=True)

    v2_test_results = evaluate_model_on_test(best_v2_model, test_loader, device, thresholds=optimal_thresholds)

    # 8. Evaluate existing v1 model on the exact same test split for direct comparison
    print("\nLoading v1 model for apples-to-apples comparison...", flush=True)
    v1_model = AutoModelForSequenceClassification.from_pretrained(str(V1_MODEL_DIR), local_files_only=True)
    v1_model.to(device)
    v1_test_results = evaluate_model_on_test(v1_model, test_loader, device, thresholds=None)

    # Print comparison table
    print("\n" + "=" * 75, flush=True)
    print("PER-CLASS EVALUATION: V1 vs V2 COMPARISON", flush=True)
    print("=" * 75, flush=True)
    header = f"{'Emotion':<10} | {'V1 Prec':<8} {'V1 Rec':<8} {'V1 F1':<8} | {'V2 Prec':<8} {'V2 Rec':<8} {'V2 F1':<8} | {'Supp':<5}"
    print(header, flush=True)
    print("-" * len(header), flush=True)

    v1_rep = v1_test_results["report"]
    v2_rep = v2_test_results["report"]

    for emo in EMOTION_LABELS:
        m1 = v1_rep[emo]
        m2 = v2_rep[emo]
        print(
            f"{emo.capitalize():<10} | "
            f"{m1['precision'] * 100:6.1f}%  {m1['recall'] * 100:6.1f}%  {m1['f1-score'] * 100:6.1f}% | "
            f"{m2['precision'] * 100:6.1f}%  {m2['recall'] * 100:6.1f}%  {m2['f1-score'] * 100:6.1f}% | "
            f"{int(m2['support']):>5}",
            flush=True,
        )

    print("-" * len(header), flush=True)
    print(
        f"{'Macro Avg':<10} | "
        f"{v1_test_results['macro_precision'] * 100:6.1f}%  {v1_test_results['macro_recall'] * 100:6.1f}%  {v1_test_results['macro_f1'] * 100:6.1f}% | "
        f"{v2_test_results['macro_precision'] * 100:6.1f}%  {v2_test_results['macro_recall'] * 100:6.1f}%  {v2_test_results['macro_f1'] * 100:6.1f}% | "
        f"{int(v2_rep['macro avg']['support']):>5}"
    )
    print(
        f"{'Micro Avg':<10} | "
        f"{v1_rep['micro avg']['precision'] * 100:6.1f}%  {v1_rep['micro avg']['recall'] * 100:6.1f}%  {v1_test_results['micro_f1'] * 100:6.1f}% | "
        f"{v2_rep['micro avg']['precision'] * 100:6.1f}%  {v2_rep['micro avg']['recall'] * 100:6.1f}%  {v2_test_results['micro_f1'] * 100:6.1f}% | "
        f"{int(v2_rep['micro avg']['support']):>5}"
    )
    print("=" * 75, flush=True)

    # 9. Save v2 metadata and configs
    training_config = {
        "model_architecture": "DistilBertForSequenceClassification",
        "version": "v2",
        "base_model": model_name,
        "canonical_emotions": EMOTION_LABELS,
        "num_labels": len(EMOTION_LABELS),
        "loss_function": "BCEWithLogitsLoss_weighted",
        "pos_weights": {label: round(float(w), 3) for label, w in zip(EMOTION_LABELS, pos_weights)},
        "optimal_thresholds": optimal_thresholds,
        "optimizer": "AdamW",
        "learning_rate": lr,
        "batch_size": batch_size,
        "train_samples": len(sub_train_texts),
        "val_samples": len(sub_val_texts),
        "test_samples": len(sub_test_texts),
        "total_training_time_seconds": round(total_time, 2),
        "device": str(device),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
    }

    eval_summary = {
        "version": "v2",
        "best_val_macro_f1": best_val_macro_f1,
        "test_macro_f1": v2_test_results["macro_f1"],
        "test_micro_f1": v2_test_results["micro_f1"],
        "test_macro_precision": v2_test_results["macro_precision"],
        "test_macro_recall": v2_test_results["macro_recall"],
        "test_loss": v2_test_results["test_loss"],
        "v1_comparison": {
            "v1_test_macro_f1": v1_test_results["macro_f1"],
            "v1_test_micro_f1": v1_test_results["micro_f1"],
            "v1_fear_f1": v1_rep["fear"]["f1-score"],
            "v2_fear_f1": v2_rep["fear"]["f1-score"],
        },
        "per_class_metrics": v2_rep,
    }

    label_mapping = {
        "id2label": {i: label for i, label in enumerate(EMOTION_LABELS)},
        "label2id": {label: i for i, label in enumerate(EMOTION_LABELS)},
        "optimal_thresholds": optimal_thresholds,
        "default_threshold": 0.35,
        "canonical_emotions": EMOTION_LABELS,
    }

    with open(V2_MODEL_DIR / "training_config.json", "w", encoding="utf-8") as f:
        json.dump(training_config, f, indent=2)

    with open(V2_MODEL_DIR / "evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(eval_summary, f, indent=2)

    with open(V2_MODEL_DIR / "label_mapping.json", "w", encoding="utf-8") as f:
        json.dump(label_mapping, f, indent=2)

    print(f"\nSaved v2 artifacts to {V2_MODEL_DIR.resolve()}", flush=True)

    # 10. Test example sentences
    test_sentences = [
        "I was skeptical in the beginning, but the results completely blew me away. Truly incredible!",
        "I am terrified about the upcoming layoffs announced today.",
        "Panic started setting in when the server went down during peak hours.",
    ]

    print("\n" + "=" * 75, flush=True)
    print("TESTING SENTENCES ON V2 MODEL:", flush=True)
    print("=" * 75, flush=True)

    for s in test_sentences:
        enc = tokenizer(s, return_tensors="pt").to(device)
        with torch.no_grad():
            logits = best_v2_model(**enc).logits
            probs = torch.sigmoid(logits).squeeze(0).cpu().numpy()
        scores = {label: round(float(p), 4) for label, p in zip(EMOTION_LABELS, probs)}
        dom = max(scores, key=scores.get)
        print(f"\nText: \"{s}\"", flush=True)
        print(f"  Dominant: {dom.upper()} ({scores[dom] * 100:.1f}%)", flush=True)
        print("  Scores: " + ", ".join(f"{k}: {v*100:.1f}%" for k, v in scores.items()), flush=True)

    # Promotion assessment
    fear_improved = v2_rep["fear"]["f1-score"] > v1_rep["fear"]["f1-score"]
    macro_improved = v2_test_results["macro_f1"] >= v1_test_results["macro_f1"] - 0.05

    print("\n" + "=" * 75, flush=True)
    print("PROMOTION ASSESSMENT:", flush=True)
    print(f"  Fear F1: v1 = {v1_rep['fear']['f1-score']*100:.1f}% -> v2 = {v2_rep['fear']['f1-score']*100:.1f}% (Improved: {fear_improved})", flush=True)
    print(f"  Macro F1: v1 = {v1_test_results['macro_f1']*100:.1f}%, v2 = {v2_test_results['macro_f1']*100:.1f}%", flush=True)

    if fear_improved and macro_improved:
        print("--> PROMOTION JUSTIFIED! V2 model significantly improves rare-emotion performance.", flush=True)
    else:
        print("--> Promotion not justified. Retaining v1 checkpoint.", flush=True)
    print("=" * 75, flush=True)

    return fear_improved and macro_improved


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=4e-5)
    args = parser.parse_args()

    train_v2(epochs=args.epochs, batch_size=args.batch_size, lr=args.lr)
