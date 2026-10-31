"""
test_emotion_service.py – Unit tests for deep emotion classification and FastAPI integration.
"""

import pytest
from backend.services.emotion import get_emotion_classifier
from backend.services.emotion_constants import EMOTION_LABELS
from backend.models.schemas import SingleSentimentResult, SentimentResponse
from backend.routes.sentiment import _analyze_single


@pytest.fixture
def classifier():
    return get_emotion_classifier()


def test_emotion_classifier_returns_all_labels(classifier):
    res = classifier.classify("I am thrilled and excited about our new project launch!")
    assert "emotions" in res
    assert "dominant_emotion" in res
    assert "crisis_flag" in res
    for label in EMOTION_LABELS:
        assert label in res["emotions"], f"Missing emotion label: {label}"


def test_emotion_scores_in_range(classifier):
    res = classifier.classify("Today was a fairly normal day at the office.")
    for label, score in res["emotions"].items():
        assert 0.0 <= score <= 1.0, f"Score out of range for {label}: {score}"


def test_dominant_emotion_joy(classifier):
    res = classifier.classify("I am so proud of our team's amazing success and win!")
    assert res["dominant_emotion"] in ("joy", "love")
    assert res["emotions"]["joy"] > 0.5


def test_dominant_emotion_sadness(classifier):
    res = classifier.classify("Feeling really down, depressed, and heartbroken after the loss.")
    assert res["dominant_emotion"] == "sadness"
    assert res["emotions"]["sadness"] > 0.5


def test_dominant_emotion_anger(classifier):
    res = classifier.classify("I am furious and outraged by this unacceptable behavior!")
    assert res["dominant_emotion"] == "anger"
    assert res["emotions"]["anger"] > 0.5


def test_dominant_emotion_fear(classifier):
    res = classifier.classify("I am terrified and panicking about the dark alley.")
    assert res["dominant_emotion"] == "fear"
    assert res["emotions"]["fear"] > 0.5


def test_crisis_guardrail_detection(classifier):
    crisis_text = "I feel hopeless and I want to end my life."
    res = classifier.classify(crisis_text)
    assert res["crisis_flag"] is True

    normal_text = "The server deployment is running smoothly."
    res_normal = classifier.classify(normal_text)
    assert res_normal["crisis_flag"] is False


def test_empty_and_whitespace_text(classifier):
    res_empty = classifier.classify("")
    assert res_empty["dominant_emotion"] == "neutral"
    assert res_empty["crisis_flag"] is False

    res_ws = classifier.classify("   \n\t  ")
    assert res_ws["dominant_emotion"] == "neutral"


def test_long_text_safety(classifier):
    long_text = "I am so happy and proud! " * 200
    res = classifier.classify(long_text)
    assert res["dominant_emotion"] == "joy"
    assert res["emotions"]["joy"] > 0.5


def test_analyze_single_combines_vader_and_emotion():
    text = "Brilliant job, I truly admire your dedication!"
    res = _analyze_single(text)
    # Check VADER outputs
    assert "compound_score" in res
    assert "sentiment_label" in res
    assert res["sentiment_label"] == "Positive"
    # Check Deep Emotion outputs
    assert "emotions" in res
    assert "dominant_emotion" in res
    assert "crisis_flag" in res
    assert res["dominant_emotion"] in ("love", "joy")


def test_schema_serialization():
    data = {
        "original_text": "Sample text",
        "processed_text": "sample text",
        "sentiment_label": "Positive",
        "compound_score": 0.82,
        "positive_score": 0.80,
        "negative_score": 0.0,
        "neutral_score": 0.20,
        "emotions": {"joy": 0.88, "neutral": 0.12},
        "dominant_emotion": "joy",
        "crisis_flag": False,
    }
    obj = SingleSentimentResult(**data)
    assert obj.dominant_emotion == "joy"
    assert obj.emotions["joy"] == 0.88
    assert obj.crisis_flag is False

    resp = SentimentResponse(results=[obj], summary={"Positive": 1, "Negative": 0, "Neutral": 0})
    dump = resp.model_dump()
    assert dump["summary"]["Positive"] == 1
    assert dump["results"][0]["dominant_emotion"] == "joy"
