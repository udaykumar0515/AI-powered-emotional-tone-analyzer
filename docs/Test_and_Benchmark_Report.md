# MoodMentor – Automated Test & Benchmark Report

**Execution Date:** 2026-12-02  
**Environment:** Python 3.14.5 on Windows 11 (`cpu`), SQLite in-memory test DB  

---

## 1. Automated Test Suite Summary

Command executed:
```powershell
python -m pytest -v
```

| Test Module | Coverage Scope | Status |
|---|---|---|
| `tests/test_auth.py` | Registration, login, JWT validation, password exclusion, cross-user isolation | Passed |
| `tests/test_profile.py` | Profile fetch, display name & demographic/wellness updates (`age`, `gender`, `occupation`, `wellness_goal`), blank-name `422` | Passed |
| `tests/test_nlp.py` | Preprocessing, lemmatization, negation preservation, VADER polarity, batched `analyse_many` | Passed |
| `tests/test_dataset_prep.py` | Canonical 6-class taxonomy, GoEmotions/SemEval/ISEAR label maps, crisis lexicon | Passed |
| `tests/test_emotion_service.py` | DistilBERT inference, score bounds, crisis detection, dual pipeline serialization | Passed |
| `tests/test_history.py` | Persistence, pagination, user isolation, deletion, legacy record compatibility | Passed |
| `tests/test_sentiment_api.py` | Single & `.txt`/`.csv` upload routes, missing column / unsupported file errors | Passed |
| `tests/test_recommendation.py` | Personalization catalog, secondary emotion blending, feedback, analytics KPI, habits | Passed |
| `tests/test_e2e.py` | Full audit trail (auth -> analyze -> recommend -> retry -> feedback -> habits -> trends -> search/filters -> export -> clear/delete), digits/symbols-only `422` edge cases, uncertainty guardrail, CLI | Passed |
| `tests/test_admin.py` | Admin RBAC (`403` for standard users), `ADMIN_SETUP_KEY` & `ADMIN_EMAILS`, platform overview, rejected-recommendations monitor, user directory, audit trail, API metrics & benchmark endpoint | Passed |

**Total Automated Tests Passed:** **107 / 107** (`0` failed, `0` skipped, exit code `0`).

---

## 2. End-to-End Audit Trail Verification (`tests/test_e2e.py`)

Verified a complete single-user trace from input to recommendations and privacy deletion:
1. Registered & authenticated user -> received JWT bearer token.
2. Verified `GET /health` reported `status="ok"`, active DB backend, and `model_ready=True`.
3. Submitted stress & joy entries via `POST /sentiment/analyze` -> received `saved_history_id`, 6 emotion probabilities, `top_confidence`, `uncertainty_flag`, and VADER scores.
4. Requested `POST /recommend` linked by `analysis_id` -> verified 3 persisted `RecommendationFeedback` records.
5. Exercised `POST /recommendations/{id}/retry` -> confirmed replacement with an unseen `suggestion_id`.
6. Submitted 4 `accepted` and 1 `rejected` feedback decisions -> verified `GET /recommendations/analytics` computed `80.0%` acceptance rate and `target_met=True` against `target_threshold=80.0`.
7. Listed `GET /recommendations/habits` (4 items) and removed 1 via `DELETE /recommendations/{id}` (3 remaining).
8. Queried `GET /recommendations/trend-insights` -> confirmed repeated stress pattern detection with tailored suggestions.
9. Tested `GET /history/?q=deadline` and `GET /history/?sentiment=Positive` search/filter accuracy.
10. Tested `DELETE /history/` bulk clear and `DELETE /profile/` account cascade deletion (`GET /auth/me` returned `401`).
11. Verified negative edge cases: `"12345"`, `"9876543210"`, `"??? !!! ---"`, blank text, and numeric-only CSVs all returned HTTP `422`.

---

## 3. 500-Entry Throughput Benchmark (`docs/benchmark_results.json`)

Command executed:
```powershell
python scripts/benchmark_throughput.py
```

| Stage / Metric | Measured Result | Target |
|---|---|---|
| **Corpus Size** | `500` journal entries | `500` entries |
| **Transformer Batch Size** | `32` (CPU) | — |
| **Model Load Time (one-time)** | `4.963 s` | — |
| **NLP Preprocessing + VADER (`spaCy pipe`)** | `0.805 s` | — |
| **DistilBERT Batched Inference** | `6.069 s` | — |
| **Recommendation Generation (1,500 items)** | `0.002 s` | — |
| **Total End-to-End Processing Time** | **`6.876 s`** | **`< 120.0 s`** |
| **Throughput** | **`72.72 entries/sec`** | — |
| **Target Met** | **`true`** | **`true`** |
