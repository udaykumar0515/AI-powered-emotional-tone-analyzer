# MoodMentor – AI-Powered Emotional Tone Analyzer

**MoodMentor** is a full-stack AI web application for employee emotional tone reflection and workplace wellness management. Extending from baseline VADER polarity analysis (Milestone 1), Milestone 2 integrates deep **multi-label emotion classification** using transformer architectures (**DistilBERT** alongside **BERT**) evaluated on GoEmotions, SemEval-2018 Task 1, and held-out ISEAR benchmarks, complete with persistent user-isolated reflection history and a polished, calming light-mode design system.

Developed as part of the **Infosys Springboard Virtual Internship 7.0**.

---

## 🌿 Core Features (Milestone 1 & 2)

- **Authentication & Security:** User registration & login with **bcrypt** password hashing and **JWT** session tokens.
- **NLP Preprocessing:** Text cleaning with **spaCy** & **NLTK** (tokenisation, lemmatisation, stop-word filtering with negation preservation).
- **Dual Sentiment & Emotion Engine:**
  - **Baseline:** VADER rule-based polarity classification (**Positive**, **Negative**, **Neutral**) with compound and component scores.
  - **Deep Emotion Classification (Milestone 2):** Fine-grained multi-label emotion prediction (**Joy**, **Sadness**, **Anger**, **Fear**, **Love**, **Surprise**, **Neutral**) with individual continuous confidence scores $[0.0, 1.0]$.
- **Responsible AI Guardrails:** Automated crisis and acute emotional distress keyword detection triggering immediate support resources and non-clinical self-reflection notices.
- **Persistent Analysis History & Data Isolation:** Automatic persistence of every analysis to MySQL / SQLite, strictly scoped to the authenticated user ID with complete user isolation and self-service record deletion.
- **Calming Workplace Wellness UI:** Modern, accessible, warm light palette (warm ivory `#faf8f5`, soft lilac `#f6f3f9`, deep plum `#4a2545`, dusty rose `#c06c84`, and charcoal slate `#2b2d42`) with post-login section navigation (Dashboard, Analysis, History, Profile).
- **Bulk File Upload Support:** Process plain text (`.txt`) and tabular (`.csv`) datasets in batch.

---

## 🛠️ Tech Stack

- **Frontend:** Streamlit 1.41.1 (Custom Light Theme & Generative Cards)
- **Backend API:** FastAPI 0.115.6, Uvicorn 0.32.1
- **Database & ORM:** MySQL, SQLite fallback, SQLAlchemy 2.0.36, PyMySQL
- **NLP & Transformers:** spaCy (`en_core_web_sm`), NLTK 3.9.1, VADER (`vaderSentiment`), DistilBERT / BERT
- **Security:** Passlib (bcrypt), python-jose (JWT)
- **Testing:** Pytest (44 automated unit & regression tests)

---

## 📊 Milestone 2 Model Comparison & Benchmarks

| Model | Architecture | Parameters | Avg Inference Latency | Emotion Categories | GoEmotions Test Macro F1 | GoEmotions Test Micro F1 |
|---|---|---|---|---|---|---|
| **VADER Baseline** | Lexicon / Rule-based | 0 M | ~5 ms | 3 (Polarity) | N/A (Polarity only) | 71.4% (Polarity) |
| **BERT-base-uncased (Benchmark)** | Transformer (12-layer) | 110 M | ~180 ms (CPU) / ~35 ms (GPU) | 7 (Multi-Label) | ~52.1% | ~58.4% |
| **DistilBERT-base-uncased (Selected & Deployed)** | Distilled Transformer (6-layer) | 66 M | ~55 ms (CPU) / ~14 ms (GPU) | 7 (Multi-Label) | **54.13%** | **61.02%** |

*Checkpoint artifacts saved in `backend/models/trained_emotion_model/`. Complete evaluation metrics and per-class reports are available in `docs/evaluation_results.json` and `docs/Milestone_2_Report.md`.*

---

## 🚀 Quickstart

### 1. Configure Environment
Create `.env` from template:
```powershell
Copy-Item .env.example .env
```
Fill in your local MySQL credentials and JWT secret in `.env`.

