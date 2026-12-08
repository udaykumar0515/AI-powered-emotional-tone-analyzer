# MoodMentor – AI-Powered Emotional Tone Analyzer & Wellness Platform

**MoodMentor** is a full-stack, `pip`-installable AI platform for personal and workplace emotional tone reflection, trend analytics, and actionable micro-habit guidance. It combines a rule-based **VADER** polarity baseline with a fine-tuned **DistilBERT** multi-label emotion classifier, responsible-AI uncertainty and safety guardrails, personalized wellness recommendations with feedback persistence, and interactive **CSV / PDF** reporting across full light and dark themes.

Developed for the **Infosys Springboard Virtual Internship 7.0**.

---

## Core Capabilities

- **Dual Sentiment & Deep Emotion Engine:**
  - **VADER Baseline:** Polarity classification (`Positive`, `Negative`, `Neutral`) with compound and component scores.
  - **DistilBERT Emotion Classifier:** Continuous confidence scores $[0.0, 1.0]$ across 6 canonical categories (**Joy, Sadness, Anger, Fear, Surprise, Neutral/Calm**). Subtle/balanced predictions are presented as **Calm** in the UI and exported reports.
- **Responsible AI & Input Guardrails:**
  - **Uncertainty Flagging:** Flags low-confidence (`< 0.45`) or close mixed-tone predictions (`margin < 0.08`) so users treat outputs as statistical self-reflection guides rather than clinical diagnoses.
  - **Crisis Escalation:** Automated keyword screening triggers immediate crisis helpline resources when urgent distress signals appear.
  - **Consent & Input Validation:** Requires explicit processing consent in the UI and cleanly rejects empty, whitespace, digits-only, or symbol-only inputs (`422`).
- **Personalized Wellness Recommendations & Habit Tracking:**
  - Evidence-based micro-actions tailored to primary & secondary detected emotions, deprioritizing previously seen items and filtering out rejected practices.
  - Users can **Accept** (`✓ I'll try this`), **Reject** (`✕ Not for me`), **Swap** (`↻ Try another`), or **Remove** saved habits from their personal toolkit, measured against an **80% relevance target**.
  - **Trend-Linked Insights:** Automatically detects repeated stress/negative emotional patterns across recent reflections and surfaces targeted restorative practices on the Dashboard.
- **Interactive Dashboard, Search, Filters & Reports:**
  - Keyword search, emotion/polarity filtering, compound polarity trend charts, **CSV** and **PDF** report downloads, and fast batched `.txt` / `.csv` corpus analysis (up to 500 entries).
  - Universal light and dark theme across all pages (including auth and profile).
- **Security, User Isolation & Admin Operations:**
  - `bcrypt` password hashing, stateless JWT authentication, strict per-user database isolation, and self-service **Clear All History** and **Delete Account** controls.
  - **Role-Gated Admin Dashboard:** Visible only to administrator accounts (`role="admin"` via `ADMIN_EMAILS` or `ADMIN_SETUP_KEY` registration). Monitors registered/active users, 30-day daily usage, **unsatisfied/rejected recommendations**, user directory, linked audit trails with CSV export, live API latency metrics, and an in-UI throughput benchmark runner (`10`, `100`, `250`, `500` entries).

---

## System Architecture

```
┌──────────────────┐     HTTP / JSON      ┌──────────────────────────────┐
│  Streamlit UI    │ ◄──────────────────► │  FastAPI Backend (:8000)     │
│  & CLI (`moodmentor`)                   │  - Auth & Profile Routes     │
└──────────────────┘                      │  - Sentiment & File Routes   │
                                          │  - History Search & Filters  │
                                          │  - Recommendations & Trends  │
                                          └──────────────┬───────────────┘
                                                         │
          ┌──────────────────────────────────────────────┼──────────────────────────────────────────┐
          ▼                                              ▼                                          ▼
┌──────────────────────┐                      ┌──────────────────────┐                   ┌──────────────────────┐
│ Preprocessing + VADER│                      │ DistilBERT Classifier│                   │ MySQL / SQLite ORM   │
│ (spaCy + NLTK)       │                      │ + Safety & Confidence│                   │ Users, History,      │
└──────────────────────┘                      └──────────────────────┘                   │ RecommendationFeedback│
                                                                                         └──────────────────────┘
```

See [docs/Architecture_and_Data_Contracts.md](docs/Architecture_and_Data_Contracts.md) for detailed module boundaries, JSON data contracts, error responses, and ID linking.

---

## Performance & Model Benchmarks

