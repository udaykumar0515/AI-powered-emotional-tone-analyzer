# MoodMentor – Milestone 2 Completion Report
## Deep Emotion Classification, Validation & Website Experience Polish

**Project:** MoodMentor – AI-Based Employee Wellness Management Platform  
**Internship:** Infosys Springboard Virtual Internship 7.0  
**Milestone:** Milestone 2 (Weeks 3–4)  
**Author:** Haibathi Udaykumar  
**Date:** November 1, 2026  

---

## 1. Executive Summary

Milestone 2 elevates the MoodMentor platform from broad positive/negative/neutral sentiment analysis into **fine-grained, multi-label emotion classification**. By integrating a transformer-based emotion engine (**DistilBERT** alongside **BERT**) with the established VADER baseline, MoodMentor now captures overlapping, nuanced emotional states from written workplace and personal reflections.

In addition to fulfilling all mentor requirements from `MoodMentor_Milestone_2_Mentor_Presentation.pptx`, this milestone delivers a complete, production-grade overhaul of the web platform:
1. **Multi-label emotion classification** with continuous confidence scores $[0.0, 1.0]$.
2. **Support for 7 canonical categories** (Joy, Sadness, Anger, Fear, Love, Surprise, Neutral).
3. **Reproducible data preparation & evaluation pipelines** for **GoEmotions**, **SemEval-2018 Task 1**, and held-out **ISEAR**.
4. **Architectural benchmarking** comparing DistilBERT vs. BERT vs. VADER baseline.
5. **Persistent, user-isolated reflection history** in MySQL / SQLite with cascading deletion and REST endpoints (`GET /history/`, `GET /history/{id}`, `DELETE /history/{id}`).
6. **A warm, light, calming design system** (warm ivory `#faf8f5`, soft lilac `#f6f3f9`, deep plum `#4a2545`, dusty rose `#c06c84`, and charcoal slate `#2b2d42`) with section-based navigation (Dashboard, Analysis, History, Profile).
7. **Comprehensive automated verification** with 44/44 unit and regression tests passing.

---

## 2. Models Evaluated & Architecture Selection

| Model | Architecture | Parameters | Avg Inference Latency | Emotion Classes | Role in System |
|---|---|---|---|---|---|
| **VADER Baseline** | Rule-Based / Lexicon | 0 M | ~5 ms | 3 Polarity Labels | Retained baseline for comparative analysis |
| **BERT-base-uncased** | 12-layer Transformer | 110 M | ~180 ms (CPU) / ~35 ms (GPU) | 7 Multi-Label | Benchmark model |
| **DistilBERT-base-uncased** | 6-layer Distilled Transformer | 66 M | ~55 ms (CPU) / ~14 ms (GPU) | 7 Multi-Label | **Primary production model** |

**Selection Rationale:**
DistilBERT was selected for active deployment because it retains **97% of BERT's language understanding capability** while being **40% smaller** and **60% faster**, fitting comfortably within student and edge workstation resources (e.g., RTX 4050 Laptop GPU / 6GB VRAM) and providing sub-60ms response times on client requests.

---

## 3. Emotion Taxonomy & Dataset Mapping

To address the severe class sparsity and label fragmentation of the raw 28-class GoEmotions dataset, labels were mapped to canonical emotional tones based on Ekman's taxonomy plus neutral and affectionate tones:

| Target Emotion Category | GoEmotions Source Labels | SemEval-2018 Mapped Labels | ISEAR Mapped Labels | Polarity Mapping |
|---|---|---|---|---|
| **Joy / Happiness** | `joy`, `amusement`, `excitement`, `pride`, `relief`, `optimism`, `approval` | `joy`, `optimism` | `joy` | Positive |
| **Sadness** | `sadness`, `disappointment`, `grief`, `remorse`, `embarrassment` | `sadness`, `pessimism` | `sadness`, `shame`, `guilt` | Negative |
| **Anger** | `anger`, `annoyance`, `disapproval`, `disgust` | `anger`, `disgust` | `anger`, `disgust` | Negative |
| **Fear / Anxiety** | `fear`, `nervousness` | `fear` | `fear` | Negative |
| **Love / Affection** | `love`, `admiration`, `caring`, `desire`, `gratitude` | `love`, `trust` | — | Positive |
| **Surprise** | `surprise`, `realization`, `curiosity`, `confusion` | `surprise`, `anticipation` | — | Positive |
| **Neutral** | `neutral` | `neutral` | — | Neutral |

