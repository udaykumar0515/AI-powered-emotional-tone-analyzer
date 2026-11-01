"""
test_history.py – Unit and integration tests for Analysis History persistence and isolation.
"""

import json
from datetime import datetime, timezone
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi import HTTPException

from backend.database import Base
from backend.models.db_models import User, AnalysisHistory
from backend.models.schemas import SentimentRequest
from backend.routes.history import list_history, get_history_record, delete_history_record
from backend.routes.sentiment import analyze_text, _persist_history_record
from backend.services.auth import hash_password


@pytest.fixture
def db_session():
    """Create isolated SQLite in-memory test database."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)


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
    scores = {"joy": 0.85, "love": 0.10, "neutral": 0.05}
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


def test_cascade_delete(db_session, user_alice):
    """Deleting user should cascade and delete their analyses."""
    rec = AnalysisHistory(
        user_id=user_alice.id,
        original_text="Temporary entry",
        dominant_emotion="neutral",
        emotion_scores_json=json.dumps({}),
        sentiment_label="Neutral",
        compound_score=0.0,
        source_type="text",
    )
    db_session.add(rec)
    db_session.commit()

    assert db_session.query(AnalysisHistory).filter_by(user_id=user_alice.id).count() == 1
    db_session.delete(user_alice)
    db_session.commit()
    assert db_session.query(AnalysisHistory).filter_by(user_id=user_alice.id).count() == 0


def test_list_history_empty(db_session, user_alice):
    """New user starts with zero history items."""
    res = list_history(limit=20, skip=0, current_user=user_alice, db=db_session)
    assert res.total == 0
    assert len(res.items) == 0


def test_user_data_isolation(db_session, user_alice, user_bob):
    """Alice and Bob must only see their own respective records."""
    # Add record for Alice
    _persist_history_record(db_session, user_alice.id, "Alice's journal", {"dominant_emotion": "joy", "emotions": {"joy": 0.9}, "sentiment_label": "Positive", "compound_score": 0.8})
    # Add record for Bob
    _persist_history_record(db_session, user_bob.id, "Bob's feedback", {"dominant_emotion": "fear", "emotions": {"fear": 0.7}, "sentiment_label": "Negative", "compound_score": -0.5})

    alice_history = list_history(current_user=user_alice, db=db_session)
    assert alice_history.total == 1
    assert alice_history.items[0].dominant_emotion == "joy"

    bob_history = list_history(current_user=user_bob, db=db_session)
    assert bob_history.total == 1
    assert bob_history.items[0].dominant_emotion == "fear"


def test_user_cannot_access_or_delete_other_user_record(db_session, user_alice, user_bob):
    """Alice cannot access or delete Bob's record (returns 404)."""
    bob_rec_id = _persist_history_record(
        db_session, user_bob.id, "Bob private entry",
        {"dominant_emotion": "anger", "emotions": {}, "sentiment_label": "Negative", "compound_score": -0.6}
    )

    # Alice tries to read Bob's record
    with pytest.raises(HTTPException) as exc_info:
        get_history_record(history_id=bob_rec_id, current_user=user_alice, db=db_session)
    assert exc_info.value.status_code == 404

    # Alice tries to delete Bob's record
    with pytest.raises(HTTPException) as exc_del:
        delete_history_record(history_id=bob_rec_id, current_user=user_alice, db=db_session)
    assert exc_del.value.status_code == 404

    # Bob can delete his own record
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
    assert record.dominant_emotion in ("joy", "love")

