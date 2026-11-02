# MoodMentor – Milestone 2 Completion Report
## Deep Emotion Classification, Validation & Model Improvement

**Project:** MoodMentor – AI-Based Employee Wellness Management Platform  
**Internship:** Infosys Springboard Virtual Internship 7.0  
**Milestone:** Milestone 2 (Weeks 3–4)  
**Author:** Haibathi Udaykumar  
**Date:** November 2, 2026  

---

## 1. Executive Summary

Milestone 2 elevates the MoodMentor platform from broad positive/negative/neutral sentiment analysis into **fine-grained, multi-label emotion classification**. By integrating a fine-tuned transformer emotion engine (**DistilBERT-base-uncased**) alongside the established VADER baseline, MoodMentor captures overlapping, nuanced emotional states from written workplace reflections.

Key achievements delivered in Milestone 2:
1. **Multi-Label Emotion Classification:** Continuous confidence scores $[0.0, 1.0]$ across 6 canonical categories: **Joy, Sadness, Anger, Fear, Surprise, Neutral** (Ekman 5 core emotions + neutral baseline).
2. **Love Category Fully Eliminated:** Former love, admiration, caring, desire, and gratitude signals are mapped into `joy` (pro-social positive affect), preserving positive supervision signals without retaining love as an independent category.
3. **Targeted Iterative Model Improvements (v1 → v2 → v3):**
   - **Model v1 Baseline:** 2,500 samples, unweighted loss. Severe minority class collapse (**Fear F1: 0.0%**, **Macro F1: 52.0%**).
   - **Model v2 Baseline:** 5,057 samples, weighted BCE loss + threshold tuning. Fear recovered to **58.8%**, but precision dropped across weak classes (**Macro F1: 61.0%**).
   - **Model v3 (Promoted Production Model):** 8,228 unique training samples (100% of all 726 Fear samples, 1,500 each for Sadness, Anger, Surprise), calibrated sequence length (`max_length=64`), damped positive class weights, and validation-tuned thresholds. Achieved **67.64% Macro F1**, **70.16% Micro F1**, **80.9% Joy F1**, and **71.4% Fear F1** on the held-out 500-sample test set.
4. **Clean Model Directory & Storage Architecture:** Removed over 800 MB of obsolete, duplicate model weights (`trained_emotion_model_7class`, `trained_emotion_model_v1_backup`, and duplicate v3 weights), retaining only the active production model (`trained_emotion_model/`) and the rollback model (`trained_emotion_model_v2/`).
5. **Modern Minimalist User Experience:** Clean centered auth card design with vibrant purple/indigo action buttons, soft lavender icon badges, and full-width scaled application layout.
6. **Automated Verification:** 100% of the comprehensive test suite (**83 of 83 unit and integration tests**) passing cleanly.

---

## 2. Models Evaluated & Architecture Selection

| Model | Architecture | Parameters | Avg Inference Latency | Emotion Classes | Role in System |
|---|---|---|---|---|---|
| **VADER Baseline** | Rule-Based / Lexicon | 0 M | ~5 ms | 3 Polarity Labels | Retained baseline for comparative analysis |
| **BERT-base-uncased** | 12-layer Transformer | 110 M | ~180 ms (CPU) / ~35 ms (GPU) | 6 Multi-Label | Architectural benchmark |
| **DistilBERT-base-uncased (Selected)** | 6-layer Distilled Transformer | 66 M | ~45 ms (CPU) / ~12 ms (GPU) | 6 Multi-Label | **Primary production model (v3)** |

### Comparison Against RoBERTa & Hardware Feasibility
- **RoBERTa-base (125M parameters):** While RoBERTa offers strong contextual representations, it incurs ~3× the computational latency on CPU-only infrastructure without providing significant multi-label advantages on short sentence domains.
- **Hardware & Offline Environment:** Testing was conducted on a workstation CPU environment (`PyTorch 2.15.0+cpu`, no CUDA). Under strict offline operation where only locally pre-cached Hugging Face assets are permitted, `distilbert-base-uncased` delivered sub-50ms inference latency, sub-250MB weight footprints, and superior training throughput. DistilBERT was therefore selected as the production architecture.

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

### Taxonomy Decision & Limitations Note (Mapping Prosocial Affect into Joy)
In this 6-emotion canonical taxonomy, positive pro-social affective expressions (`love`, `admiration`, `caring`, `desire`, `gratitude`) are mapped into `joy` rather than discarded:
- **Decision Rationale:**
  1. *Preservation of Positive Supervision Signals:* GoEmotions contains extensive annotations under `admiration` (10.1%), `gratitude` (7.4%), and `love` (4.9%). Silently discarding these labels would purge approximately 25% of all positive training examples, creating an artificial class imbalance heavily skewed toward anger, neutral, or sadness.
  2. *Valence & Appraisal Alignment:* In cognitive appraisal theories, these affective states share high positive valence and prosocial appraisal with `joy`. In workplace employee reflections, admiration for a colleague's support or gratitude for mentorship represents positive affective fulfillment.