- **Held-Out Model Evaluation (500-sample test split, seed 42):**
  - **DistilBERT-base-uncased (Deployed):** **70.39% Macro F1**, **72.12% Micro F1**, **59.20% Exact-Match Accuracy** (**82.1% Joy F1**, **75.0% Fear F1**).
  - Details in [docs/Evaluation_and_Model_Report.md](docs/Evaluation_and_Model_Report.md) and [docs/evaluation_results.json](docs/evaluation_results.json).
- **500-Entry Throughput Benchmark (CPU):**
  - **Total Time (500 journal entries):** **6.876 seconds** (`72.72 entries/sec` — target: `< 120s`), generating 1,500 tailored recommendations in **0.002s**.
  - Verified logs in [docs/benchmark_results.json](docs/benchmark_results.json) and [docs/Test_and_Benchmark_Report.md](docs/Test_and_Benchmark_Report.md).

---

## Installation & Quickstart (Fresh Device)

### 1. Install Package & Dependencies
```powershell
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
```
*(If `moodmentor` is not on your shell `PATH`, replace `moodmentor` below with `python -m moodmentor.cli`.)*

### 2. Configure Environment
```powershell
Copy-Item .env.example .env
```
Edit `.env` with your `SECRET_KEY` and database settings. If MySQL is unavailable or `DB_BACKEND=sqlite` is set, MoodMentor automatically falls back to a local SQLite database (`moodmentor.db`).

### 3. Initialize Database & Check Readiness
```powershell
python -m moodmentor.cli init-db
python -m moodmentor.cli info
```

### 4. CLI Usage Examples
Analyze a single reflection or batch `.csv` / `.txt` corpus directly from the terminal:
```powershell
python -m moodmentor.cli analyze --text "I feel worried today about tomorrow's review."
python -m moodmentor.cli analyze --file sample_reviews.csv --column text --output batch_report.csv
python -m moodmentor.cli benchmark --entries 500
```

### 5. Launch Web Application (Backend + Frontend)
Option A (single command):
```powershell
python -m moodmentor.cli serve
```
Option B (two terminals):
```powershell
# Terminal 1 – FastAPI Backend (Docs: http://127.0.0.1:8000/docs)
python -m uvicorn backend.main:app --port 8000

# Terminal 2 – Streamlit UI (App: http://localhost:8501)
python -m streamlit run frontend/app.py --server.port 8501
```

---

## Automated Tests (107 Passing)

Run the full unit, integration, edge-case, admin, and end-to-end test suite:
```powershell
python -m pytest -v
```
All **107 tests** pass (covering auth, admin RBAC & setup key, profile/account deletion, NLP preprocessing, DistilBERT classification, uncertainty & crisis guardrails, history isolation/search/filters, recommendation personalization/retry/habits/trends, rejected-recommendation monitoring, CLI, CSV/PDF exports, API metrics, and full E2E audit trail).

---

## API Endpoints Reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | No | Service, database, and emotion-model readiness |
| `POST` | `/auth/register` | No | Register new user account |
| `POST` | `/auth/register-admin` | Key | Register administrator account with `ADMIN_SETUP_KEY` |
| `POST` | `/auth/login` | No | Authenticate and receive JWT token |
| `GET` | `/auth/me` | Yes | Return authenticated user identity & role |
| `GET` | `/profile/` | Yes | Retrieve profile metadata |
| `PUT` | `/profile/` | Yes | Update name, age, gender, occupation, wellness goal |
| `DELETE` | `/profile/` | Yes | Delete account and cascade all stored data |
| `POST` | `/sentiment/analyze` | Yes | Dual VADER + DistilBERT inference with guardrails & DB save |
| `POST` | `/sentiment/analyze-file` | Yes | Batched `.txt` or `.csv` analysis (up to 500 rows) |
| `GET` | `/history/` | Yes | Search (`q`) & filter (`emotion`, `sentiment`) user history |
| `GET` | `/history/{id}` | Yes | Retrieve single user-owned analysis record |
| `DELETE` | `/history/{id}` | Yes | Delete single user-owned analysis record |
| `DELETE` | `/history/` | Yes | Clear all history and feedback for current user |
| `POST` | `/recommend` | Yes | Generate personalized wellness suggestions |
| `POST` | `/recommendations/{id}/feedback` | Yes | Record `accepted` or `rejected` status |
| `POST` | `/recommendations/{id}/retry` | Yes | Swap suggestion for an unseen alternative |
| `DELETE` | `/recommendations/{id}` | Yes | Remove saved habit / feedback entry |
| `GET` | `/recommendations/habits` | Yes | Retrieve all user-accepted mindful practices |
| `GET` | `/recommendations/analytics` | Yes | Acceptance-rate metrics against `>= 80%` KPI |
| `GET` | `/recommendations/trend-insights` | Yes | Link recent emotional trends to wellness suggestions |
| `GET` | `/admin/overview` | Admin | Platform counts, 30-day trends & emotion insights |
| `GET` | `/admin/rejected-recommendations` | Admin | Unsatisfied/rejected suggestions monitor & breakdown |
| `GET` | `/admin/users` | Admin | Registered user directory & engagement metrics |
| `GET` | `/admin/audit-trail` | Admin | Linked analysis-to-recommendation audit trail |
| `GET` | `/admin/api-metrics` | Admin | Live API request counts, error rate & latency |
| `POST` | `/admin/benchmark` | Admin | Run 10–500 entry throughput benchmark from UI |