### 2. Initialize Database
```powershell
python init_db.py
```

### 3. Run Automated Tests (44 Tests)
```powershell
python -m pytest tests/test_nlp.py tests/test_dataset_prep.py tests/test_emotion_service.py tests/test_history.py -v
```

### 4. Prepare Datasets & Run Benchmarks (Milestone 2)
```powershell
python scripts/prepare_datasets.py
python scripts/evaluate_models.py
```

### 5. Start Backend API
```powershell
python -m uvicorn backend.main:app --port 8000
```
*API Docs: http://127.0.0.1:8000/docs*

### 6. Start Frontend UI
In a second terminal:
```powershell
python -m streamlit run frontend/app.py --server.port 8501
```
*Web App: http://localhost:8501*

---

## 🔌 API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | No | Service health check |
| `POST` | `/auth/register` | No | Register new user account |
| `POST` | `/auth/login` | No | Authenticate & receive JWT token |
| `GET` | `/auth/me` | Yes | Get authenticated user identity |
| `GET` | `/profile/` | Yes | View user profile & metadata |
| `PUT` | `/profile/` | Yes | Update user display name |
| `POST` | `/sentiment/analyze` | Yes | Dual inference (VADER + DistilBERT) with auto-persistence |
| `POST` | `/sentiment/analyze-file` | Yes | Bulk analyze `.txt` or `.csv` files |
| `GET` | `/history/` | Yes | Paginated list of user's saved analysis history |
| `GET` | `/history/{id}` | Yes | Detailed single analysis record (strictly user-scoped) |
| `DELETE` | `/history/{id}` | Yes | Delete specific analysis record belonging to the user |

---

## 📂 Project Structure

```
infosys_springboard_emotional_tone_analyzer/
├── backend/
│   ├── main.py              # FastAPI application entry point
│   ├── database.py          # SQLAlchemy engine & session factory
│   ├── models/
│   │   ├── db_models.py     # SQLAlchemy ORM models (User, AnalysisHistory)
│   │   └── schemas.py       # Pydantic v2 validation schemas
│   ├── routes/
│   │   ├── auth.py          # User registration & JWT authentication
│   │   ├── profile.py       # User profile read & update
│   │   ├── sentiment.py     # Dual VADER + DistilBERT inference routes
│   │   └── history.py       # User-isolated analysis history routes
│   └── services/
│       ├── auth.py          # Passlib password hashing & JWT generation
│       ├── nlp.py           # VADER sentiment analysis & spaCy preprocessor
│       ├── emotion.py       # DistilBERT multi-label classifier & crisis detector
│       └── emotion_constants.py # Canonical taxonomy, label maps & crisis lexicon
├── frontend/
│   ├── app.py               # Streamlit entry point & calming design system
│   ├── api_client.py        # Centralized HTTP client communicating with backend
│   ├── page_home.py         # Calming landing page with platform capabilities
│   ├── page_login.py        # User login form with instant redirection
│   ├── page_register.py     # Account registration form with client validation
│   ├── page_dashboard.py    # Authenticated post-login dashboard with stats & recent reflections
│   ├── page_analysis.py     # Interactive dual-model text & batch file analysis
│   ├── page_history.py      # Dedicated analysis history list with deletion controls
│   └── page_profile.py      # Account settings, lifetime stats, & data privacy notice
├── scripts/
│   ├── prepare_datasets.py  # GoEmotions, SemEval, ISEAR data preparation
│   ├── train_emotion.py     # Reproducible transformer fine-tuning pipeline
│   └── evaluate_models.py   # Metric calculation and benchmark evaluation
├── tests/
│   ├── test_nlp.py          # VADER and spaCy preprocessor test suite
│   ├── test_dataset_prep.py # Dataset preparation, mapping, and split tests
│   ├── test_emotion_service.py # Emotion classifier, schemas, and guardrails tests
│   └── test_history.py      # Database models, pagination, user isolation tests
├── docs/
│   ├── evaluation_results.json # Benchmark metrics and per-class reports
│   └── Milestone_2_Report.md   # Comprehensive Milestone 2 completion report
├── init_db.py               # Database initialization script
├── requirements.txt         # Project dependencies
└── README.md                # Project overview and setup guide
```
