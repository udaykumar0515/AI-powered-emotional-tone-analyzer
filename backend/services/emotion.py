"""
emotion.py – Transformer emotion classification service for Milestone 2.

Dual-inference pipeline:
- Retains VADER as baseline.
- Runs fine-tuned DistilBERT multi-label emotion classification
  using the saved checkpoint in `backend/models/trained_emotion_model/`.
- Converts raw logits to continuous probabilities via sigmoid activation.
- Includes Responsible AI safety guardrail (crisis keyword escalation).
"""

import os
from typing import Optional
from pathlib import Path
from functools import lru_cache
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

from backend.services.emotion_constants import (
    EMOTION_LABELS,
    EMOTION_TO_ID,
    CRISIS_KEYWORDS,
)

MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "trained_emotion_model"


class EmotionClassifier:
    """
    Production transformer emotion classification engine loading the
    fine-tuned DistilBERT checkpoint from `backend/models/trained_emotion_model/`.
    """

    def __init__(self, model_path: Optional[Path] = None):
        self.model_path = Path(model_path) if model_path else MODEL_DIR
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._load_model()

    def _load_model(self) -> None:
        """Load tokenizer and fine-tuned model checkpoint from disk."""
        if not self.model_path.exists():
            raise RuntimeError(
                f"Trained emotion model checkpoint not found at: {self.model_path.resolve()}.\n"
                "Please run `python scripts/train_emotion_model.py` to train and save the model."
            )

        config_file = self.model_path / "config.json"
        if not config_file.exists():
            raise RuntimeError(
                f"Missing config.json in model directory: {self.model_path.resolve()}."
            )

        try:
            self.tokenizer = AutoTokenizer.from_pretrained(str(self.model_path), local_files_only=True)
            self.model = AutoModelForSequenceClassification.from_pretrained(str(self.model_path), local_files_only=True)
            self.model.to(self.device)
            self.model.eval()

            # Load optimal thresholds if present
            self.optimal_thresholds = {}
            mapping_file = self.model_path / "label_mapping.json"
            if mapping_file.exists():
                import json
                with open(mapping_file, "r", encoding="utf-8") as f:
                    mdata = json.load(f)
                    self.optimal_thresholds = mdata.get("optimal_thresholds", {})
        except Exception as e:
            raise RuntimeError(
                f"Failed to load fine-tuned emotion model from {self.model_path.resolve()}: {e}"
            ) from e

    def get_model_info(self) -> dict:
        """Diagnostics reporting architecture, checkpoint location, and labels."""
        return {
            "checkpoint_path": str(self.model_path.resolve()),
            "model_architecture": self.model.__class__.__name__,
            "device": str(self.device),
            "canonical_labels": EMOTION_LABELS,
            "num_labels": len(EMOTION_LABELS),
            "optimal_thresholds": self.optimal_thresholds,
        }

    def check_crisis(self, text: str) -> bool:
        """Responsible AI guardrail: detect crisis/self-harm keywords."""
        lower = text.lower()
        return any(kw in lower for kw in CRISIS_KEYWORDS)

    def _evaluate_uncertainty(self, scores: dict[str, float]) -> tuple[float, bool, str]:
        """Compute top confidence and flag low or ambiguous mixed-tone predictions."""
        if not scores:
            return 0.0, True, "No emotional signal detected."
        ordered = sorted(scores.values(), reverse=True)
        top_conf = round(float(ordered[0]), 4)
        second_conf = float(ordered[1]) if len(ordered) > 1 else 0.0
        if top_conf < 0.45:
            return (
                top_conf,
                True,
                "Low model confidence: emotional cues in this entry are subtle or ambiguous.",
            )
        if (top_conf - second_conf) < 0.08:
            return (
                top_conf,
                True,
                "Mixed emotional tone detected: multiple emotions scored closely.",
            )
        return top_conf, False, ""

    def classify(self, text: str) -> dict:
        """
        Run genuine transformer inference on text input.
        Returns continuous sigmoid probabilities across the 6 canonical categories.
        """
        if not text or not text.strip():
            return {
                "dominant_emotion": "neutral",
                "emotions": {label: 0.0 for label in EMOTION_LABELS},
                "crisis_flag": False,
                "top_confidence": 0.0,
                "uncertainty_flag": True,
                "confidence_note": "Empty input; defaulting to neutral.",
            }

        safe_text = text[:2000]
        crisis = self.check_crisis(safe_text)

        # Tokenize input
        inputs = self.tokenizer(
            safe_text,
            truncation=True,
            padding=True,
            max_length=128,
            return_tensors="pt",
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        # Model forward pass in eval mode without gradients
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits.squeeze(0)
            probs = torch.sigmoid(logits).cpu().numpy()

        scores: dict[str, float] = {}
        for idx, label in enumerate(EMOTION_LABELS):
            scores[label] = round(float(probs[idx]), 4)

        dominant = max(scores, key=scores.get)
        top_conf, uncertain, conf_note = self._evaluate_uncertainty(scores)

        return {
            "dominant_emotion": dominant,
            "emotions": scores,
            "crisis_flag": crisis,
            "top_confidence": top_conf,
            "uncertainty_flag": uncertain,
            "confidence_note": conf_note,
        }

    def classify_many(self, texts: list[str], batch_size: int = 32) -> list[dict]:
        """Classify a batch of texts efficiently using batched transformer inference."""
        if not texts:
            return []

        results: list[Optional[dict]] = [None] * len(texts)
        valid_indices: list[int] = []
        valid_texts: list[str] = []

        for idx, text in enumerate(texts):
            if not text or not text.strip():
                results[idx] = {
                    "dominant_emotion": "neutral",
                    "emotions": {label: 0.0 for label in EMOTION_LABELS},
                    "crisis_flag": False,
                    "top_confidence": 0.0,
                    "uncertainty_flag": True,
                    "confidence_note": "Empty input; defaulting to neutral.",
                }
            else:
                valid_indices.append(idx)
                valid_texts.append(text[:2000])

        for start in range(0, len(valid_texts), batch_size):
            chunk = valid_texts[start : start + batch_size]
            chunk_indices = valid_indices[start : start + batch_size]

            inputs = self.tokenizer(
                chunk,
                truncation=True,
                padding=True,
                max_length=128,
                return_tensors="pt",
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            with torch.no_grad():
                outputs = self.model(**inputs)
                probs_batch = torch.sigmoid(outputs.logits).cpu().numpy()

            for offset, orig_idx in enumerate(chunk_indices):
                probs = probs_batch[offset]
                scores = {
                    label: round(float(probs[i]), 4)
                    for i, label in enumerate(EMOTION_LABELS)
                }
                dominant = max(scores, key=scores.get)
                top_conf, uncertain, conf_note = self._evaluate_uncertainty(scores)
                results[orig_idx] = {
                    "dominant_emotion": dominant,
                    "emotions": scores,
                    "crisis_flag": self.check_crisis(chunk[offset]),
                    "top_confidence": top_conf,
                    "uncertainty_flag": uncertain,
                    "confidence_note": conf_note,
                }

        return [r for r in results if r is not None]


@lru_cache(maxsize=1)
def get_emotion_classifier() -> EmotionClassifier:
    """Return cached singleton instance to avoid reloading weights repeatedly."""
    return EmotionClassifier()
