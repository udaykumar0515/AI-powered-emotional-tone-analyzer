"""
routes/recommendation.py – Wellness recommendations and user feedback tracking.

Milestone 3 Endpoints:
- POST /recommend                     – Generate and persist tailored suggestions for an analysis
- POST /recommendations/{id}/feedback – Record user feedback ('accepted' or 'rejected')
- GET  /recommendations/analytics     – Pilot metrics (acceptance rate against >=75% target)
"""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.db_models import User, AnalysisHistory, RecommendationFeedback
from backend.models.schemas import (
    RecommendationRequest,
    RecommendationResponse,
    RecommendationItem,
    FeedbackRequest,
    FeedbackResponse,
    AcceptanceAnalyticsResponse,
)
from backend.routes.auth import get_current_user
from backend.services.recommendation import generate_recommendations, normalize_emotion

router = APIRouter(tags=["recommendations"])


@router.post(
    "/recommend",
    response_model=RecommendationResponse,
    summary="Generate tailored wellness recommendations for an emotional state or analysis record",
)
def get_recommendations_endpoint(
    body: RecommendationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    """
    Generate evidence-based suggestions mapped to the user's emotional state.
    If analysis_id is provided, checks if suggestions were already generated for it;
    otherwise generates new ones and stores them with status='pending'.
    """
    target_analysis_id: int | None = None
    dominant_emotion: str = "neutral"
    emotions_dict: dict[str, float] = {}

    if body.analysis_id is not None:
        analysis = (
            db.query(AnalysisHistory)
            .filter(
                AnalysisHistory.id == body.analysis_id,
                AnalysisHistory.user_id == current_user.id,
            )
            .first()
        )
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Analysis record #{body.analysis_id} not found.",
            )
        target_analysis_id = analysis.id
        dominant_emotion = analysis.dominant_emotion
        emotions_dict = analysis.emotion_scores

        # Check if recommendations were already generated for this analysis
        existing_records = (
            db.query(RecommendationFeedback)
            .filter(
                RecommendationFeedback.analysis_id == target_analysis_id,
                RecommendationFeedback.user_id == current_user.id,
            )
            .all()
        )
        if existing_records:
            items = [
                RecommendationItem(
                    id=rec.id,
                    suggestion_id=rec.suggestion_id,
                    title=rec.suggestion_title,
                    category=rec.category,
                    emotion_trigger=rec.emotion_trigger,
                    description=rec.suggestion_text,
                    action_step=rec.action_step,
                    status=rec.status,
                    created_at=rec.created_at,
                )
                for rec in existing_records
            ]
            return RecommendationResponse(
                dominant_emotion=dominant_emotion,
                analysis_id=target_analysis_id,
                recommendations=items,
            )
    else:
        dominant_emotion = body.dominant_emotion or "neutral"
        emotions_dict = body.emotions or {}

    raw_items = generate_recommendations(
        dominant_emotion=dominant_emotion,
        emotions=emotions_dict,
        limit=body.limit,
    )

    persisted_items: list[RecommendationItem] = []
    now = datetime.now(timezone.utc)

    for item in raw_items:
        rec_model = RecommendationFeedback(
            user_id=current_user.id,
            analysis_id=target_analysis_id,
            suggestion_id=item["suggestion_id"],
            suggestion_title=item["title"],
            suggestion_text=item["description"],
            category=item["category"],
            emotion_trigger=item["emotion_trigger"],
            action_step=item["action_step"],
            status="pending",
            created_at=now,
            updated_at=now,
        )
        db.add(rec_model)
        db.commit()
        db.refresh(rec_model)

        persisted_items.append(
            RecommendationItem(
                id=rec_model.id,
                suggestion_id=rec_model.suggestion_id,
                title=rec_model.suggestion_title,
                category=rec_model.category,
                emotion_trigger=rec_model.emotion_trigger,
                description=rec_model.suggestion_text,
                action_step=rec_model.action_step,
                status=rec_model.status,
                created_at=rec_model.created_at,
            )
        )

    return RecommendationResponse(
        dominant_emotion=dominant_emotion,
        analysis_id=target_analysis_id,
        recommendations=persisted_items,
    )


@router.post(
    "/recommendations/{feedback_id}/feedback",
    response_model=FeedbackResponse,
    summary="Record user acceptance or rejection of a wellness recommendation",
)
def submit_feedback_endpoint(
    feedback_id: int,
    body: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeedbackResponse:
    """
    Update feedback status to 'accepted' or 'rejected'.
    Feeds directly into the acceptance rate metric (Target >= 75%).
    """
    record = (
        db.query(RecommendationFeedback)
        .filter(
            RecommendationFeedback.id == feedback_id,
            RecommendationFeedback.user_id == current_user.id,
        )
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation record #{feedback_id} not found.",
        )

    record.status = body.status
    record.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)

    return FeedbackResponse(
        id=record.id,
        suggestion_id=record.suggestion_id,
        status=record.status,
        updated_at=record.updated_at,
    )


@router.get(
    "/recommendations/analytics",
    response_model=AcceptanceAnalyticsResponse,
    summary="Get user suggestion acceptance metrics and target KPI evaluation",
)
def get_analytics_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AcceptanceAnalyticsResponse:
    """
    Calculate suggestion acceptance rate against the >=75% milestone benchmark.
    Acceptance Rate = Accepted / (Accepted + Rejected) * 100%
    """
    records = (
        db.query(RecommendationFeedback)
        .filter(RecommendationFeedback.user_id == current_user.id)
        .all()
    )

    accepted_count = sum(1 for r in records if r.status == "accepted")
    rejected_count = sum(1 for r in records if r.status == "rejected")
    pending_count = sum(1 for r in records if r.status == "pending")
    total_decided = accepted_count + rejected_count

    acceptance_rate = (
        round((accepted_count / total_decided) * 100.0, 1)
        if total_decided > 0
        else 0.0
    )
    target_met = acceptance_rate >= 75.0 if total_decided > 0 else False

    emotion_dist: dict[str, int] = {}
    for r in records:
        e = normalize_emotion(r.emotion_trigger)
        emotion_dist[e] = emotion_dist.get(e, 0) + 1

    return AcceptanceAnalyticsResponse(
        total_decided=total_decided,
        accepted_count=accepted_count,
        rejected_count=rejected_count,
        pending_count=pending_count,
        acceptance_rate=acceptance_rate,
        target_met=target_met,
        target_threshold=75.0,
        dominant_emotion_distribution=emotion_dist,
    )


@router.get(
    "/recommendations/habits",
    summary="Get user's accepted mindful habits and wellness practices",
)
def get_user_habits_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Retrieve all recommendations that the user has marked as 'accepted' ('✓ I'll try this').
    """
    records = (
        db.query(RecommendationFeedback)
        .filter(
            RecommendationFeedback.user_id == current_user.id,
            RecommendationFeedback.status == "accepted",
        )
        .order_by(RecommendationFeedback.updated_at.desc())
        .all()
    )

    habits = [
        {
            "id": r.id,
            "analysis_id": r.analysis_id,
            "suggestion_id": r.suggestion_id,
            "title": r.suggestion_title,
            "description": r.suggestion_text,
            "category": r.category,
            "emotion_trigger": r.emotion_trigger,
            "action_step": r.action_step,
            "status": r.status,
            "accepted_at": r.updated_at.isoformat() if r.updated_at else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]
    return {"total": len(habits), "habits": habits}

