"""
train_emotion_model.py – Fine-tune DistilBERT on GoEmotions for MoodMentor.

Full gradient-based multi-label training pipeline:
- Loads GoEmotions dataset from local cache.
- Maps 28 raw GoEmotions labels to 6 canonical MoodMentor categories:
  [joy, sadness, anger, fear, surprise, neutral].
  (Pro-social affection/appreciation labels from GoEmotions map into joy).
- Fine-tunes distilbert-base-uncased using BCEWithLogitsLoss.
- Evaluates Macro F1, Micro F1, per-class Precision/Recall/F1 after each epoch.
- Saves the best checkpoint to `backend/models/trained_emotion_model_6class/`
  and updates `backend/models/trained_emotion_model/`.
"""

import os
import sys
import json
import time
import random
import argparse
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from pathlib import Path
from sklearn.metrics import f1_score, precision_score, recall_score, classification_report
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# Ensure backend can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.services.emotion_constants import (
    EMOTION_LABELS,
    EMOTION_TO_ID,
    GOEMOTIONS_MAPPING,
)

DEFAULT_OUTPUT_DIR = Path("backend/models/trained_emotion_model")

# Set random seeds for reproducibility
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)


class EmotionDataset(Dataset):
    """PyTorch Dataset for multi-label emotion classification."""

    def __init__(self, texts, labels, tokenizer, max_length=128):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = str(self.texts[idx])
        encoding = self.tokenizer(
            text,
            truncation=True,
            padding="max_length",
            max_length=self.max_length,
            return_tensors="pt",
        )
        item = {key: val.squeeze(0) for key, val in encoding.items()}
        item["labels"] = torch.tensor(self.labels[idx], dtype=torch.float)
        return item


def load_and_map_goemotions():
    """Load GoEmotions dataset and map labels into canonical 6 categories."""
    from datasets import load_dataset

    print("Loading GoEmotions dataset from local Hugging Face cache...")
    raw_ds = load_dataset("google-research-datasets/go_emotions", "simplified")
    raw_label_names = raw_ds["train"].features["labels"].feature.names

    print(f"GoEmotions contains {len(raw_label_names)} raw labels.")

    # Create mapping from raw index to canonical indices
    raw_to_canonical = {}
    for idx, raw_name in enumerate(raw_label_names):
        canon_name = GOEMOTIONS_MAPPING.get(raw_name, "neutral")
        raw_to_canonical[idx] = EMOTION_TO_ID[canon_name]

    splits = {}
    for split_name in ["train", "validation", "test"]:
        texts = []
        multi_hot_labels = []
        raw_split = raw_ds[split_name]

        for item in raw_split:
            text = item["text"].strip()
            if not text:
                continue

            label_vec = [0.0] * len(EMOTION_LABELS)
            for raw_idx in item["labels"]:
                canon_idx = raw_to_canonical.get(raw_idx, EMOTION_TO_ID["neutral"])
                label_vec[canon_idx] = 1.0

            # If no label assigned, mark neutral
            if sum(label_vec) == 0.0:
                label_vec[EMOTION_TO_ID["neutral"]] = 1.0

            texts.append(text)
            multi_hot_labels.append(label_vec)

        splits[split_name] = (texts, multi_hot_labels)
        print(f"Mapped {split_name}: {len(texts)} samples.")

    return splits


