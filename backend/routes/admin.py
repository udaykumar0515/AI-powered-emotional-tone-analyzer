"""
routes/admin.py – Administrator monitoring, rejected-recommendation insights,
privacy-redacted audit trails, model performance metrics, API latency metrics,
and in-UI throughput benchmark endpoints.

All routes require an authenticated administrator (`Depends(require_admin)`).
Regular users receive HTTP 403 Forbidden.
User PII (names/emails) and raw private journal text are masked in Admin views.
"""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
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

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_EVAL_SUMMARY_PATH = _PROJECT_ROOT / "backend" / "models" / "trained_emotion_model" / "evaluation_summary.json"
_DOCS_EVAL_PATH = _PROJECT_ROOT / "docs" / "evaluation_results.json"
_BENCH_RESULTS_PATH = _PROJECT_ROOT / "docs" / "benchmark_results.json"

_REDACTED_IDENTITY = "[Redacted]"
_REDACTED_JOURNAL = "[Redacted — Private Journal Entry]"
_DISTRESS_EMOTIONS = {"anger", "fear", "sadness"}


class AdminBenchmarkRequest(BaseModel):
    entries: int = Field(default=100, ge=1, le=500)


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _unwrap_query(val, default):
    unwrapped = getattr(val, "default", val)
    return unwrapped if isinstance(unwrapped, type(default)) else default


def _parse_timeframe(tf: str) -> tuple[str, int | None]:
    cleaned = (tf or "30d").strip().lower()
    if cleaned in ("7d", "7", "7 days"):
        return "7d", 7
    if cleaned in ("all", "all time", "all_time"):
        return "all", None
    return "30d", 30


