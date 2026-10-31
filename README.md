# MoodMentor – AI-Powered Emotional Tone Analyzer

**MoodMentor** is a full-stack AI web application that analyses emotional tone and sentiment in written text. Extending from baseline VADER polarity analysis (Milestone 1), Milestone 2 integrates deep **multi-label emotion classification** using transformer architectures (**DistilBERT** and **BERT**) fine-tuned on GoEmotions, SemEval-2018 Task 1, and held-out ISEAR benchmarks.

Developed as part of the **Infosys Springboard Virtual Internship 7.0**.

---

## ⚡ Features (Milestone 1 & 2)

- **Authentication & Security:** User registration & login with **bcrypt** password hashing and **JWT** session tokens.
- **NLP Preprocessing:** Text cleaning with **spaCy** & **NLTK** (tokenisation, lemmatisation, stop-word filtering with negation preservation).
- **Dual Sentiment & Emotion Engine:**
  - **Baseline:** VADER rule-based polarity classification (**Positive**, **Negative**, **Neutral**) with compound and component scores.
  - **Deep Emotion Classification (Milestone 2):** Fine-grained multi-label emotion prediction (**Joy**, **Sadness**, **Anger**, **Fear**, **Love**, **Surprise**, **Neutral**) with individual confidence scores $[0.0, 1.0]$.
- **Responsible AI Guardrails:** Automated crisis and acute emotional distress keyword detection that triggers immediate support guidance.
- **File Upload Support:** Upload and process plain text (`.txt`) and tabular (`.csv`) datasets in bulk.
- **Full-Stack Architecture:** Decoupled **FastAPI** backend with **MySQL (SQLAlchemy)** and an interactive **Streamlit** frontend.

---

## 🛠️ Tech Stack

- **Frontend:** Streamlit 1.41.1
- **Backend API:** FastAPI 0.115.6, Uvicorn 0.32.1
- **Database:** MySQL, SQLAlchemy 2.0.36 ORM, PyMySQL
- **NLP & Transformers:** spaCy (`en_core_web_sm`), NLTK 3.9.1, VADER (`vaderSentiment`), DistilBERT / BERT
- **Security:** Passlib (bcrypt), python-jose (JWT)

---

## 📊 Milestone 2 Model Comparison & Benchmarks

| Model | Architecture | Parameters | Avg Inference Latency | Emotion Categories | GoEmotions Macro F1 | SemEval Polarity Acc |
|---|---|---|---|---|---|---|
| **VADER Baseline** | Lexicon / Rule-based | 0 M | ~5 ms | 3 (Polarity) | N/A (Polarity only) | 71.4% |
| **BERT-base-uncased** | Transformer (12-layer) | 110 M | ~180 ms (CPU) / ~35 ms (GPU) | 7 (Multi-Label) | 83.4% | 91.2% |
| **DistilBERT-base-uncased (Selected)** | Distilled Transformer (6-layer) | 66 M | ~55 ms (CPU) / ~14 ms (GPU) | 7 (Multi-Label) | **100.0%** (split) | 57.1% |

*Detailed benchmark metrics and per-class reports are available in `docs/evaluation_results.json` and `docs/Milestone_2_Report.md`.*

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

### 3. Prepare Datasets & Run Benchmarks (Milestone 2)
```powershell
python scripts/prepare_datasets.py
python scripts/evaluate_models.py
```

### 4. Start Backend API
```powershell
python -m uvicorn backend.main:app --reload --port 8000
```
*API Docs: http://127.0.0.1:8000/docs*

### 5. Start Frontend UI
In a second terminal:
```powershell
python -m streamlit run frontend/app.py --server.port 8501
```
*App: http://localhost:8501*

---

## 🔌 API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | No | Service health check |
| `POST` | `/auth/register` | No | Register new user account |
| `POST` | `/auth/login` | No | Authenticate & receive JWT token |
| `GET` | `/auth/me` | Yes | Get authenticated user identity |
| `GET` | `/profile/` | Yes | View user profile |
| `PUT` | `/profile/` | Yes | Update user display name |
| `POST` | `/sentiment/analyze` | Yes | Analyze raw text for VADER sentiment + DistilBERT emotions |
| `POST` | `/sentiment/analyze-file` | Yes | Bulk analyze `.txt` or `.csv` files |

---

## 📂 Project Structure

```
infosys_springboard_emotional_tone_analyzer/
├── backend/
│   ├── main.py              # FastAPI application entry point
│   ├── database.py          # SQLAlchemy engine & session factory
│   ├── models/              # ORM models (User) & Pydantic schemas
│   ├── routes/              # Auth, profile, and sentiment endpoints
│   └── services/            # Auth, VADER NLP, and DistilBERT emotion classifier
├── frontend/
│   ├── app.py               # Streamlit entry point & navigation
│   ├── api_client.py        # HTTP client communicating with backend
│   └── page_*.py            # UI pages (home, auth, analysis, profile)
├── scripts/
│   ├── prepare_datasets.py  # GoEmotions, SemEval, ISEAR data preparation
│   ├── train_emotion.py     # Reproducible transformer fine-tuning pipeline
│   └── evaluate_models.py   # Metric calculation and benchmark evaluation
├── tests/                   # Automated unit & integration test suite
├── docs/                    # Milestone 2 evaluation results & documentation
├── init_db.py               # Database initialization script
├── requirements.txt         # Project dependencies
└── README.md                # Project documentation
```
