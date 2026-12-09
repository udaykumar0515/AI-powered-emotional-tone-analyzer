"""
seed_realistic_data.py – Environment-configured database seeding utility.
Promotes ADMIN_EMAILS[0] (or SEED_ADMIN_EMAIL) to 'admin', optionally demotes
SEED_DEMOTE_EMAIL to 'user' while preserving analytics, creates 5 realistic user
accounts with complete profiles, and seeds multi-day reflections + feedback.
Passwords are read exclusively from environment variables (.env) and never committed.
"""

from datetime import datetime, timedelta, timezone
import json
import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from dotenv import load_dotenv

load_dotenv(_ROOT / ".env", override=True)

from backend.database import SessionLocal, init_db
from backend.models.db_models import AnalysisHistory, RecommendationFeedback, User
from backend.services.auth import hash_password
from backend.services.emotion import get_emotion_classifier
from backend.services.nlp import analyse_many
from backend.services.recommendation import generate_recommendations

ADMIN_EMAIL = (
    os.getenv("SEED_ADMIN_EMAIL", "").strip()
    or os.getenv("ADMIN_EMAILS", "").split(",")[0].strip()
).lower()
ADMIN_DEFAULT_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "").strip()
DEMO_USER_PASSWORD = os.getenv("SEED_DEMO_PASSWORD", "").strip()
PREVIOUS_USER_EMAIL = os.getenv("SEED_DEMOTE_EMAIL", "").strip().lower()

MOCK_USERS = [
    {
        "name": "Sai Kiran",
        "email": "sai.kiran@wellness.demo",
        "age": 24,
        "gender": "Male",
        "occupation": "Software Engineer",
        "wellness_goal": "Stress & Work-Life Balance",
    },
    {
        "name": "Bhanu Prakash",
        "email": "bhanu.prakash@wellness.demo",
        "age": 27,
        "gender": "Male",
        "occupation": "Data Analyst",
        "wellness_goal": "Focus & Deep Work",
    },
    {
        "name": "Manikanta Rao",
        "email": "manikanta.rao@wellness.demo",
        "age": 29,
        "gender": "Male",
        "occupation": "Product Designer",
        "wellness_goal": "Calm & Anxiety Relief",
    },
    {
        "name": "Sneha Reddy",
        "email": "sneha.reddy@wellness.demo",
        "age": 25,
        "gender": "Female",
        "occupation": "QA Lead",
        "wellness_goal": "Emotional Resilience",
    },
    {
        "name": "Lokesh Verma",
        "email": "lokesh.verma@wellness.demo",
        "age": 31,
        "gender": "Male",
        "occupation": "DevOps Engineer",
        "wellness_goal": "Sleep & Burnout Recovery",
    },
]

