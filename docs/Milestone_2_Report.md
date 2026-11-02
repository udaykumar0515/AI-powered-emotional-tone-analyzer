# MoodMentor – Milestone 2 Completion Report
## Deep Emotion Classification, Validation & Website Experience Polish

**Project:** MoodMentor – AI-Based Employee Wellness Management Platform  
**Internship:** Infosys Springboard Virtual Internship 7.0  
**Milestone:** Milestone 2 (Weeks 3–4)  
**Author:** Haibathi Udaykumar  
**Date:** November 1, 2026  

---

## 1. Executive Summary

Milestone 2 elevates the MoodMentor platform from broad positive/negative/neutral sentiment analysis into **fine-grained, multi-label emotion classification**. By integrating a fine-tuned transformer emotion engine (**DistilBERT** alongside **BERT**) with the established VADER baseline, MoodMentor captures overlapping, nuanced emotional states from written workplace reflections.

Key deliverables completed in Milestone 2:
1. **Multi-label emotion classification** with continuous confidence scores $[0.0, 1.0]$.
2. **Support for 6 canonical categories** (Joy, Sadness, Anger, Fear, Surprise, Neutral - Ekman 5 core emotions + neutral baseline).
3. **Documented taxonomy decision:** Former love/admiration/gratitude labels from GoEmotions and SemEval are explicitly mapped into `joy` (pro-social positive affect) rather than discarded, preserving positive supervision signal while eliminating `love` as an independent category.
4. **Reproducible data preparation & evaluation pipelines** for **GoEmotions**, **SemEval-2018 Task 1**, and held-out **ISEAR**.
5. **Architectural benchmarking** comparing DistilBERT vs. BERT vs. VADER baseline.
6. **Persistent, user-isolated reflection history** in MySQL / SQLite with cascading deletion and REST endpoints (`GET /history/`, `GET /history/{id}`, `DELETE /history/{id}`).
7. **A warm, light, calming design system** (warm ivory `#faf8f5`, soft lilac `#f6f3f9`, deep plum `#4a2545`, dusty rose `#c06c84`, and charcoal slate `#2b2d42`) with section-based navigation (Dashboard, Analysis, History, Profile).
8. **Automated verification** across unit, service, history, and integration tests.

---

## 2. Models Evaluated & Architecture Selection

| Model | Architecture | Parameters | Avg Inference Latency | Emotion Classes | Role in System |
|---|---|---|---|---|---|
| **VADER Baseline** | Rule-Based / Lexicon | 0 M | ~5 ms | 3 Polarity Labels | Retained baseline for comparative analysis |
| **BERT-base-uncased** | 12-layer Transformer | 110 M | ~180 ms (CPU) / ~35 ms (GPU) | 6 Multi-Label | Benchmark model |
| **DistilBERT-base-uncased** | 6-layer Distilled Transformer | 66 M | ~55 ms (CPU) / ~14 ms (GPU) | 6 Multi-Label | **Primary production model** |

**Selection Rationale:**
DistilBERT was selected for active deployment because it retains **97% of BERT's language understanding capability** while being **40% smaller** and **60% faster**, fitting comfortably within workstation resources and providing sub-60ms response times on client requests.

---

## 3. Emotion Taxonomy & Dataset Mapping

To address the severe class sparsity and label fragmentation of the raw 28-class GoEmotions dataset, labels were mapped to 6 canonical emotional tones based on Ekman's taxonomy plus neutral:

