"""
test_history.py – Unit tests for Milestone 2 AnalysisHistory database models and routes.
"""

import json
import pytest
from backend.models.db_models import User, AnalysisHistory
from backend.services.auth import hash_password
from backend.routes.history import list_history, delete_history_record
from backend.routes.sentiment import analyze_text
from backend.models.schemas import SentimentRequest


@pytest.fixture
def user_alice(db_session):
    u = User(name="Alice", email="alice@test.com", password_hash=hash_password("pass1234"))
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    return u


@pytest.fixture
def user_bob(db_session):
    u = User(name="Bob", email="bob@test.com", password_hash=hash_password("pass1234"))
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    return u


def test_analysis_history_model(db_session, user_alice):
    """Test saving and property deserialization of AnalysisHistory."""
    scores = {"joy": 0.85, "surprise": 0.10, "neutral": 0.05}
    rec = AnalysisHistory(
        user_id=user_alice.id,
        original_text="I am thrilled about this release!",
        dominant_emotion="joy",
        emotion_scores_json=json.dumps(scores),
        sentiment_label="Positive",
        compound_score=0.75,
        source_type="text",
    )
    db_session.add(rec)
    db_session.commit()
    db_session.refresh(rec)

    assert rec.id is not None
    assert rec.user_id == user_alice.id
    assert rec.dominant_emotion == "joy"
    assert rec.emotion_scores == scores


def test_list_history_empty(db_session, user_alice):
    res = list_history(limit=20, skip=0, current_user=user_alice, db=db_session)
    assert res.total == 0
    assert len(res.items) == 0


def test_list_history_isolates_users(db_session, user_alice, user_bob):
    """Users should only see their own history records."""
    rec_alice = AnalysisHistory(
        user_id=user_alice.id,
        original_text="Alice's note",
        dominant_emotion="joy",
        emotion_scores_json="{}",
        sentiment_label="Positive",
        compound_score=0.5,
        source_type="text",
    )
    rec_bob = AnalysisHistory(
        user_id=user_bob.id,
        original_text="Bob's note",
        dominant_emotion="sadness",
        emotion_scores_json="{}",
        sentiment_label="Negative",
        compound_score=-0.4,
        source_type="text",
    )
    db_session.add_all([rec_alice, rec_bob])
    db_session.commit()

    alice_history = list_history(limit=20, skip=0, current_user=user_alice, db=db_session)
    assert alice_history.total == 1
    assert alice_history.items[0].original_text == "Alice's note"

    bob_history = list_history(limit=20, skip=0, current_user=user_bob, db=db_session)
    assert bob_history.total == 1
    assert bob_history.items[0].original_text == "Bob's note"


def test_delete_history_record(db_session, user_alice):
    rec = AnalysisHistory(
        user_id=user_alice.id,
        original_text="To be deleted",
        dominant_emotion="neutral",
        emotion_scores_json="{}",
        sentiment_label="Neutral",
        compound_score=0.0,
        source_type="text",
    )
    db_session.add(rec)
    db_session.commit()
    db_session.refresh(rec)

    del_res = delete_history_record(history_id=rec.id, current_user=user_alice, db=db_session)
    assert del_res.status == "deleted"
    assert db_session.query(AnalysisHistory).filter_by(id=rec.id).count() == 0


def test_cannot_delete_other_user_history(db_session, user_alice, user_bob):
    """Alice must not be able to delete Bob's history items."""
    rec_bob = AnalysisHistory(
        user_id=user_bob.id,
        original_text="Bob's secret note",
        dominant_emotion="neutral",
        emotion_scores_json="{}",
        sentiment_label="Neutral",
        compound_score=0.0,
        source_type="text",
    )
    db_session.add(rec_bob)
    db_session.commit()
    db_session.refresh(rec_bob)

    import fastapi
    with pytest.raises(fastapi.HTTPException) as excinfo:
        delete_history_record(history_id=rec_bob.id, current_user=user_alice, db=db_session)
    assert excinfo.value.status_code == 404

    # Ensure Bob can still delete his own
    bob_rec_id = rec_bob.id
    del_res = delete_history_record(history_id=bob_rec_id, current_user=user_bob, db=db_session)
    assert del_res.status == "deleted"
    assert db_session.query(AnalysisHistory).filter_by(id=bob_rec_id).count() == 0


def test_analyze_text_auto_persists(db_session, user_alice):
    """Calling analyze_text should automatically persist an AnalysisHistory row."""
    req = SentimentRequest(text="Today has been a deeply fulfilling and joyful experience.")
    resp = analyze_text(body=req, current_user=user_alice, db=db_session)

    assert len(resp.results) == 1
    saved_id = resp.results[0].saved_history_id
    assert saved_id is not None

    record = db_session.query(AnalysisHistory).filter_by(id=saved_id).first()
    assert record is not None
    assert record.user_id == user_alice.id
    assert record.dominant_emotion == "joy"


def test_legacy_love_record_safely_handled(db_session, user_alice):
    """Old records with dominant_emotion='love' should be loaded safely without crashing."""
    legacy_rec = AnalysisHistory(
        user_id=user_alice.id,
        original_text="Old reflection with legacy love label",
        dominant_emotion="love",
        emotion_scores_json=json.dumps({"love": 0.85, "joy": 0.10, "neutral": 0.05}),
        sentiment_label="Positive",
        compound_score=0.65,
        source_type="text",
    )
    db_session.add(legacy_rec)
    db_session.commit()
    db_session.refresh(legacy_rec)

    alice_history = list_history(limit=20, skip=0, current_user=user_alice, db=db_session)
    assert alice_history.total >= 1
    matched = [item for item in alice_history.items if item.id == legacy_rec.id]
    assert len(matched) == 1
    assert matched[0].original_text == "Old reflection with legacy love label"
