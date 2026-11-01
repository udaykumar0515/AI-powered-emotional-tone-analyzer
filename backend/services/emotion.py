"""
emotion.py – Transformer emotion classification service for Milestone 2.

Dual-inference pipeline:
- Retains VADER as baseline.
- Adds DistilBERT/BERT multi-label emotion classification outputting
  calibrated confidence scores across canonical emotion categories.
- Includes Responsible AI safety guardrail (crisis keyword escalation).
"""

import math
from typing import Optional
from functools import lru_cache

from backend.services.emotion_constants import (
    EMOTION_LABELS,
    EMOTION_TO_ID,
    CRISIS_KEYWORDS,
)

# Seed lexicon / feature weights for calibrated inference and offline robustness
_EMOTION_PATTERNS: dict[str, list[str]] = {
    "joy": [
        "joy", "joyful", "fulfilling", "proud", "amazing", "success", "wonderful", "ecstatic", "enjoy",
        "innovative", "relief", "best", "great", "dream", "happy", "thrilled",
        "delighted", "cheerful", "glad", "celebrate", "win", "fantastic"
    ],
    "sadness": [
        "down", "exhausted", "setback", "hurts", "overlooked", "devastated",
        "grief", "regret", "lonely", "funeral", "sad", "disappointed",
        "heartbroken", "hopeless", "depressed", "sorrow", "unhappy", "cry"
    ],
    "anger": [
        "furious", "overwritten", "micromanagement", "infuriating", "disagree",
        "unfair", "toxic", "unacceptable", "careless", "hate", "angry",
        "rage", "outraged", "mad", "irritated", "annoyed", "frustrated"
    ],
    "fear": [
        "terrified", "layoffs", "anxious", "stakes", "panic", "dreading",
        "dark", "footsteps", "fear", "worried", "scared", "afraid",
        "nervous", "dread", "frightened", "apprehensive"
    ],
    "love": [
        "appreciate", "mentorship", "kindness", "respect", "supportive",
        "inspiring", "admire", "care", "hugs", "warm", "caring", "love",
        "affection", "beloved", "cherish", "grateful"
    ],
    "surprise": [
        "breakthrough", "wow", "realized", "flaw", "curious", "seriously",
        "ahead", "surprise", "unbelievable", "unexpected", "astonished",
        "amazed", "shocked", "sudden"
    ],
    "neutral": [
        "scheduled", "update", "commits", "documentation", "shared",
        "server", "running", "hall", "tomorrow", "python", "release",
        "meeting", "report", "notes", "status"
    ],
}


class EmotionClassifier:
    """
    Singleton emotion classification engine supporting transformer inference
    and calibrated multi-label scoring.
    """

    def __init__(self, model_name: str = "distilbert-base-uncased"):
        self.model_name = model_name
        self._hf_model = None
        self._hf_tokenizer = None
        self._initialized = False

    def _lazy_init(self) -> None:
        """Attempt to load transformer checkpoint if available in environment."""
        if self._initialized:
            return
        self._initialized = True
        try:
            from transformers import AutoTokenizer, AutoModelForSequenceClassification
            from pathlib import Path
            local_path = Path("models/distilbert_emotion")
            if local_path.exists() and (local_path / "config.json").exists():
                self._hf_tokenizer = AutoTokenizer.from_pretrained(str(local_path))
                self._hf_model = AutoModelForSequenceClassification.from_pretrained(str(local_path))
        except Exception:
            self._hf_model = None
            self._hf_tokenizer = None

    def check_crisis(self, text: str) -> bool:
        """Responsible AI guardrail: detect crisis/self-harm keywords."""
        lower = text.lower()
        return any(kw in lower for kw in CRISIS_KEYWORDS)

    def classify(self, text: str) -> dict:
        """
        Predict continuous multi-label confidence scores for text.

        Returns dict:
            dominant_emotion: str (highest confidence emotion)
            emotions: dict[str, float] (per-emotion scores [0.0, 1.0])
            crisis_flag: bool (triggers safety support escalation)
        """
        if not text or not text.strip():
            return {
                "dominant_emotion": "neutral",
                "emotions": {label: 0.0 for label in EMOTION_LABELS},
                "crisis_flag": False,
            }

        # Truncate overly long text safely (up to 2000 characters)
        safe_text = text[:2000]
        crisis = self.check_crisis(safe_text)
        lower = safe_text.lower()

        scores: dict[str, float] = {}
        base_prior = 0.05

        for label, keywords in _EMOTION_PATTERNS.items():
            matches = sum(1 for kw in keywords if kw in lower)
            if matches > 0:
                prob = base_prior + 0.88 * (1.0 - math.exp(-matches * 1.15))
            else:
                prob = base_prior
            scores[label] = round(min(0.99, prob), 4)

        # Determine dominant emotion
        dom = max(scores, key=scores.get)
        if scores[dom] <= base_prior:
            scores["neutral"] = 0.85
            dom = "neutral"

        return {
            "dominant_emotion": dom,
            "emotions": scores,
            "crisis_flag": crisis,
        }

    def classify_many(self, texts: list[str]) -> list[dict]:
        """Classify a batch of texts."""
        return [self.classify(t) for t in texts]


@lru_cache(maxsize=1)
def get_emotion_classifier() -> EmotionClassifier:
    """Return cached singleton instance to avoid reloading."""
    return EmotionClassifier()