---

## Project Structure

```
infosys_springboard_emotional_tone_analyzer/
├── moodmentor/
│   ├── __init__.py              # Package version metadata
│   └── cli.py                   # CLI entry point (analyze, init-db, info, serve, benchmark)
├── backend/
│   ├── main.py                  # FastAPI app entry point & lifespan DB init
│   ├── database.py              # MySQL engine with automatic SQLite fallback
│   ├── models/
│   │   ├── db_models.py         # ORM models (User, AnalysisHistory, RecommendationFeedback)
│   │   └── schemas.py           # Pydantic v2 request/response data contracts
│   ├── routes/
│   │   ├── auth.py              # Registration & JWT authentication
│   │   ├── profile.py           # Profile read/update & account deletion
│   │   ├── sentiment.py         # Single & batched dual inference endpoints
│   │   ├── history.py           # Searchable/filterable history & bulk clear
│   │   ├── recommendation.py    # Personalized recommendations, retry, habits & trends
│   │   └── admin.py             # Role-gated admin analytics, audit & benchmark routes
│   └── services/
│       ├── auth.py              # bcrypt hashing & JWT token utilities
│       ├── nlp.py               # Batched spaCy preprocessor & VADER baseline
│       ├── emotion.py           # Batched DistilBERT classifier, uncertainty & crisis checks
│       ├── emotion_constants.py # Canonical 6-class taxonomy & crisis lexicon
│       └── recommendation.py    # Curated catalog & personalization ranking
├── frontend/
│   ├── app.py                   # Streamlit router & dynamic light/dark CSS theme
│   ├── theme.py                 # Centralized palette dictionary
│   ├── api_client.py            # Resilient FastAPI HTTP wrapper
│   ├── export_utils.py          # CSV & PDF report generators
│   ├── page_home.py             # Landing page
│   ├── page_login.py            # Sign-in page
│   ├── page_register.py         # User & admin-key registration page
│   ├── page_dashboard.py        # Metrics, polarity trend, trend insights & habits
│   ├── page_analysis.py         # Text/file analysis, presets, consent & recommendations
│   ├── page_history.py          # Search, filters, CSV/PDF export & deletion
│   ├── page_admin.py            # Admin operations, rejected recs, audit & benchmark UI
│   └── page_profile.py          # Settings, demographics, data clear & account deletion
├── scripts/
│   ├── prepare_datasets.py      # Dataset cleaning & mapping
│   ├── train_emotion_model.py   # Transformer fine-tuning script
│   ├── evaluate_models.py       # Classification metrics & comparison
│   └── benchmark_throughput.py  # 500-entry throughput verification
├── tests/                       # 107 automated pytest unit, integration, admin & E2E tests
├── docs/                        # Architecture, data contracts, model & benchmark reports
├── pyproject.toml               # PEP 621 package & CLI entry point configuration
├── requirements.txt             # Pinned project dependencies
└── init_db.py                   # Standalone database initialization script
```

---

## Known Limitations & Non-Clinical Notice

- **Statistical Self-Reflection Only:** MoodMentor does not provide psychiatric diagnoses, therapy, or medical advice.
- **English Text Scope:** Preprocessing and fine-tuned weights are calibrated for English text; digits-only and symbol-only inputs are rejected (`422`).
- **Curated Suggestion Catalog:** Recommendations come from an evidence-based curated library (ranked dynamically per user) rather than open-ended LLM text generation to guarantee safe, deterministic wellness advice.
- **CPU Latency on Very Large Files:** CSV uploads are capped at `500` rows / `2 MB` per request to maintain predictable response times on CPU deployments.
