"""
routes/recommendation.py – Wellness recommendations, feedback tracking, and trend insights.

Endpoints:
- POST   /recommend                        – Generate tailored suggestions for an analysis
- POST   /recommendations/{id}/feedback    – Record user feedback ('accepted' or 'rejected')
- POST   /recommendations/{id}/retry       – Swap a suggestion for a fresh alternative
- DELETE /recommendations/{id}             – Remove a saved habit / feedback record
- GET    /recommendations/analytics        – Acceptance rate against >=80% target
- GET    /recommendations/habits           – List user's accepted habits
- GET    /recommendations/trend-insights   – Link repeated stress/emotion trends to actions
"""

from collections import Counter
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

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
from backend.services.recommendation import (
    generate_recommendations,
    get_alternative_recommendation,
    normalize_emotion,
)

router = APIRouter(tags=["recommendations"])


def _user_feedback_preferences(db: Session, user_id: int) -> tuple[set[str], set[str]]:
    """Return (rejected_ids, accepted_ids) for personalized recommendation ranking."""
    prior = (
        db.query(RecommendationFeedback)
        .filter(RecommendationFeedback.user_id == user_id)
        .all()
    )
    rejected = {r.suggestion_id for r in prior if r.status == "rejected"}
    accepted = {r.suggestion_id for r in prior if r.status == "accepted"}
    return rejected, accepted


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
    Generate evidence-based suggestions personalized to the user's emotional state
    and prior feedback history.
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

    rejected_ids, accepted_ids = _user_feedback_preferences(db, current_user.id)
    raw_items = generate_recommendations(
        dominant_emotion=dominant_emotion,
        emotions=emotions_dict,
        limit=body.limit,
        exclude_ids=rejected_ids,
        deprioritize_ids=accepted_ids,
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
    Feeds directly into the acceptance rate metric (Target >= 80%).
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


@router.post(
    "/recommendations/{feedback_id}/retry",
    response_model=RecommendationItem,
    summary="Swap a recommendation for a fresh alternative suggestion",
)
def retry_recommendation_endpoint(
    feedback_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationItem:
    """Replace an existing suggestion with an unseen alternative for the same emotion."""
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

    excluded = {record.suggestion_id}
    if record.analysis_id is not None:
        siblings = (
            db.query(RecommendationFeedback)
            .filter(
                RecommendationFeedback.analysis_id == record.analysis_id,
                RecommendationFeedback.user_id == current_user.id,
            )
            .all()
        )
        excluded.update(s.suggestion_id for s in siblings)
    rejected_ids, _ = _user_feedback_preferences(db, current_user.id)
    excluded.update(rejected_ids)

    alt = get_alternative_recommendation(record.emotion_trigger, exclude_ids=excluded)
    record.suggestion_id = alt["suggestion_id"]
    record.suggestion_title = alt["title"]
    record.suggestion_text = alt["description"]
    record.category = alt["category"]
    record.emotion_trigger = alt["emotion_trigger"]
    record.action_step = alt["action_step"]
    record.status = "pending"
    record.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)

    return RecommendationItem(
        id=record.id,
        suggestion_id=record.suggestion_id,
        title=record.suggestion_title,
        category=record.category,
        emotion_trigger=record.emotion_trigger,
        description=record.suggestion_text,
        action_step=record.action_step,
        status=record.status,
        created_at=record.created_at,
    )


@router.delete(
    "/recommendations/{feedback_id}",
    summary="Remove a saved habit or recommendation feedback record",
)
def delete_recommendation_endpoint(
    feedback_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Allow users to remove a saved habit from their habits list."""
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
    db.delete(record)
    db.commit()
    return {"status": "deleted", "id": feedback_id}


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
    Calculate suggestion acceptance rate against the >=80% satisfaction target.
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
    target_met = acceptance_rate >= 80.0 if total_decided > 0 else False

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
        target_threshold=80.0,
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
    """Retrieve all recommendations that the user has marked as 'accepted'."""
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


@router.get(
    "/recommendations/trend-insights",
    summary="Link recent emotional trends to tailored preventive wellness suggestions",
)
def get_trend_insights_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Analyze the user's last 10 reflections and connect repeated patterns to wellness actions."""
    recent = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.user_id == current_user.id)
        .order_by(desc(AnalysisHistory.created_at))
        .limit(10)
        .all()
    )
    if not recent:
        return {
            "trend_detected": False,
            "dominant_pattern": None,
            "pattern_count": 0,
            "sample_size": 0,
            "summary": "Submit reflections to unlock personalized emotional trend insights.",
            "suggestions": [],
        }

    counts = Counter(normalize_emotion(r.dominant_emotion) for r in recent)
    stress_emos = ["fear", "sadness", "anger"]
    stress_counts = {e: counts.get(e, 0) for e in stress_emos}
    top_stress = max(stress_emos, key=lambda e: stress_counts[e])
    top_stress_cnt = stress_counts[top_stress]
    total_stress = sum(stress_counts.values())

    rejected_ids, accepted_ids = _user_feedback_preferences(db, current_user.id)

    if top_stress_cnt >= 2 or total_stress >= 3:
        target_emo = top_stress if top_stress_cnt > 0 else "fear"
        suggestions = generate_recommendations(
            dominant_emotion=target_emo,
            limit=2,
            exclude_ids=rejected_ids,
            deprioritize_ids=accepted_ids,
        )
        return {
            "trend_detected": True,
            "dominant_pattern": target_emo,
            "pattern_count": top_stress_cnt,
            "sample_size": len(recent),
            "summary": (
                f"Detected {total_stress} stress or heavy-tone reflections across your last "
                f"{len(recent)} entries (most frequent: {target_emo.capitalize()}). "
                "Here are targeted restorative actions tailored to this pattern:"
            ),
            "suggestions": suggestions,
        }

    top_overall, top_cnt = counts.most_common(1)[0]
    display_label = "Calm" if top_overall == "neutral" else top_overall.capitalize()
    suggestions = generate_recommendations(
        dominant_emotion=top_overall,
        limit=2,
        exclude_ids=rejected_ids,
        deprioritize_ids=accepted_ids,
    )
    return {
        "trend_detected": True,
        "dominant_pattern": top_overall,
        "pattern_count": top_cnt,
        "sample_size": len(recent),
        "summary": (
            f"Your recent {len(recent)} reflections trend toward {display_label} ({top_cnt}/{len(recent)}). "
            "Continue reinforcing this steady baseline with these micro-practices:"
        ),
        "suggestions": suggestions,
    }