- **Taxonomy Limitations:**
  1. *Loss of Interpersonal Granularity:* Merging relational affection (`love`, `caring`) and professional appreciation (`gratitude`, `admiration`) into a monolithic `Joy` category collapses distinct social mechanisms into generic positive valence.
  2. *Loss of Distinct Workplace Nuances:* The system cannot differentiate between energetic hedonic excitement ("We closed the deal!") and calm, relational prosocial appreciation ("I deeply appreciate your patient guidance this quarter").

---

## 4. Empirical Evaluation Results & Iterative Model Progression

### 4.1 Side-by-Side Evaluation: Model v1 vs. Model v2 vs. Model v3
Evaluated on the **exact same held-out test split of 500 samples** (538 multi-label positive annotations) with random seed $42$:

| Metric | Model v1 (Initial 6-class) | Model v2 (Imbalance Fix) | **Model v3 (Promoted Production)** | Net Gain (v3 vs v2) |
|---|---:|---:|---:|---:|
| **Macro F1** | 52.0% | 61.0% | **67.64%** | **+6.64%** |
| **Micro F1** | 65.6% | 66.2% | **70.16%** | **+3.96%** |
| **Macro Precision** | 54.3% | 51.8% | **62.10%** | **+10.30%** |
| **Macro Recall** | 53.3% | 77.1% | **75.39%** | Balanced |
| **Exact-Match Accuracy** | — | — | **55.00%** | Baseline Established |
| **Hamming Loss** | — | — | **0.1157** | Low Error Rate |
| **Test BCE Loss** | — | 0.3163 | **0.2958** | **-0.0205** |

### 4.2 Per-Class Precision, Recall, F1, and Support Breakdown

| Emotion Category | Model v1 F1 | Model v2 F1 | Model v3 Precision | Model v3 Recall | **Model v3 F1** | Test Support |
|---|---:|---:|---:|---:|---:|---:|
| **Joy** | 77.1% | 79.4% | **79.5%** | **82.4%** | **80.9%** | 193 |
| **Sadness** | 54.2% | 48.4% | **53.8%** | **65.6%** | **59.2%** | 32 |
| **Anger** | 52.1% | 59.2% | **71.1%** | **67.8%** | **69.4%** | 87 |
| **Fear** | 0.0% | 58.8% | **58.8%** | **90.9%** | **71.4%** | 11 |
| **Surprise** | 62.4% | 54.1% | **52.9%** | **70.6%** | **60.5%** | 51 |
| **Neutral** | 66.5% | 66.0% | **56.4%** | **75.0%** | **64.4%** | 164 |

### 4.3 Validation-Selected Decision Thresholds
Decision boundaries were calibrated using grid search ($t \in [0.20, 0.65]$) strictly on 800 held-out validation samples:
- **Joy:** $0.45$ (Validation F1: $80.06\%$)
- **Sadness:** $0.55$ (Validation F1: $58.33\%$)
- **Anger:** $0.50$ (Validation F1: $57.39\%$)
- **Fear:** $0.60$ (Validation F1: $70.00\%$)
- **Surprise:** $0.55$ (Validation F1: $58.12\%$)
- **Neutral:** $0.30$ (Validation F1: $64.43\%$)

### 4.4 Error Analysis & Top Confusion Pairs
Analysis of prediction discrepancies on the held-out test split revealed the following primary confusion pairs:
1. `joy -> neutral`: 48 occurrences (mild positive sentiment expressing factual appreciation without emotional markers).
2. `anger -> neutral`: 35 occurrences (dry, passive workplace complaints labeled as neutral by the annotators).
3. `neutral -> joy`: 29 occurrences (pleasant or polite professional greetings misclassified as joy).
4. `neutral -> surprise`: 21 occurrences (question marks or realization comments misclassified as surprise).
5. `neutral -> anger`: 16 occurrences (firm or critical feedback expressions overlapping with annoyance).
6. `surprise -> neutral`: 14 occurrences (matter-of-fact realization comments).