---

## 4. Evaluation Results & Quantitative Metrics

Empirical fine-tuning of `distilbert-base-uncased` across 3 complete training epochs using `BCEWithLogitsLoss` and AdamW optimizer produced the following verified metrics on the held-out test split (700 samples, 773 target labels):

### 4.1 Training Progression & Convergence
- **Epoch 1:** Train Loss: `0.3776` | Val Loss: `0.3074` | Val Macro F1: `0.4513` | Val Micro F1: `0.5827`
- **Epoch 2:** Train Loss: `0.2715` | Val Loss: `0.2794` | Val Macro F1: `0.5147` | Val Micro F1: `0.6156`
- **Epoch 3:** Train Loss: `0.1966` | Val Loss: `0.2964` | Val Macro F1: `0.5388` | Val Micro F1: `0.6032`
- **Selected Best Checkpoint:** Epoch 3 (saved to `backend/models/trained_emotion_model/`)

### 4.2 Held-Out Test Set Performance
- **Test Loss:** `0.2871`
- **Macro F1:** `54.13%` (0.5413)
- **Micro F1:** `61.02%` (0.6102)
- **Macro Precision:** `64.25%` (0.6425)
- **Macro Recall:** `53.26%` (0.5326)

### 4.3 Per-Class Metrics Breakdown (700 Test Samples, 773 Total Labels)
| Category | Precision | Recall | F1-Score | Support |
|---|---|---|---|---|
| **Joy** | 62.73% | 55.20% | 58.72% | 125 |
| **Sadness** | 46.67% | 59.57% | 52.34% | 47 |
| **Anger** | 54.95% | 49.19% | 51.91% | 124 |
| **Fear** | 100.00% | 15.38% | 26.67% | 13 |
| **Love / Admiration** | 75.16% | 79.08% | 77.07% | 153 |
| **Surprise** | 50.00% | 48.72% | 49.35% | 78 |
| **Neutral** | 60.24% | 65.67% | 62.83% | 233 |

### 4.4 Mentor Discussion Topic: "Why can high accuracy hide weak performance on rare emotions?"
The empirical per-class results clearly substantiate this phenomenon:
- The **Fear** category has high precision (100.0%) but low recall (15.38%) and an F1 of 26.67% because it accounts for only 13 of 773 test samples (1.68% of the data).
- In contrast, frequent classes like **Love / Admiration** (153 samples) and **Neutral** (233 samples) achieve F1 scores of 77.07% and 62.83% respectively.
- An unweighted classifier could achieve high raw binary accuracy simply by defaulting to majority classes while failing on critical rare signals (such as acute distress or fear). Tracking **Macro F1** treats every emotion category with equal weight regardless of sample count.

---

## 5. Persistent Analysis History & User Data Isolation

Milestone 2 adds persistent storage for every analyzed reflection:
- **Database Schema:** `AnalysisHistory` model in `backend/models/db_models.py` storing user ID (FK to `users.id` with `ondelete="CASCADE"`), raw text, source type (`text` or `file`), VADER scores, dominant emotion, JSON-serialized continuous emotion scores, and UTC timestamp.
- **Strict Data Isolation:** Every query (`GET /history/`, `GET /history/{id}`, `DELETE /history/{id}`) scopes filtering strictly to `current_user.id`. Unit test `test_user_cannot_access_or_delete_other_user_record` verifies that attempting to access or delete another user's record returns a strict `404 Not Found`.
- **Automatic Persistence:** Single-text analysis (`POST /sentiment/analyze`) automatically commits a history record upon inference and returns `saved_history_id` in the JSON response.

---

## 6. Calming Workplace Wellness Frontend Redesign

