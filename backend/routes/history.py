"""
routes/history.py – Authenticated analysis history endpoints.

Enforces strict user isolation:
- Every query is filtered by current_user.id
- Users can only view, retrieve, and delete their own analysis records
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from backend.database import get_db
from backend.models.db_models import User, AnalysisHistory, RecommendationFeedback
from backend.models.schemas import (
    AnalysisHistoryOut,
    AnalysisHistoryListResponse,
    HistoryDeleteResponse,
)
from backend.routes.auth import get_current_user

router = APIRouter(prefix="/history", tags=["history"])


def _unwrap_query_param(val, default):
    unwrapped = getattr(val, "default", val)
    return unwrapped if isinstance(unwrapped, type(default)) else default


@router.get(
    "/",
    response_model=AnalysisHistoryListResponse,
    summary="List authenticated user's analysis history with optional search and filters",
)
def list_history(
    limit: int = Query(default=20, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    q: str = Query(default="", description="Case-insensitive text search"),
    emotion: str = Query(default="", description="Filter by dominant emotion (e.g., joy, sadness, calm)"),
    sentiment: str = Query(default="", description="Filter by VADER polarity (Positive, Negative, Neutral)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisHistoryListResponse:
    """
    Retrieve saved analysis records belonging strictly to the current user.
    Supports optional search (`q`), `emotion`, and `sentiment` filtering.
    """
    limit_int = _unwrap_query_param(limit, 20)
    skip_int = _unwrap_query_param(skip, 0)
    q_str = _unwrap_query_param(q, "").strip()
    emo_str = _unwrap_query_param(emotion, "").strip().lower()
    sent_str = _unwrap_query_param(sentiment, "").strip().capitalize()

    if emo_str == "calm":
        emo_str = "neutral"

    base_query = db.query(AnalysisHistory).filter(AnalysisHistory.user_id == current_user.id)
    if q_str:
        base_query = base_query.filter(AnalysisHistory.original_text.ilike(f"%{q_str}%"))
    if emo_str and emo_str != "all":
        base_query = base_query.filter(AnalysisHistory.dominant_emotion == emo_str)
    if sent_str and sent_str != "All":
        base_query = base_query.filter(AnalysisHistory.sentiment_label == sent_str)

    total = base_query.count()
    records = (
        base_query
        .order_by(desc(AnalysisHistory.created_at))
        .offset(skip_int)
        .limit(limit_int)
        .all()
    )

    items = [
        AnalysisHistoryOut(
            id=r.id,
            user_id=r.user_id,
            original_text=r.original_text,
            dominant_emotion=r.dominant_emotion,
            emotion_scores=r.emotion_scores,
            sentiment_label=r.sentiment_label,
            compound_score=r.compound_score,
            source_type=r.source_type,
            created_at=r.created_at,
        )
        for r in records
    ]

    return AnalysisHistoryListResponse(
        items=items,
        total=total,
        limit=limit_int,
        skip=skip_int,
    )


@router.get(
    "/{history_id}",
    response_model=AnalysisHistoryOut,
    summary="Get single analysis record owned by user",
)
def get_history_record(
    history_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisHistoryOut:
    """
    Retrieve one specific analysis record.
    Returns 404 if the record does not exist or does not belong to the user.
    """
    record = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.id == history_id, AnalysisHistory.user_id == current_user.id)
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis record not found.",
        )

    return AnalysisHistoryOut(
        id=record.id,
        user_id=record.user_id,
        original_text=record.original_text,
        dominant_emotion=record.dominant_emotion,
        emotion_scores=record.emotion_scores,
        sentiment_label=record.sentiment_label,
        compound_score=record.compound_score,
        source_type=record.source_type,
        created_at=record.created_at,
    )


@router.delete(
    "/{history_id}",
    response_model=HistoryDeleteResponse,
    summary="Delete single analysis record owned by user",
)
def delete_history_record(
    history_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HistoryDeleteResponse:
    """
    Delete one specific analysis record belonging to the user.
    Returns 404 if the record does not exist or does not belong to the user.
    """
    record = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.id == history_id, AnalysisHistory.user_id == current_user.id)
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis record not found.",
        )

    db.delete(record)
    db.commit()
    return HistoryDeleteResponse(status="deleted", id=history_id)


@router.delete(
    "/",
    summary="Delete all saved analysis records and recommendation feedback for the user",
)
def clear_all_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Allow users to erase all of their stored reflections and wellness feedback."""
    deleted_feedback = (
        db.query(RecommendationFeedback)
        .filter(RecommendationFeedback.user_id == current_user.id)
        .delete()
    )
    deleted_history = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.user_id == current_user.id)
        .delete()
    )
    db.commit()
    return {
        "status": "cleared",
        "deleted_analyses": deleted_history,
        "deleted_feedback": deleted_feedback,
    }