@router.get("/overview", summary="Platform-wide analytics, team sentiment moving average, and emotion insights")
def get_admin_overview(
    timeframe: str = Query(default="30d", description="Time window: 7d, 30d, or all"),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    tf_raw = _unwrap_query(timeframe, "30d")
    tf_key, days_window = _parse_timeframe(tf_raw)

    users = db.query(User).all()
    analyses = db.query(AnalysisHistory).order_by(desc(AnalysisHistory.created_at)).all()
    feedbacks = db.query(RecommendationFeedback).all()

    now = datetime.now(timezone.utc)
    cutoff_7d = now - timedelta(days=7)
    cutoff_30d = now - timedelta(days=30)
    cutoff_period = (now - timedelta(days=days_window)) if days_window else None

    active_7d_ids: set[int] = set()
    active_30d_ids: set[int] = set()
    active_period_ids: set[int] = set()

    analyses_30d = 0
    analyses_period = 0
    emotion_dist: Counter = Counter()
    sentiment_dist: Counter = Counter()

    daily_30d_map: dict[str, dict] = defaultdict(
        lambda: {"analyses": 0, "accepted": 0, "rejected": 0, "compounds": []}
    )
    daily_period_map: dict[str, dict] = defaultdict(
        lambda: {"analyses": 0, "accepted": 0, "rejected": 0, "compounds": []}
    )

    clf = get_emotion_classifier()
    crisis_count = 0
    low_conf_count = 0
    period_compounds: list[float] = []
    period_distress_count = 0

    for a in analyses:
        dt = _as_utc(a.created_at)
        in_period = cutoff_period is None or (dt is not None and dt >= cutoff_period)

        if dt and dt >= cutoff_7d:
            active_7d_ids.add(a.user_id)
        if dt and dt >= cutoff_30d:
            analyses_30d += 1
            active_30d_ids.add(a.user_id)
            day_key_30 = dt.strftime("%Y-%m-%d")
            daily_30d_map[day_key_30]["analyses"] += 1
            daily_30d_map[day_key_30]["compounds"].append(float(a.compound_score or 0.0))

        if not in_period:
            continue

        analyses_period += 1
        active_period_ids.add(a.user_id)

        emo = normalize_emotion(a.dominant_emotion)
        emotion_dist[emo] += 1
        sent_label = a.sentiment_label or "Neutral"
        sentiment_dist[sent_label] += 1

        comp = float(a.compound_score or 0.0)
        period_compounds.append(comp)
        if sent_label == "Negative" or emo in _DISTRESS_EMOTIONS:
            period_distress_count += 1

        if clf.check_crisis(a.original_text or ""):
            crisis_count += 1
        scores = a.emotion_scores
        if scores:
            _top, uncertain, _note = clf._evaluate_uncertainty(scores)
            if uncertain:
                low_conf_count += 1

        if dt:
            day_key = dt.strftime("%Y-%m-%d")
            daily_period_map[day_key]["analyses"] += 1
            daily_period_map[day_key]["compounds"].append(comp)

    accepted_count = 0
    rejected_count = 0
    pending_count = 0

    for f in feedbacks:
        dt = _as_utc(f.updated_at or f.created_at)
        in_period = cutoff_period is None or (dt is not None and dt >= cutoff_period)

        if dt and dt >= cutoff_7d:
            active_7d_ids.add(f.user_id)
        if dt and dt >= cutoff_30d:
            active_30d_ids.add(f.user_id)
            day_key_30 = dt.strftime("%Y-%m-%d")
            if f.status == "accepted":
                daily_30d_map[day_key_30]["accepted"] += 1
            elif f.status == "rejected":
                daily_30d_map[day_key_30]["rejected"] += 1

        if not in_period:
            continue

        if f.status == "accepted":
            accepted_count += 1
        elif f.status == "rejected":
            rejected_count += 1
        else:
            pending_count += 1

        if dt:
            active_period_ids.add(f.user_id)
            day_key = dt.strftime("%Y-%m-%d")
            if f.status == "accepted":
                daily_period_map[day_key]["accepted"] += 1
            elif f.status == "rejected":
                daily_period_map[day_key]["rejected"] += 1

    total_decided = accepted_count + rejected_count
    acceptance_rate = round((accepted_count / total_decided) * 100.0, 1) if total_decided else 0.0
    rejection_rate = round((rejected_count / total_decided) * 100.0, 1) if total_decided else 0.0

    def _build_daily_series(source_map: dict[str, dict]) -> list[dict]:
        rows: list[dict] = []
        rolling_window: list[float] = []
        for day in sorted(source_map.keys()):
            bucket = source_map[day]
            comps = bucket["compounds"]
            avg_comp = round(sum(comps) / len(comps), 3) if comps else 0.0
            if comps:
                rolling_window.append(avg_comp)
                if len(rolling_window) > 7:
                    rolling_window.pop(0)
            mov_avg = round(sum(rolling_window) / len(rolling_window), 3) if rolling_window else 0.0
            rows.append(
                {
                    "date": day,
                    "analyses": bucket["analyses"],
                    "accepted": bucket["accepted"],
                    "rejected": bucket["rejected"],
                    "avg_compound": avg_comp,
                    "moving_avg_compound": mov_avg,
                    "in_distress_zone": mov_avg <= -0.05,
                }
            )
        return rows

    daily_trends_30d = _build_daily_series(daily_30d_map)
    daily_trends_period = _build_daily_series(daily_period_map)
    team_sentiment_14d = daily_trends_period[-14:] if daily_trends_period else []

    regular_users = sum(1 for u in users if u.role != "admin")
    admin_users = sum(1 for u in users if u.role == "admin")
    mean_compound = round(sum(period_compounds) / len(period_compounds), 3) if period_compounds else 0.0
    team_pulse_index = round(((mean_compound + 1.0) / 2.0) * 100.0, 1) if period_compounds else 50.0
    burnout_risk_pct = round((period_distress_count / analyses_period) * 100.0, 1) if analyses_period else 0.0
    avg_per_user = round(analyses_period / max(1, regular_users), 1) if analyses_period else 0.0

    return {
        "timeframe": tf_key,
        "privacy_redacted": True,
        "total_users": len(users),
        "regular_users": regular_users,
        "admin_users": admin_users,
        "active_users_7d": len(active_7d_ids),
        "active_users_30d": len(active_30d_ids),
        "active_users_period": len(active_period_ids),
        "total_analyses": len(analyses),
        "analyses_30d": analyses_30d,
        "analyses_period": analyses_period,
        "avg_analyses_per_user": avg_per_user,
        "mean_compound_score": mean_compound,
        "team_pulse_index": team_pulse_index,
        "burnout_risk_pct": burnout_risk_pct,
        "distress_boundary_high": 0.05,
        "distress_boundary_low": -0.05,
        "total_recommendations": accepted_count + rejected_count + pending_count,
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
        "daily_trends_30d": daily_trends_30d,
        "daily_trends": daily_trends_period,
        "team_sentiment_14d": team_sentiment_14d,
    }


@router.get(
    "/rejected-recommendations",
    summary="Inspect recommendations users rejected or were unsatisfied with (privacy-redacted)",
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

        recent_rejected.append(
            {
                "feedback_id": f.id,
                "suggestion_id": f.suggestion_id,
                "title": f.suggestion_title,
                "category": f.category,
                "emotion_trigger": emo_norm,
                "action_step": f.action_step,
                "user_id": f.user_id,
                "user_name": _REDACTED_IDENTITY,
                "user_email": _REDACTED_IDENTITY,
                "analysis_id": f.analysis_id,
                "analysis_excerpt": _REDACTED_JOURNAL,
                "rejected_at": f.updated_at.isoformat() if f.updated_at else None,
            }
        )

    return {
        "privacy_redacted": True,
        "total_rejected": sum(1 for f in all_feedbacks if f.status == "rejected"),
        "filtered_count": len(recent_rejected),
        "summary_by_suggestion": summary_by_suggestion,
        "summary_by_emotion": summary_by_emotion,
        "recent_rejected": recent_rejected,
    }


@router.get("/users", summary="List anonymized registered user statistics (PII redacted)")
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
    last_active: dict[int, datetime] = {}
    for a in analyses:
        dt = _as_utc(a.created_at)
        if dt and (a.user_id not in last_active or dt > last_active[a.user_id]):
            last_active[a.user_id] = dt

    items = [
        {
            "id": u.id,
            "name": _REDACTED_IDENTITY,
            "email": _REDACTED_IDENTITY,
            "role": u.role,
            "age": u.age,
            "gender": u.gender,
            "occupation": u.occupation,
            "wellness_goal": u.wellness_goal,
            "analyses_count": analysis_counts.get(u.id, 0),
            "accepted_habits_count": accepted_counts.get(u.id, 0),
            "rejected_count": rejected_counts.get(u.id, 0),
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "last_active_at": last_active[u.id].isoformat() if u.id in last_active else None,
        }
        for u in users
    ]
    return {"privacy_redacted": True, "total": len(items), "users": items}


@router.get("/audit-trail", summary="Privacy-redacted audit trail across analyses and recommendations")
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

        fbs = feedbacks_by_analysis.get(a.id, [])
        rows.append(
            {
                "analysis_id": a.id,
                "user_id": a.user_id,
                "user_name": _REDACTED_IDENTITY,
                "user_email": _REDACTED_IDENTITY,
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
                "text_excerpt": _REDACTED_JOURNAL,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
        )
        if len(rows) >= lim:
            break

    return {"privacy_redacted": True, "total": len(rows), "items": rows}


@router.get("/model-metrics", summary="Model evaluation report, per-emotion metrics, and calibrated thresholds")
def get_admin_model_metrics(_admin: User = Depends(require_admin)) -> dict:
    eval_summary: dict = {}
    if _EVAL_SUMMARY_PATH.exists():
        eval_summary = json.loads(_EVAL_SUMMARY_PATH.read_text(encoding="utf-8"))

    docs_eval: dict = {}
    if _DOCS_EVAL_PATH.exists():
        docs_eval = json.loads(_DOCS_EVAL_PATH.read_text(encoding="utf-8"))

    bench_report: dict = {}
    if _BENCH_RESULTS_PATH.exists():
        bench_report = json.loads(_BENCH_RESULTS_PATH.read_text(encoding="utf-8"))

    return {
        "base_model": eval_summary.get("base_model", "distilbert-base-uncased"),
        "best_epoch": eval_summary.get("best_epoch", 1),
        "test_macro_f1": eval_summary.get("test_macro_f1", 0.0),
        "test_micro_f1": eval_summary.get("test_micro_f1", 0.0),
        "test_macro_precision": eval_summary.get("test_macro_precision", 0.0),
        "test_macro_recall": eval_summary.get("test_macro_recall", 0.0),
        "exact_match_accuracy": eval_summary.get("exact_match_accuracy", 0.0),
        "hamming_loss": eval_summary.get("hamming_loss", 0.0),
        "test_loss": eval_summary.get("test_loss", 0.0),
        "per_class_metrics": eval_summary.get("per_class_metrics", {}),
        "optimal_thresholds": eval_summary.get("optimal_thresholds", {}),
        "confusion_pairs": eval_summary.get("error_analysis", {}).get("confusion_pairs", {}),
        "semeval_polarity": docs_eval.get("semeval_polarity", {}),
        "comparison_models": docs_eval.get("comparison", {}).get("models", []),
        "benchmark_summary": bench_report,
    }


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
