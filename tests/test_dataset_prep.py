"""
test_dataset_prep.py – Unit tests for Milestone 2 emotion taxonomy, mappings, and datasets.
"""

import json
from pathlib import Path
from backend.services.emotion_constants import (
    EMOTION_LABELS,
    EMOTION_TO_ID,
    GOEMOTIONS_MAPPING,
    SEMEVAL_MAPPING,
    ISEAR_MAPPING,
    EMOTION_POLARITY,
    CRISIS_KEYWORDS,
)
from scripts.prepare_datasets import clean_text, prepare_goemotions, prepare_semeval, prepare_isear


def test_canonical_emotion_categories():
    """Milestone 2 requires at least six emotion categories (Joy, Sadness, Anger, Fear, Surprise, Neutral)."""
    assert len(EMOTION_LABELS) == 6
    assert "joy" in EMOTION_LABELS
    assert "sadness" in EMOTION_LABELS
    assert "anger" in EMOTION_LABELS
    assert "fear" in EMOTION_LABELS
    assert "surprise" in EMOTION_LABELS
    assert "neutral" in EMOTION_LABELS
    assert "love" not in EMOTION_LABELS


def test_goemotions_mapping_validity():
    """All GoEmotions source labels must map to valid canonical categories."""
    assert len(GOEMOTIONS_MAPPING) >= 27
    for src_label, target_label in GOEMOTIONS_MAPPING.items():
        assert target_label in EMOTION_LABELS, f"Invalid target {target_label} for {src_label}"
    # Verify affection labels map into joy
    assert GOEMOTIONS_MAPPING["love"] == "joy"
    assert GOEMOTIONS_MAPPING["admiration"] == "joy"
    assert GOEMOTIONS_MAPPING["gratitude"] == "joy"


def test_semeval_mapping_validity():
    """All SemEval labels must map to valid canonical categories."""
    for src_label, target_label in SEMEVAL_MAPPING.items():
        assert target_label in EMOTION_LABELS, f"Invalid target {target_label} for {src_label}"
    assert SEMEVAL_MAPPING["love"] == "joy"


def test_isear_mapping_validity():
    """All ISEAR labels must map to valid canonical categories."""
    for src_label, target_label in ISEAR_MAPPING.items():
        assert target_label in EMOTION_LABELS, f"Invalid target {target_label} for {src_label}"


def test_crisis_guardrails_defined():
    """Safety escalation keywords must be present for responsible AI guardrail."""
    assert len(CRISIS_KEYWORDS) > 0
    assert "suicide" in CRISIS_KEYWORDS


def test_clean_text():
    assert clean_text("  hello   world  \n") == "hello world"
    assert clean_text("") == ""
    assert clean_text(None) == ""


def test_prepare_goemotions_creates_splits(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.prepare_datasets.DATA_DIR", tmp_path)
    res = prepare_goemotions()
    assert res["train"] > 0
    assert res["val"] > 0
    assert res["test"] > 0
    assert (tmp_path / "goemotions_train.jsonl").exists()
    assert (tmp_path / "goemotions_val.jsonl").exists()
    assert (tmp_path / "goemotions_test.jsonl").exists()
