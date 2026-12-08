"""
routes/admin.py – Administrator monitoring, rejected-recommendation insights, audit trail,
API latency metrics, and in-UI throughput benchmark endpoints.

All routes require an authenticated administrator (`Depends(require_admin)`).
Regular users receive HTTP 403 Forbidden.
"""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc

from backend.database import get_db
from backend.models.db_models import User, AnalysisHistory, RecommendationFeedback
from backend.routes.auth import require_admin
from backend.services.emotion import get_emotion_classifier
from backend.services.recommendation import normalize_emotion

router = APIRouter(prefix="/admin", tags=["admin"])


class AdminBenchmarkRequest(BaseModel):
    entries: int = Field(default=100, ge=1, le=500)


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _unwrap_query(val, default):
    unwrapped = getattr(val, "default", val)
    return unwrapped if isinstance(unwrapped, type(default)) else default


@router.get("/overview", summary="Platform-wide analytics, 30-day usage, and emotion insights")
def get_admin_overview(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    users = db.query(User).all()
    analyses = db.query(AnalysisHistory).order_by(desc(AnalysisHistory.created_at)).all()
    feedbacks = db.query(RecommendationFeedback).all()

    now = datetime.now(timezone.utc)
    cutoff_30d = now - timedelta(days=30)

    active_user_ids: set[int] = set()
    analyses_30d = 0
    emotion_dist: Counter = Counter()
    sentiment_dist: Counter = Counter()
    daily_map: dict[str, dict[str, int]] = defaultdict(
        lambda: {"analyses": 0, "accepted": 0, "rejected": 0}
    )

    clf = get_emotion_classifier()
    crisis_count = 0
    low_conf_count = 0

    for a in analyses:
        emo = normalize_emotion(a.dominant_emotion)
        emotion_dist[emo] += 1
        sentiment_dist[a.sentiment_label or "Neutral"] += 1

        if clf.check_crisis(a.original_text or ""):
            crisis_count += 1
        scores = a.emotion_scores
        if scores:
            _top, uncertain, _note = clf._evaluate_uncertainty(scores)
            if uncertain:
                low_conf_count += 1

        dt = _as_utc(a.created_at)
        if dt and dt >= cutoff_30d:
            analyses_30d += 1
            active_user_ids.add(a.user_id)
            day_key = dt.strftime("%Y-%m-%d")
            daily_map[day_key]["analyses"] += 1

    accepted_count = 0
    rejected_count = 0
    pending_count = 0

    for f in feedbacks:
        if f.status == "accepted":
            accepted_count += 1
        elif f.status == "rejected":
            rejected_count += 1
        else:
            pending_count += 1

        dt = _as_utc(f.updated_at or f.created_at)
        if dt and dt >= cutoff_30d:
            active_user_ids.add(f.user_id)
            day_key = dt.strftime("%Y-%m-%d")
            if f.status == "accepted":
                daily_map[day_key]["accepted"] += 1
            elif f.status == "rejected":
                daily_map[day_key]["rejected"] += 1

    total_decided = accepted_count + rejected_count
    acceptance_rate = round((accepted_count / total_decided) * 100.0, 1) if total_decided else 0.0
    rejection_rate = round((rejected_count / total_decided) * 100.0, 1) if total_decided else 0.0

    daily_trends = [
        {"date": day, **daily_map[day]}
        for day in sorted(daily_map.keys())
    ]

    return {
        "total_users": len(users),
        "admin_users": sum(1 for u in users if u.role == "admin"),
        "active_users_30d": len(active_user_ids),
        "total_analyses": len(analyses),
        "analyses_30d": analyses_30d,
        "total_recommendations": len(feedbacks),
        "accepted_count": accepted_count,
        "rejected_count": rejected_count,
        "pending_count": pending_count,
        "acceptance_rate": acceptance_rate,
        "rejection_rate": rejection_rate,
        "target_threshold": 80.0,
        "target_met": acceptance_rate >= 80.0 if total_decided > 0 else False,
        "crisis_flagged_count": crisis_count,
        "low_confidence_count": low_conf_count,
        "emotion_distribution": dict(emotion_dist),
        "sentiment_distribution": dict(sentiment_dist),
        "daily_trends_30d": daily_trends,
    }


@router.get(
    "/rejected-recommendations",
    summary="Inspect recommendations users rejected or were unsatisfied with",
)
def get_rejected_recommendations(
    emotion: str = Query(default="", description="Optional emotion trigger filter"),
    category: str = Query(default="", description="Optional category filter"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    emo_filter = _unwrap_query(emotion, "").strip().lower()
    if emo_filter == "calm":
        emo_filter = "neutral"
    cat_filter = _unwrap_query(category, "").strip().lower()

    all_feedbacks = (
        db.query(RecommendationFeedback)
        .order_by(desc(RecommendationFeedback.updated_at))
        .all()
    )
    users_by_id = {u.id: u for u in db.query(User).all()}
    analyses_by_id = {a.id: a for a in db.query(AnalysisHistory).all()}

    # Aggregate decided stats per suggestion_id across all users
    sug_stats: dict[str, dict] = {}
    emo_rej_counts: Counter = Counter()
    emo_decided_counts: Counter = Counter()

    for f in all_feedbacks:
        if f.status not in ("accepted", "rejected"):
            continue
        emo_key = normalize_emotion(f.emotion_trigger)
        emo_decided_counts[emo_key] += 1
        if f.status == "rejected":
            emo_rej_counts[emo_key] += 1

        entry = sug_stats.setdefault(
            f.suggestion_id,
            {
                "suggestion_id": f.suggestion_id,
                "title": f.suggestion_title,
                "category": f.category,
                "emotion_trigger": emo_key,
                "accepted_count": 0,
                "rejected_count": 0,
                "total_decided": 0,
                "rejection_rate": 0.0,
            },
        )
        entry["total_decided"] += 1
        if f.status == "accepted":
            entry["accepted_count"] += 1
        else:
            entry["rejected_count"] += 1

    for entry in sug_stats.values():
        td = entry["total_decided"]
        entry["rejection_rate"] = round((entry["rejected_count"] / td) * 100.0, 1) if td else 0.0

    summary_by_suggestion = sorted(
        [e for e in sug_stats.values() if e["rejected_count"] > 0],
        key=lambda x: (x["rejected_count"], x["rejection_rate"]),
        reverse=True,
    )

    summary_by_emotion = [
        {
            "emotion": emo,
            "rejected_count": emo_rej_counts.get(emo, 0),
            "total_decided": td,
            "rejection_rate": round((emo_rej_counts.get(emo, 0) / td) * 100.0, 1) if td else 0.0,
        }
        for emo, td in sorted(emo_decided_counts.items(), key=lambda x: emo_rej_counts.get(x[0], 0), reverse=True)
    ]

    recent_rejected: list[dict] = []
    for f in all_feedbacks:
        if f.status != "rejected":
            continue
        emo_norm = normalize_emotion(f.emotion_trigger)
        if emo_filter and emo_filter != "all" and emo_norm != emo_filter:
            continue
        if cat_filter and cat_filter != "all" and (f.category or "").lower() != cat_filter:
            continue

        u = users_by_id.get(f.user_id)
        a = analyses_by_id.get(f.analysis_id) if f.analysis_id else None
        recent_rejected.append(
            {
                "feedback_id": f.id,
                "suggestion_id": f.suggestion_id,
                "title": f.suggestion_title,
                "category": f.category,
                "emotion_trigger": emo_norm,
                "action_step": f.action_step,
                "user_id": f.user_id,
                "user_name": u.name if u else "Unknown",
                "user_email": u.email if u else "",
                "analysis_id": f.analysis_id,
                "analysis_excerpt": (a.original_text[:160] + ("…" if len(a.original_text) > 160 else "")) if a else "",
                "rejected_at": f.updated_at.isoformat() if f.updated_at else None,
            }
        )

    return {
        "total_rejected": sum(1 for f in all_feedbacks if f.status == "rejected"),
        "filtered_count": len(recent_rejected),
        "summary_by_suggestion": summary_by_suggestion,
        "summary_by_emotion": summary_by_emotion,
        "recent_rejected": recent_rejected,
    }


@router.get("/users", summary="List registered users and their activity counts")
def get_admin_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    users = db.query(User).order_by(desc(User.created_at)).all()
    analyses = db.query(AnalysisHistory).all()
    feedbacks = db.query(RecommendationFeedback).all()

    analysis_counts = Counter(a.user_id for a in analyses)
    accepted_counts = Counter(f.user_id for f in feedbacks if f.status == "accepted")
    rejected_counts = Counter(f.user_id for f in feedbacks if f.status == "rejected")

    items = [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "age": u.age,
            "gender": u.gender,
            "occupation": u.occupation,
            "wellness_goal": u.wellness_goal,
            "analyses_count": analysis_counts.get(u.id, 0),
            "accepted_habits_count": accepted_counts.get(u.id, 0),
            "rejected_count": rejected_counts.get(u.id, 0),
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ]
    return {"total": len(items), "users": items}


@router.get("/audit-trail", summary="Linked end-to-end audit trail across analyses and recommendations")
def get_admin_audit_trail(
    limit: int = Query(default=100, ge=1, le=500),
    emotion: str = Query(default=""),
    flagged_only: bool = Query(default=False),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    lim = _unwrap_query(limit, 100)
    emo_filter = _unwrap_query(emotion, "").strip().lower()
    if emo_filter == "calm":
        emo_filter = "neutral"
    flag_only = _unwrap_query(flagged_only, False)

    analyses = db.query(AnalysisHistory).order_by(desc(AnalysisHistory.created_at)).limit(500).all()
    users_by_id = {u.id: u for u in db.query(User).all()}
    feedbacks_by_analysis: dict[int, list[RecommendationFeedback]] = defaultdict(list)
    for f in db.query(RecommendationFeedback).all():
        if f.analysis_id is not None:
            feedbacks_by_analysis[f.analysis_id].append(f)

    clf = get_emotion_classifier()
    rows: list[dict] = []

    for a in analyses:
        emo_norm = normalize_emotion(a.dominant_emotion)
        if emo_filter and emo_filter != "all" and emo_norm != emo_filter:
            continue

        scores = a.emotion_scores
        top_conf = 0.0
        uncertain = False
        if scores:
            top_conf, uncertain, _ = clf._evaluate_uncertainty(scores)
        crisis = clf.check_crisis(a.original_text or "")

        if flag_only and not (uncertain or crisis):
            continue

        u = users_by_id.get(a.user_id)
        fbs = feedbacks_by_analysis.get(a.id, [])
        rows.append(
            {
                "analysis_id": a.id,
                "user_id": a.user_id,
                "user_name": u.name if u else "Unknown",
                "user_email": u.email if u else "",
                "source_type": a.source_type,
                "dominant_emotion": emo_norm,
                "top_confidence": top_conf,
                "uncertainty_flag": uncertain,
                "crisis_flag": crisis,
                "sentiment_label": a.sentiment_label,
                "compound_score": a.compound_score,
                "recs_total": len(fbs),
                "recs_accepted": sum(1 for x in fbs if x.status == "accepted"),
                "recs_rejected": sum(1 for x in fbs if x.status == "rejected"),
                "text_excerpt": a.original_text[:180] + ("…" if len(a.original_text) > 180 else ""),
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
        )
        if len(rows) >= lim:
            break

    return {"total": len(rows), "items": rows}


@router.get("/api-metrics", summary="Live API request counts, latency, and error rates")
def get_admin_api_metrics(_admin: User = Depends(require_admin)) -> dict:
    from backend.main import get_api_metrics_snapshot

    return get_api_metrics_snapshot()


@router.post("/benchmark", summary="Run throughput benchmark directly from the Admin UI")
def run_admin_benchmark(
    body: AdminBenchmarkRequest,
    _admin: User = Depends(require_admin),
) -> dict:
    from scripts.benchmark_throughput import run_benchmark

    return run_benchmark(
        num_entries=body.entries,
        batch_size=32,
        save_report=(body.entries == 500),
    )