# 50 realistic reflections distributed across 10 days (5 per day)
REFLECTIONS_BY_DAY: list[tuple[int, int, str, str]] = [
    # Day -9 (5 entries)
    (9, 0, "Overwhelmed by the sprint backlog and worried the integration tests will fail before deployment.", "rejected"),
    (9, 1, "Feeling grateful for how smoothly the architecture review went with the senior team today.", "accepted"),
    (9, 2, "Spent two quiet hours organizing design tokens and documentation; mind feels steady and calm.", "accepted"),
    (9, 3, "Frustrated that our staging environment went down right in the middle of regression checks.", "rejected"),
    (9, 4, "Exhausted after late-night incident alerts; missing uninterrupted sleep this week.", "accepted"),
    # Day -8 (5 entries)
    (8, 0, "Unexpectedly got praised in the client sync for resolving the memory leak ahead of schedule!", "accepted"),
    (8, 1, "Tight deadline on the quarterly dashboard report is making me anxious about edge cases.", "accepted"),
    (8, 2, "Taking a slow walk between data pipeline runs helped clear my head completely.", "accepted"),
    (8, 3, "Disappointed that the UI polish ticket got pushed to next month again.", "rejected"),
    (8, 4, "Steady day automating Terraform checks with zero pager interruptions.", "accepted"),
    # Day -7 (5 entries)
    (7, 0, "Annoyed by repeated last-minute requirement changes without updating acceptance criteria.", "rejected"),
    (7, 1, "Really thrilled to uncover a clean insight in the customer retention dataset today!", "accepted"),
    (7, 2, "Feeling nervous before presenting the new onboarding prototype to leadership tomorrow.", "accepted"),
    (7, 3, "Calm morning pairing with a junior teammate on automated API assertions.", "accepted"),
    (7, 4, "Shocked to see latency drop by 65% after tuning our database connection pool!", "accepted"),
    # Day -6 (5 entries)
    (6, 0, "Feeling lonely working remotely all week and missing casual hallway chats with teammates.", "accepted"),
    (6, 1, "Completed all SQL benchmarks before lunch and enjoyed an unhurried afternoon.", "accepted"),
    (6, 2, "Angry at myself for overlooking a subtle timezone bug in the scheduling flow.", "rejected"),
    (6, 3, "Proud of our squad for shipping zero-defect builds three days in a row!", "accepted"),
    (6, 4, "Worried the weekend migration window could run longer than planned.", "accepted"),
    # Day -5 (5 entries)
    (5, 0, "Super happy after mentoring an intern through their first successful pull request merge!", "accepted"),
    (5, 1, "Tired and down after spending hours debugging flaky CSV encoding issues.", "rejected"),
    (5, 2, "Surprised by how effective short 4-4-4-4 breathing breaks were during design critique.", "accepted"),
    (5, 3, "Irritated when notifications keep pulling me out of deep focus blocks.", "accepted"),
    (5, 4, "Peaceful evening wrap-up; all cluster health checks look green.", "accepted"),
    # Day -4 (5 entries)
    (4, 0, "Anxious about balancing performance review prep with upcoming release deliverables.", "rejected"),
    (4, 1, "Grateful to my manager for shielding the team from unnecessary meetings today.", "accepted"),
    (4, 2, "Feeling low energy today; struggling to stay motivated after back-to-back calls.", "accepted"),
    (4, 3, "Excited that our accessibility audit passed every single contrast check!", "accepted"),
    (4, 4, "Balanced and composed through the afternoon deployment checklist.", "accepted"),
    # Day -3 (5 entries)
    (3, 0, "Frustrated with slow CI runners blocking three urgent hotfix merges.", "rejected"),
    (3, 1, "Quietly satisfied finishing the cohort visualization ahead of Friday's demo.", "accepted"),
    (3, 2, "Scared that a single missed edge case might delay our team sign-off.", "accepted"),
    (3, 3, "Delighted by thoughtful peer feedback on our regression matrix!", "accepted"),
    (3, 4, "Feeling drained from context switching between monitoring alerts and planning.", "rejected"),
    # Day -2 (5 entries)
    (2, 0, "Energized and joyful after resolving the toughest concurrency race condition of the sprint!", "accepted"),
    (2, 1, "Calm afternoon cleaning up technical debt and writing clear docstrings.", "accepted"),
    (2, 2, "Sad that a close teammate is rotating to another project next quarter.", "accepted"),
    (2, 3, "Surprised when automated load tests finished in half the expected time!", "accepted"),
    (2, 4, "Tense waiting for security scan approvals before the cutoff hour.", "accepted"),
    # Day -1 (5 entries)
    (1, 0, "Happy with how responsive the backend feels after optimizing batch inference!", "accepted"),
    (1, 1, "Worried about presenting live metrics in tomorrow morning's review.", "rejected"),
    (1, 2, "Feeling grounded and focused after setting strict Slack quiet hours.", "accepted"),
    (1, 3, "Celebrated hitting 99% test coverage on core validation helpers!", "accepted"),
    (1, 4, "Mildly annoyed by noisy background alerts during deep work.", "rejected"),
    # Day 0 (5 entries)
    (0, 0, "Confident and optimistic heading into final product walkthrough with the mentor!", "accepted"),
    (0, 1, "Thankful for clean multi-day telemetry showing steady team improvement.", "accepted"),
    (0, 2, "Serene start to the morning with tea, clear priorities, and zero urgent fires.", "accepted"),
    (0, 3, "Thrilled to see all automated end-to-end checks green on the first try!", "accepted"),
    (0, 4, "Rested well overnight and ready to support the release smoothly.", "accepted"),
]


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        # 1. Detach previous user from admin role if SEED_DEMOTE_EMAIL is configured
        if PREVIOUS_USER_EMAIL:
            prev = db.query(User).filter(User.email == PREVIOUS_USER_EMAIL).first()
            if prev and prev.role != "user":
                prev.role = "user"
                db.commit()
                print(f"Updated {PREVIOUS_USER_EMAIL} role -> 'user' (analytics preserved).")

        # 2. Ensure dedicated admin account exists
        if ADMIN_EMAIL:
            admin_user = db.query(User).filter(User.email == ADMIN_EMAIL).first()
            if not admin_user:
                if not ADMIN_DEFAULT_PASSWORD:
                    raise RuntimeError("Set SEED_ADMIN_PASSWORD in .env to create the seed admin account.")
                admin_user = User(
                    name="Uday Kumar",
                    email=ADMIN_EMAIL,
                    password_hash=hash_password(ADMIN_DEFAULT_PASSWORD),
                    role="admin",
                    occupation="Platform Administrator",
                    wellness_goal="Platform Quality & Governance",
                    created_at=datetime.now(timezone.utc) - timedelta(days=15),
                )
                db.add(admin_user)
                db.commit()
                db.refresh(admin_user)
                print(f"Created dedicated admin account: {ADMIN_EMAIL}")
            elif admin_user.role != "admin":
                admin_user.role = "admin"
                db.commit()
                print(f"Promoted {ADMIN_EMAIL} role -> 'admin'.")

        # 3. Create 5 realistic named user accounts with full profiles
        user_objs: list[User] = []
        demo_pw_hash = hash_password(DEMO_USER_PASSWORD) if DEMO_USER_PASSWORD else ""
        for idx, spec in enumerate(MOCK_USERS):
            existing = db.query(User).filter(User.email == spec["email"]).first()
            if existing:
                existing.role = "user"
                existing.age = spec["age"]
                existing.gender = spec["gender"]
                existing.occupation = spec["occupation"]
                existing.wellness_goal = spec["wellness_goal"]
                db.commit()
                user_objs.append(existing)
            else:
                if not demo_pw_hash:
                    raise RuntimeError("Set SEED_DEMO_PASSWORD in .env to create demo member accounts.")
                u = User(
                    name=spec["name"],
                    email=spec["email"],
                    password_hash=demo_pw_hash,
                    role="user",
                    age=spec["age"],
                    gender=spec["gender"],
                    occupation=spec["occupation"],
                    wellness_goal=spec["wellness_goal"],
                    created_at=datetime.now(timezone.utc) - timedelta(days=12 - idx),
                )
                db.add(u)
                db.commit()
                db.refresh(u)
                user_objs.append(u)
        print(f"Verified 5 realistic users: {[u.name for u in user_objs]}")

        # 4. Seed 50 multi-day analyses if none exist yet for these 5 users
        seeded_ids = [u.id for u in user_objs]
        existing_seeded_count = (
            db.query(AnalysisHistory)
            .filter(AnalysisHistory.user_id.in_(seeded_ids))
            .count()
        )
        if existing_seeded_count >= 50:
            print(f"Found {existing_seeded_count} analyses already seeded for realistic users; skipping duplicates.")
            return

        now = datetime.now(timezone.utc)
        texts = [item[2] for item in REFLECTIONS_BY_DAY]
        vader_results = analyse_many(texts)
        clf = get_emotion_classifier()
        emo_results = clf.classify_many(texts)

        created_records = 0
        created_feedbacks = 0
        for idx, ((days_ago, user_slot, text, fb_status), vader, emo_res) in enumerate(
            zip(REFLECTIONS_BY_DAY, vader_results, emo_results)
        ):
            user_obj = user_objs[user_slot]
            ts = (now - timedelta(days=days_ago)).replace(
                hour=9 + (user_slot * 2) % 10,
                minute=(idx * 11) % 59,
                second=0,
                microsecond=0,
            )
            hist = AnalysisHistory(
                user_id=user_obj.id,
                original_text=text,
                dominant_emotion=emo_res["dominant_emotion"],
                emotion_scores_json=json.dumps(emo_res["emotions"]),
                sentiment_label=vader["sentiment_label"],
                compound_score=vader["compound_score"],
                source_type="text",
                created_at=ts,
            )
            db.add(hist)
            db.flush()
            created_records += 1

            recs = generate_recommendations(emo_res["dominant_emotion"], emotions=emo_res["emotions"], limit=2)
            for r_idx, rec in enumerate(recs):
                status = fb_status if r_idx == 0 else ("accepted" if idx % 3 != 0 else "pending")
                fb = RecommendationFeedback(
                    user_id=user_obj.id,
                    analysis_id=hist.id,
                    suggestion_id=rec["suggestion_id"],
                    suggestion_title=rec["title"],
                    suggestion_text=rec["description"],
                    category=rec["category"],
                    emotion_trigger=rec["emotion_trigger"],
                    action_step=rec["action_step"],
                    status=status,
                    created_at=ts + timedelta(minutes=2),
                    updated_at=ts + timedelta(minutes=4),
                )
                db.add(fb)
                created_feedbacks += 1

        # 5. Add 4 extra curated records across recent days to enrich database coverage
        extra_entries = [
            (3, 0, "Deep focus coding sprint went remarkably smoothly with clear goals.", "accepted"),
            (2, 1, "Feeling slightly anxious waiting for cross-team QA signoff.", "rejected"),
            (1, 2, "Refreshing outdoor lunch walk restored calm and steady perspective.", "accepted"),
            (1, 3, "Overwhelmed juggling multiple regression threads before release freeze.", "rejected"),
        ]
        extra_vader = analyse_many([e[2] for e in extra_entries])
        extra_emo = clf.classify_many([e[2] for e in extra_entries])
        for e_idx, ((days_ago, slot, text, fb_status), vader, emo_res) in enumerate(
            zip(extra_entries, extra_vader, extra_emo)
        ):
            user_obj = user_objs[slot]
            ts = (now - timedelta(days=days_ago)).replace(hour=17, minute=15 + e_idx * 7, second=0, microsecond=0)
            hist = AnalysisHistory(
                user_id=user_obj.id,
                original_text=text,
                dominant_emotion=emo_res["dominant_emotion"],
                emotion_scores_json=json.dumps(emo_res["emotions"]),
                sentiment_label=vader["sentiment_label"],
                compound_score=vader["compound_score"],
                source_type="text",
                created_at=ts,
            )
            db.add(hist)
            db.flush()
            created_records += 1
            recs = generate_recommendations(emo_res["dominant_emotion"], emotions=emo_res["emotions"], limit=1)
            for rec in recs:
                db.add(
                    RecommendationFeedback(
                        user_id=user_obj.id,
                        analysis_id=hist.id,
                        suggestion_id=rec["suggestion_id"],
                        suggestion_title=rec["title"],
                        suggestion_text=rec["description"],
                        category=rec["category"],
                        emotion_trigger=rec["emotion_trigger"],
                        action_step=rec["action_step"],
                        status=fb_status,
                        created_at=ts + timedelta(minutes=1),
                        updated_at=ts + timedelta(minutes=2),
                    )
                )
                created_feedbacks += 1

        db.commit()
        print(f"Seeded {created_records} multi-day analyses and {created_feedbacks} feedback records across 10 days.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