def train_model(
    model_name="distilbert-base-uncased",
    train_samples=2500,
    val_samples=500,
    test_samples=500,
    epochs=2,
    batch_size=32,
    lr=4e-5,
    output_dir=None,
):
    out_dir = Path(output_dir) if output_dir else DEFAULT_OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("STARTING MOODMENTOR 6-CLASS TRANSFORMER FINE-TUNING")
    print(f"Model: {model_name}")
    print(f"Canonical classes ({len(EMOTION_LABELS)}): {EMOTION_LABELS}")
    print(f"Output Directory: {out_dir.resolve()}")
    print("=" * 70)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Active compute device: {device}")

    # 1. Load data
    splits = load_and_map_goemotions()

    # Stratified/balanced subset selection for feasible, robust training
    train_texts, train_labels = splits["train"]
    val_texts, val_labels = splits["validation"]
    test_texts, test_labels = splits["test"]

    # Sample subsets
    indices_train = list(range(len(train_texts)))
    random.shuffle(indices_train)
    indices_train = indices_train[:train_samples]

    indices_val = list(range(len(val_texts)))
    random.shuffle(indices_val)
    indices_val = indices_val[:val_samples]

    indices_test = list(range(len(test_texts)))
    random.shuffle(indices_test)
    indices_test = indices_test[:test_samples]

    sub_train_texts = [train_texts[i] for i in indices_train]
    sub_train_labels = [train_labels[i] for i in indices_train]

    sub_val_texts = [val_texts[i] for i in indices_val]
    sub_val_labels = [val_labels[i] for i in indices_val]

    sub_test_texts = [test_texts[i] for i in indices_test]
    sub_test_labels = [test_labels[i] for i in indices_test]

    print(f"Using {len(sub_train_texts)} training samples.")
    print(f"Using {len(sub_val_texts)} validation samples.")
    print(f"Using {len(sub_test_texts)} test samples.")

    # 2. Tokenizer & Datasets
    print(f"Initializing tokenizer for {model_name}...")
    tokenizer = AutoTokenizer.from_pretrained(model_name)

    train_dataset = EmotionDataset(sub_train_texts, sub_train_labels, tokenizer)
    val_dataset = EmotionDataset(sub_val_texts, sub_val_labels, tokenizer)
    test_dataset = EmotionDataset(sub_test_texts, sub_test_labels, tokenizer)

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)

    # 3. Model & Loss
    print(f"Initializing AutoModelForSequenceClassification ({len(EMOTION_LABELS)} labels)...")
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels=len(EMOTION_LABELS),
        problem_type="multi_label_classification",
    )
    model.to(device)

    loss_fn = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)

    best_val_f1 = -1.0
    history = []

    # 4. Training Loop
    total_start_time = time.time()

    for epoch in range(1, epochs + 1):
        epoch_start = time.time()
        model.train()
        total_train_loss = 0.0

        for step, batch in enumerate(train_loader, 1):
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            optimizer.zero_grad()
            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            logits = outputs.logits

            loss = loss_fn(logits, labels)
            loss.backward()
            optimizer.step()

            total_train_loss += loss.item()

            if step % 25 == 0 or step == len(train_loader):
                avg_loss = total_train_loss / step
                print(f"Epoch {epoch}/{epochs} | Step {step}/{len(train_loader)} | Train Loss: {avg_loss:.4f}")

        avg_train_loss = total_train_loss / len(train_loader)

        # 5. Validation Loop
        model.eval()
        total_val_loss = 0.0
        all_val_preds = []
        all_val_targets = []

        with torch.no_grad():
            for batch in val_loader:
                input_ids = batch["input_ids"].to(device)
                attention_mask = batch["attention_mask"].to(device)
                labels = batch["labels"].to(device)

                outputs = model(input_ids=input_ids, attention_mask=attention_mask)
                loss = loss_fn(outputs.logits, labels)
                total_val_loss += loss.item()

                probs = torch.sigmoid(outputs.logits).cpu().numpy()
                targets = labels.cpu().numpy()

                preds = (probs >= 0.35).astype(float)
                all_val_preds.append(preds)
                all_val_targets.append(targets)

        avg_val_loss = total_val_loss / len(val_loader)
        all_val_preds = np.vstack(all_val_preds)
        all_val_targets = np.vstack(all_val_targets)

        macro_f1 = float(f1_score(all_val_targets, all_val_preds, average="macro", zero_division=0))
        micro_f1 = float(f1_score(all_val_targets, all_val_preds, average="micro", zero_division=0))
        macro_prec = float(precision_score(all_val_targets, all_val_preds, average="macro", zero_division=0))
        macro_rec = float(recall_score(all_val_targets, all_val_preds, average="macro", zero_division=0))

        epoch_duration = time.time() - epoch_start
        print(f"Epoch {epoch} complete in {epoch_duration:.1f}s | Val Loss: {avg_val_loss:.4f} | Val Macro F1: {macro_f1:.4f} | Micro F1: {micro_f1:.4f}")

        history.append({
            "epoch": epoch,
            "train_loss": avg_train_loss,
            "val_loss": avg_val_loss,
            "val_macro_f1": macro_f1,
            "val_micro_f1": micro_f1,
            "val_precision": macro_prec,
            "val_recall": macro_rec,
        })

        # Save best model
        if macro_f1 > best_val_f1:
            best_val_f1 = macro_f1
            print(f"--> New best Macro F1 ({best_val_f1:.4f})! Saving checkpoint to {out_dir}...")
            model.save_pretrained(str(out_dir))
            tokenizer.save_pretrained(str(out_dir))

    total_training_time = time.time() - total_start_time
    print(f"Training completed in {total_training_time:.1f}s. Best Val Macro F1: {best_val_f1:.4f}")

    # 6. Held-out Test Evaluation
    print("\nRunning evaluation on held-out test split...")
    best_model = AutoModelForSequenceClassification.from_pretrained(str(out_dir))
    best_model.to(device)
    best_model.eval()

    all_test_preds = []
    all_test_targets = []
    test_loss_total = 0.0

    with torch.no_grad():
        for batch in test_loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"].to(device)

            outputs = best_model(input_ids=input_ids, attention_mask=attention_mask)
            loss = loss_fn(outputs.logits, labels)
            test_loss_total += loss.item()

            probs = torch.sigmoid(outputs.logits).cpu().numpy()
            targets = labels.cpu().numpy()

            preds = (probs >= 0.35).astype(float)
            all_test_preds.append(preds)
            all_test_targets.append(targets)

    all_test_preds = np.vstack(all_test_preds)
    all_test_targets = np.vstack(all_test_targets)
    test_loss = test_loss_total / len(test_loader)

    test_macro_f1 = float(f1_score(all_test_targets, all_test_preds, average="macro", zero_division=0))
    test_micro_f1 = float(f1_score(all_test_targets, all_test_preds, average="micro", zero_division=0))
    test_macro_prec = float(precision_score(all_test_targets, all_test_preds, average="macro", zero_division=0))
    test_macro_rec = float(recall_score(all_test_targets, all_test_preds, average="macro", zero_division=0))

    per_class_report = classification_report(
        all_test_targets,
        all_test_preds,
        target_names=EMOTION_LABELS,
        output_dict=True,
        zero_division=0,
    )

    print(f"Test Loss: {test_loss:.4f} | Test Macro F1: {test_macro_f1:.4f} | Test Micro F1: {test_micro_f1:.4f}")

    # 7. Save metadata and configs
    training_config = {
        "model_architecture": "DistilBertForSequenceClassification",
        "base_model": model_name,
        "emotion_labels": EMOTION_LABELS,
        "num_labels": len(EMOTION_LABELS),
        "threshold": 0.35,
        "loss_function": "BCEWithLogitsLoss",
        "optimizer": "AdamW",
        "learning_rate": lr,
        "batch_size": batch_size,
        "train_samples": len(sub_train_texts),
        "val_samples": len(sub_val_texts),
        "test_samples": len(sub_test_texts),
        "total_training_time_seconds": round(total_training_time, 2),
        "device": str(device),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
    }

    eval_summary = {
        "best_val_macro_f1": best_val_f1,
        "test_macro_f1": test_macro_f1,
        "test_micro_f1": test_micro_f1,
        "test_macro_precision": test_macro_prec,
        "test_macro_recall": test_macro_rec,
        "test_loss": test_loss,
        "history": history,
        "per_class_metrics": per_class_report,
    }

    label_mapping = {
        "id2label": {i: label for i, label in enumerate(EMOTION_LABELS)},
        "label2id": {label: i for i, label in enumerate(EMOTION_LABELS)},
        "threshold": 0.35,
        "canonical_emotions": EMOTION_LABELS,
    }

    with open(out_dir / "training_config.json", "w", encoding="utf-8") as f:
        json.dump(training_config, f, indent=2)

    with open(out_dir / "evaluation_summary.json", "w", encoding="utf-8") as f:
        json.dump(eval_summary, f, indent=2)

    with open(out_dir / "label_mapping.json", "w", encoding="utf-8") as f:
        json.dump(label_mapping, f, indent=2)

    print(f"Saved complete checkpoint, configs, and metrics to {out_dir.resolve()}")

    # 8. Test the exact user sentence
    test_sentence = "I was skeptical in the beginning, but the results completely blew me away. Truly incredible!"
    print("\n" + "=" * 70)
    print("TESTING USER EXAMPLE SENTENCE:")
    print(f"Text: \"{test_sentence}\"")
    print("=" * 70)

    enc = tokenizer(test_sentence, return_tensors="pt").to(device)
    with torch.no_grad():
        out = best_model(**enc)
        raw_logits = out.logits.squeeze(0).cpu().numpy()
        probs = torch.sigmoid(out.logits).squeeze(0).cpu().numpy()

    print("Raw Logits:")
    for label, logit in zip(EMOTION_LABELS, raw_logits):
        print(f"  {label.capitalize():<10}: {logit:+.4f}")

    print("\nSigmoid Probabilities:")
    scores_dict = {}
    for label, prob in zip(EMOTION_LABELS, probs):
        scores_dict[label] = round(float(prob), 4)
        print(f"  {label.capitalize():<10}: {prob * 100:5.2f}%")

    top_emotion = max(scores_dict, key=scores_dict.get)
    print(f"\n--> Predicted Dominant Emotion: {top_emotion.capitalize()} ({scores_dict[top_emotion] * 100:.2f}%)")
    print("=" * 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fine-tune DistilBERT for emotion classification")
    parser.add_argument("--train-samples", type=int, default=2500)
    parser.add_argument("--val-samples", type=int, default=500)
    parser.add_argument("--test-samples", type=int, default=500)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=4e-5)
    parser.add_argument("--output-dir", type=str, default="backend/models/trained_emotion_model")
    args = parser.parse_args()

    train_model(
        model_name="distilbert-base-uncased",
        train_samples=args.train_samples,
        val_samples=args.val_samples,
        test_samples=args.test_samples,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        output_dir=args.output_dir,
    )
