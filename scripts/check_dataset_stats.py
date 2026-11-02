"""
check_dataset_stats.py - Inspect local dataset splits, label frequencies, and hardware.
"""
import os
import sys
from pathlib import Path
import torch
import numpy as np

# Ensure backend can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.services.emotion_constants import EMOTION_LABELS
from scripts.train_emotion_model import load_and_map_goemotions

def main():
    print("PyTorch Version:", torch.__version__)
    print("CUDA Available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("Device Name:", torch.cuda.get_device_name(0))

    splits = load_and_map_goemotions()
    print("\n--- SPLIT SIZES ---")
    for k, v in splits.items():
        print(f"  {k}: {len(v[0])} samples")

    print("\n--- CLASS DISTRIBUTION (TRAIN) ---")
    train_labels = np.array(splits["train"][1])
    n_train = len(train_labels)
    sums = train_labels.sum(axis=0)
    for i, label in enumerate(EMOTION_LABELS):
        count = int(sums[i])
        pct = (count / n_train) * 100
        neg_count = n_train - count
        raw_pos_weight = neg_count / max(1, count)
        damped_pos_weight = np.sqrt(raw_pos_weight)
        print(f"  {label:<10}: {count:>6} / {n_train} ({pct:5.2f}%) | PosWeight: raw={raw_pos_weight:6.2f}, sqrt={damped_pos_weight:5.2f}")

    print("\n--- CLASS DISTRIBUTION (VAL) ---")
    val_labels = np.array(splits["validation"][1])
    n_val = len(val_labels)
    sums_val = val_labels.sum(axis=0)
    for i, label in enumerate(EMOTION_LABELS):
        count = int(sums_val[i])
        pct = (count / n_val) * 100
        print(f"  {label:<10}: {count:>6} / {n_val} ({pct:5.2f}%)")

    print("\n--- CLASS DISTRIBUTION (TEST) ---")
    test_labels = np.array(splits["test"][1])
    n_test = len(test_labels)
    sums_test = test_labels.sum(axis=0)
    for i, label in enumerate(EMOTION_LABELS):
        count = int(sums_test[i])
        pct = (count / n_test) * 100
        print(f"  {label:<10}: {count:>6} / {n_test} ({pct:5.2f}%)")

if __name__ == "__main__":
    main()