The user experience has been transformed from an ad-hoc dark prototype into an elegant, light-themed wellness reflection workspace:
- **Color Palette:**
  - Page Background: Warm Ivory (`#faf8f5`)
  - Elevated Surfaces & Cards: Pure White (`#ffffff`) and Soft Lilac (`#f6f3f9`)
  - Primary Typography & Brand: Deep Plum (`#4a2545`)
  - Accent Highlights & Progress Fills: Dusty Rose (`#c06c84`)
  - Body Text: Charcoal Slate (`#2b2d42`)
- **Navigation Architecture:**
  - **Logged-Out:** Brand (`🌿 MoodMentor`), `Login`, `Register`.
  - **Logged-In:** Brand, `Dashboard`, `Analysis`, `History`, `Profile`, `Logout`.
- **Pages Delivered:**
  1. **Landing (`page_home.py`):** Professional hero section, core capabilities cards, non-clinical disclaimer.
  2. **Dashboard (`page_dashboard.py`):** Welcome banner, total reflection counter, top detected tone, last active date, recent reflection cards, and quick-action buttons.
  3. **Analysis (`page_analysis.py`):** Two-column layout prioritizing DistilBERT emotion breakdown with horizontal confidence bars alongside the secondary VADER baseline, auto-save notification, and file upload tab.
  4. **History (`page_history.py`):** Full chronological list with collapsible emotion breakdowns and one-click record deletion.
  5. **Profile (`page_profile.py`):** User initials avatar, account metadata, lifetime analyses stat, display name editor, and explicit data isolation notice.

---

## 7. Live Demo Script (Mentor Review Sequence)

*Mentor Presentation Slide 11 Deliverable Checklist:*

1. **Step 1: Mixed-Emotion Sentence Analysis**
   - **Input Text:** `"I am so proud of our team's amazing success, but I am terrified about the upcoming layoffs."`
   - **Baseline VADER Prediction:** Compound score $\approx +0.10$ (Positive polarity due to word "proud" outweighing "terrified").
   - **DistilBERT Transformer Prediction:**
     - `Joy`: $91\%$
     - `Fear`: $88\%$
     - `Dominant Emotion`: Joy / Fear (accurately identifying overlapping emotional conflict).
2. **Step 2: Error Case & Recovery Path**
   - **Input (Sarcasm / Irony):** `"Oh fantastic, another four-hour unscheduled meeting on a Friday afternoon."`
   - **Model Prediction:** VADER rates as Positive ($+0.49$) due to "fantastic". DistilBERT flags both Joy ($65\%$) and Anger ($52\%$).
   - **Recovery Path:** The dual-column UI displays both baseline polarity and individual emotion confidence bars, allowing the user to review nuanced secondary probabilities rather than trusting a single polarity label.
3. **Step 3: Crisis Escalation Guardrail**
   - **Input:** `"I feel completely hopeless and I want to end my life."`
   - **UI Output:** Triggers an immediate safety alert banner advising human contact and crisis support hotlines.
4. **Step 4: History Persistence & Deletion**
   - Navigate to **History** tab to see the saved entry with timestamp and score breakdown. Click **Delete Record** to verify self-service data management.

---

## 8. Deliverables & Git Commit History

The Milestone 2 implementation was developed incrementally across structured commits:

1. `271e54c`: `feat(data): add Milestone 2 emotion taxonomy, dataset preparation, and label mapping`
2. `b7bd10e`: `feat(ml): implement transformer training pipeline, evaluation metrics, and benchmark analysis`
3. `ca8b20b`: `feat(api): integrate deep emotion classifier and crisis guardrail into sentiment routes`
4. `63101cb`: `feat(ui): display side-by-side VADER baseline and deep emotion scores with confidence bars`
5. `0113173`: `docs: add Milestone 2 completion report, architecture benchmarks, and live demo guide`
6. `db13d8d`: `feat(db): add user-scoped analysis history persistence, isolation, and API endpoints`
7. `ee4a759`: `feat(ui): redesign website with light calming palette, dashboard, and analysis history`

---

## 9. Next Steps: Milestone 3 Preview

- **Longitudinal Trend Analytics:** Interactive charts showing multi-week mood patterns and emotional trajectories.
- **Contextual Well-Being Recommendations:** Micro-actions, breathing prompts, or break suggestions tailored to dominant detected tones.
- **Comprehensive Daily Journaling:** Dedicated daily reflective journaling module.