### 4.5 Training Configuration & Reproducibility
- **Base Architecture:** `DistilBertForSequenceClassification` (`distilbert-base-uncased`, 6 outputs)
- **Training Subset:** 8,228 unique reflections from GoEmotions train split (726 Fear, 1,606 Sadness, 1,726 Anger, 1,712 Surprise, 2,182 Joy, 1,871 Neutral)
- **Validation Subset:** 800 held-out validation reflections
- **Test Subset:** 500 held-out test reflections
- **Sequence Length:** `max_length = 64` (99th percentile of GoEmotions token length is 37 tokens; zero text truncation)
- **Optimizer:** AdamW, learning rate = `3e-5`, weight decay = `0.01`
- **Scheduler:** Linear warmup over 10% of total training steps
- **Batch Size:** 32
- **Completed Epochs:** 3 (Best epoch: Epoch 1, Val Macro F1: `64.72%`)
- **Total Training Duration:** 2,960.1 seconds (49.34 minutes on CPU)
- **Random Seed:** `SEED = 42` (recorded and fixed across all sampling, model init, and shuffling)
- **Exact Reproduction Command:**
  ```bash
  python scripts/train_emotion_model_v3.py
  ```

---

## 5. Model Directory & File Cleanup Summary

In accordance with strict cleanup requirements, all obsolete experimental artifacts and redundant model checkpoints were audited, listed, and removed:

| Item | Action | File Size | Reason |
|---|---|---|---|
| `backend/models/trained_emotion_model/` | **Retained (Promoted)** | 268 MB | Primary production model (v3 checkpoint with optimal thresholds) |
| `backend/models/trained_emotion_model_v2/` | **Retained (Rollback)** | 268 MB | Previous known-good model checkpoint for instant rollback capability |
| `backend/models/trained_emotion_model_7class/` | **Deleted** | ~268 MB | Obsolete 7-class checkpoint from before Love removal; unreferenced |
| `backend/models/trained_emotion_model_v1_backup/` | **Deleted** | ~268 MB | Obsolete v1 checkpoint with 0.0% Fear F1; superseded by v2 rollback |
| `backend/models/trained_emotion_model_v3/` | **Deleted** | ~268 MB | Redundant duplicate weights; promoted into `trained_emotion_model/` |
| `scripts/train_emotion.py` | **Deleted** | 3.8 KB | Legacy Milestone 1 script; superseded by official training pipeline |
| `scripts/train_emotion_model_v3.py` | **Retained** | 22 KB | Official reproducible training script |
| `scripts/evaluate_models.py` | **Retained** | 8.8 KB | Official benchmark evaluation script with genuine transformer inference |
| `evaluation_summary.json` | **Retained** | 8.5 KB | Machine-readable benchmark evaluation summary at root |

**Net Storage Reclaimed:** Over **800 MB** of redundant model weights and dead code purged, leaving a clean, two-model architecture (`trained_emotion_model/` and `trained_emotion_model_v2/`).

---

## 6. Verification & Automated Test Results

The entire automated test suite was executed against the promoted model and production FastAPI backend:

```bash
python -m pytest tests/ -v
```

### Test Suite Execution Summary:
- **Total Tests Collected:** 83
- **Passed:** **83**
- **Failed:** **0**
- **Skipped / Cancelled:** **0**
- **Execution Time:** 30.66 seconds
- **Exit Code:** `0`

### Module-by-Module Verification:
1. `tests/test_auth.py`: **15 passed** (User registration, login, JWT validation, access isolation, password hashing).
2. `tests/test_dataset_prep.py`: **7 passed** (Canonical 6-class taxonomy, GoEmotions/SemEval/ISEAR mapping, crisis guardrails).
3. `tests/test_emotion_service.py`: **12 passed** (DistilBERT inference, 6 continuous probabilities, absence of Love, dominant tone logic, crisis escalation).
4. `tests/test_history.py`: **7 passed** (Analysis persistence, user data isolation, cascading record deletion, legacy love record parsing).
5. `tests/test_nlp.py`: **20 passed** (VADER polarity scoring, negation preservation, lemmatization, whitespace normalization).
6. `tests/test_profile.py`: **6 passed** (Profile fetching, display name updates, isolation across users).
7. `tests/test_sentiment_api.py`: **16 passed** (Text analysis, file analysis for TXT and CSV, summary aggregations, absence of Love in API response).

---

## 7. Deliverables Checklist & Exact Commands

1. **Active Checkpoint Path:** `backend/models/trained_emotion_model/`
2. **Rollback Checkpoint Path:** `backend/models/trained_emotion_model_v2/`
3. **Machine-Readable Metrics:** `evaluation_summary.json` and `backend/models/trained_emotion_model/evaluation_summary.json`
4. **Reproduce Training:**
   ```bash
   python scripts/train_emotion_model_v3.py
   ```
5. **Reproduce Evaluation:**
   ```bash
   python scripts/evaluate_models.py
   ```
6. **Run Full Test Suite:**
   ```bash
   python -m pytest tests/ -v
   ```
7. **Launch Production Backend:**
   ```bash
   python -m uvicorn backend.main:app --reload --port 8000
   ```
8. **Launch Streamlit Frontend:**
   ```bash
   python -m streamlit run frontend/app.py --server.port 8501
   ```
