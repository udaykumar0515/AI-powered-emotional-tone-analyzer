# MoodMentor – Architecture, Data Contracts & Deployment Guide

## 1. End-to-End Pipeline & ID Linking

Every reflection processed by MoodMentor follows a deterministic pipeline linked by stable database identifiers:

1. **User (`users.id`)** authenticates via `POST /auth/login` and receives a signed JWT (`sub = email`).
2. **Input Ingestion (`POST /sentiment/analyze` or `POST /sentiment/analyze-file`)** validates non-empty linguistic text (`[A-Za-z]` required) and runs:
   - `backend.services.nlp`: Unicode normalization, spaCy lemmatization, negation-preserving stop-word filtering, and VADER polarity scoring.
   - `backend.services.emotion`: Fine-tuned DistilBERT 6-class inference (`joy`, `sadness`, `anger`, `fear`, `surprise`, `neutral`) plus crisis-keyword escalation and low-confidence uncertainty checks.
3. **Persistence (`analysis_history.id`)** stores each result scoped strictly to `user_id`.
4. **Recommendations (`recommendation_feedback.id`)** link `user_id` and `analysis_id`, tracking status (`pending` -> `accepted` | `rejected`) and user retries.
5. **Reporting & Trends** aggregate `analysis_history` and `recommendation_feedback` into Dashboard KPIs, Trend Insights, and downloadable CSV / PDF reports.

---

## 2. Service Data Contracts

### A. Text Analysis (`POST /sentiment/analyze`)
**Request JSON:**
```json
{
  "text": "I feel worried today about tomorrow's interview."
}
```
**Success Response (`200 OK`):**
```json
{
  "results": [
    {
      "original_text": "I feel worried today about tomorrow's interview.",
      "processed_text": "feel worried today tomorrow interview",
      "sentiment_label": "Negative",
      "compound_score": -0.296,
      "positive_score": 0.0,
      "negative_score": 0.268,
      "neutral_score": 0.732,
      "emotions": {
        "joy": 0.0412,
        "sadness": 0.2145,
        "anger": 0.0681,
        "fear": 0.7842,
        "surprise": 0.0914,
        "neutral": 0.0531
      },
      "dominant_emotion": "fear",
      "crisis_flag": false,
      "top_confidence": 0.7842,
      "uncertainty_flag": false,
      "confidence_note": "",
      "saved_history_id": 101
    }
  ],
  "summary": { "Positive": 0, "Negative": 1, "Neutral": 0 }
}
```
**Error Contract (`422 Unprocessable Entity`):** Returned for empty, whitespace-only, or digits/symbols-only input:
```json
{
  "detail": "Please enter meaningful written text with words (numbers or symbols alone cannot be analyzed)."
}
```

### B. Wellness Recommendations (`POST /recommend`)
**Request JSON:**
```json
{
  "analysis_id": 101,
  "limit": 3
}
```
**Success Response (`200 OK`):**
```json
{
  "dominant_emotion": "fear",
  "analysis_id": 101,
  "recommendations": [
    {
      "id": 12,
      "suggestion_id": "fear_sensory_grounding",
      "title": "5-4-3-2-1 Sensory Grounding",
      "category": "Mindfulness",
      "emotion_trigger": "fear",
      "description": "Anxiety pulls attention into speculative future catastrophes...",
      "action_step": "Identify 5 things you can see, 4 you can touch...",
      "status": "pending",
      "created_at": "2026-12-01T10:15:00Z"
    }
  ]
}
```
**Error Contract (`404 Not Found`):** Returned when `analysis_id` does not exist or belongs to another user.

### C. Feedback, Retry & Habits
- `POST /recommendations/{id}/feedback`: Request `{"status": "accepted" | "rejected"}` -> returns `{id, suggestion_id, status, updated_at}`; invalid values return `422`.
- `POST /recommendations/{id}/retry`: Replaces a suggestion with an unseen alternative for the same emotion trigger and resets status to `"pending"`.
- `DELETE /recommendations/{id}`: Deletes a saved habit owned by the authenticated user.
- `GET /recommendations/analytics`: Returns `acceptance_rate`, `target_threshold` (`80.0`), `target_met`, and per-emotion counts.

### D. Privacy & Data Deletion Contracts
- `DELETE /history/{id}`: Deletes one analysis owned by the caller (`404` for cross-user IDs).
- `DELETE /history/`: Clears all `AnalysisHistory` and `RecommendationFeedback` rows for the caller.
- `DELETE /profile/`: Permanently deletes the caller's `User` account and cascades all linked records.

### E. Administrator Monitoring Contracts (`role == "admin"`)
- `POST /auth/register-admin`: Requires `name`, `email`, `password`, and server `ADMIN_SETUP_KEY`; returns `403` on invalid key.
- `GET /admin/overview`: Returns registered/active users, total analyses, 30-day daily usage trends, emotion/polarity distributions, and crisis/low-confidence counts (`403` for non-admin users).
- `GET /admin/rejected-recommendations`: Returns most-rejected suggestions, rejection rate by emotion trigger, and detailed rejected feedback log.
- `GET /admin/users` & `GET /admin/audit-trail`: Returns user engagement directory and linked `user_id` → `analysis_id` → `recommendation_feedback` records.
- `GET /admin/api-metrics` & `POST /admin/benchmark`: Returns live endpoint latency/error metrics and executes `10`–`500` entry throughput benchmarks.

---

## 3. Low-Complexity Deployment Guide

MoodMentor can be deployed cleanly on a single VM, laptop, or container host with zero external broker dependencies:

### Local / Single-Host Run (Zero MySQL Required)
1. Install package and dependencies:
   ```powershell
   python -m pip install -r requirements.txt
   python -m pip install --no-deps -e .
   ```
2. Copy `.env.example` to `.env`, set a strong `SECRET_KEY`, and set `DB_BACKEND=sqlite` (or leave MySQL stopped to trigger automatic SQLite fallback to `moodmentor.db`).
3. Launch both services together:
   ```powershell
   python -m moodmentor.cli serve --host 0.0.0.0 --api-port 8000 --ui-port 8501
   ```
4. Verify API readiness at `GET http://localhost:8000/health` (`database_connected: true`, `model_ready: true`) and open `http://localhost:8501`.

### Production Environment Notes
- Set `DATABASE_URL=mysql+pymysql://user:pass@host:3306/moodmentor?charset=utf8mb4` for managed MySQL.
- Set `BACKEND_URL` in `.env` if hosting FastAPI and Streamlit on separate origins, and add the Streamlit origin to `CORSMiddleware` in `backend/main.py`.
- Minimum recommended resources: **2 vCPU, 2 GB RAM** (CPU inference for DistilBERT uses ~500 MB RAM).

---

## 4. Known Limitations Register

| Area | Limitation | Mitigation / Planned Improvement |
|---|---|---|
| Language Scope | Fine-tuned DistilBERT & VADER target English prose | Numeric/symbol-only inputs rejected gracefully with `422` |
| Batch Cap | CSV uploads capped at 500 rows / 2 MB per request | CLI `moodmentor analyze --file` handles offline batch runs |
| Inference Hardware | CPU execution in standard deployments | Batched tokenization (`batch_size=32`) processes 500 entries in `6.88s` |
| Clinical Scope | Statistical classification is not a diagnostic tool | Explicit consent gate, uncertainty banners, and crisis helpline card |