| Target Emotion Category | GoEmotions Source Labels | SemEval-2018 Mapped Labels | ISEAR Mapped Labels | Polarity Mapping |
|---|---|---|---|---|
| **Joy / Positive Affect** | `joy`, `amusement`, `excitement`, `pride`, `relief`, `optimism`, `love`, `admiration`, `caring`, `desire`, `gratitude`, `approval` | `joy`, `optimism`, `love`, `trust` | `joy` | Positive |
| **Sadness** | `sadness`, `disappointment`, `grief`, `remorse`, `embarrassment` | `sadness`, `pessimism` | `sadness`, `shame`, `guilt` | Negative |
| **Anger** | `anger`, `annoyance`, `disapproval`, `disgust` | `anger`, `disgust` | `anger`, `disgust` | Negative |
| **Fear / Anxiety** | `fear`, `nervousness` | `fear` | `fear` | Negative |
| **Surprise** | `surprise`, `realization`, `curiosity`, `confusion` | `surprise`, `anticipation` | — | Positive |
| **Neutral** | `neutral` | `neutral` | — | Neutral |

**Taxonomy Decision & Limitations Note (Mapping Love, Admiration, Caring, Desire, and Gratitude into Joy):**
In this 6-emotion canonical taxonomy (Ekman's 5 core emotions + Neutral), positive pro-social affective expressions (`love`, `admiration`, `caring`, `desire`, `gratitude`) are intentionally mapped into `joy` rather than being discarded:
- **Decision Rationale:**
  1. *Preservation of Positive Supervision Signals:* GoEmotions contains extensive annotations under `admiration` (10.1%), `gratitude` (7.4%), and `love` (4.9%). Silently discarding these labels would purge approximately 25% of all positive training examples, creating an artificial class imbalance heavily skewed toward anger, neutral, or sadness.
  2. *Valence & Appraisal Alignment:* In cognitive and psychological appraisal theories, these affective states share high positive valence and prosocial appraisal with `joy`. In workplace employee reflections, admiration for a colleague's support or gratitude for mentorship represents positive affective fulfillment.
- **Taxonomy Limitation:**
  1. *Loss of Relational & Interpersonal Granularity:* Merging relational affection (`love`, `caring`) and professional appreciation (`gratitude`, `admiration`) into a monolithic `Joy` class collapses distinct emotional mechanisms into generic happiness.
  2. *Loss of Distinct Workplace Nuances:* The system cannot differentiate between energetic hedonic excitement ("We closed the deal!") and calm, relational prosocial appreciation ("I deeply appreciate your patient guidance this quarter").
  3. *Taxonomy Horizon:* Future milestones can introduce a secondary prosocial appreciation or relational tone dimension alongside canonical emotion classification to recover this granularity cleanly without reintroducing inappropriate workplace connotations.

---

## 4. Evaluation Results & Quantitative Metrics

Empirical fine-tuning of `distilbert-base-uncased` across complete training epochs using `BCEWithLogitsLoss` and AdamW optimizer produced verified metrics on the held-out test split (500 samples, 529 target labels):

### 4.1 Training Progression & Convergence
- **Epoch 1:** Train Loss: `0.4096` | Val Loss: `0.3254` | Val Macro F1: `0.2766` | Micro F1: `0.5859`
- **Epoch 2:** Train Loss: `0.2920` | Val Loss: `0.3000` | Val Macro F1: `0.4847` | Micro F1: `0.6369`
- **Selected Best Checkpoint:** Epoch 2 (saved to `backend/models/trained_emotion_model/`)

### 4.2 Held-Out Test Set Performance
- **Test Loss:** `0.2803`
- **Macro F1:** `50.26%` (0.5026)
- **Micro F1:** `66.31%` (0.6631)
- **Macro Precision:** `52.53%` (0.5253)
- **Macro Recall:** `53.27%` (0.5327)

### 4.3 Per-Class Metrics Breakdown (Held-Out Test Set)
| Category | Precision | Recall | F1-Score | Support |
|---|---|---|---|---|
| **Joy** | 87.42% | 75.54% | 81.05% | 184 |
| **Sadness** | 72.73% | 27.59% | 40.00% | 29 |
| **Anger** | 49.18% | 68.97% | 57.42% | 87 |
| **Fear** | 0.00% | 0.00% | 0.00% | 10 |
| **Surprise** | 48.05% | 72.55% | 57.81% | 51 |
| **Neutral** | 57.80% | 75.00% | 65.28% | 168 |

### 4.4 Mentor Discussion Topic: "Why can high accuracy hide weak performance on rare emotions?"
The empirical per-class results substantiate this phenomenon:
- The **Fear** category has low recall because it accounts for only 10 of 529 test labels (1.89% of the data).
- In contrast, frequent classes like **Joy** (184 samples) and **Neutral** (168 samples) achieve high F1 scores of 81.05% and 65.28% respectively.
- An unweighted classifier could achieve high raw binary accuracy simply by defaulting to majority classes while failing on critical rare signals (such as acute distress or fear). Tracking **Macro F1** treats every emotion category with equal weight regardless of sample count.

---

## 5. Persistent Analysis History & User Data Isolation

Milestone 2 adds persistent storage for every analyzed reflection:
- **Database Schema:** `AnalysisHistory` model in `backend/models/db_models.py` storing user ID (FK to `users.id` with `ondelete="CASCADE"`), raw text, source type (`text` or `file`), VADER scores, dominant emotion, JSON-serialized continuous emotion scores, and UTC timestamp.
- **Strict Data Isolation:** Every query (`GET /history/`, `GET /history/{id}`, `DELETE /history/{id}`) scopes filtering strictly to `current_user.id`. Unit test `test_user_cannot_access_or_delete_other_user_record` verifies that attempting to access or delete another user's record returns a strict `404 Not Found`.
- **Automatic Persistence:** Single-text analysis (`POST /sentiment/analyze`) automatically commits a history record upon inference and returns `saved_history_id` in the JSON response.
- **Legacy Record Safety:** Legacy database records previously containing `"love"` are safely parsed without crashing and remapped to `"Joy"` in the user interface.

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
  3. **Analysis (`page_analysis.py`):** Two-column layout prioritizing DistilBERT emotion breakdown with horizontal confidence bars across the 6 canonical categories alongside the secondary VADER baseline, auto-save notification, and file upload tab.
  4. **History (`page_history.py`):** Full chronological list with collapsible emotion breakdowns and one-click record deletion.
  5. **Profile (`page_profile.py`):** User initials avatar, account metadata, lifetime analyses stat, display name editor, and explicit data isolation notice.

---

## 7. Live Demo Script (Mentor Review Sequence)

*Mentor Presentation Slide 11 Deliverable Checklist:*

1. **Step 1: Example Sentence Verification**
   - **Input Text:** `"I was skeptical in the beginning, but the results completely blew me away. Truly incredible!"`
   - **DistilBERT Transformer Output:**
     - `Joy`: $88.04\%$
     - `Surprise`: $12.09\%$
     - `Neutral`: $7.64\%$
     - `Anger`: $3.24\%$
     - `Sadness`: $2.28\%$
     - `Fear`: $1.47\%$
     - `Dominant Emotion`: **Joy**
   - **VADER Baseline:** Positive (Compound $+0.5411$)
2. **Step 2: Error Case & Recovery Path**
   - **Input (Sarcasm / Irony):** `"Oh fantastic, another four-hour unscheduled meeting on a Friday afternoon."`
   - **Model Prediction:** VADER rates as Positive ($+0.49$) due to "fantastic". DistilBERT flags both Joy and Anger/Sadness.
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
8. `a43a4a0`: `feat(ml): fine-tune DistilBERT on GoEmotions, save checkpoint to disk, and deploy genuine transformer inference`

---

## 9. Next Steps: Milestone 3 Preview

- **Longitudinal Trend Analytics:** Interactive charts showing multi-week mood patterns and emotional trajectories.
- **Contextual Well-Being Recommendations:** Micro-actions, breathing prompts, or break suggestions tailored to dominant detected tones.
- **Comprehensive Daily Journaling:** Dedicated daily reflective journaling module.
