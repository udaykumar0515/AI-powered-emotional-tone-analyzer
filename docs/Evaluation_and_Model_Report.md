# MoodMentor – Model Evaluation & Benchmark Report

**Project:** MoodMentor – AI-Based Employee Wellness Management Platform  
**Author:** Haibathi Udaykumar  

---

## 1. Executive Summary

MoodMentor pairs a rule-based **VADER** sentiment baseline with a fine-tuned transformer emotion engine (**DistilBERT-base-uncased**) to classify nuanced emotional tones across six canonical categories: **Joy, Sadness, Anger, Fear, Surprise, and Neutral (displayed as Calm in the UI)**.

Key capabilities & evaluation highlights:
1. **Multi-Label Emotion Classification:** Continuous confidence scores $[0.0, 1.0]$ across 6 canonical categories with uncertainty/mixed-tone flagging (`top_confidence < 0.45` or margin `< 0.08`).
2. **Pro-Social Affect Mapping:** Former `love`, `admiration`, `caring`, `desire`, and `gratitude` signals are mapped into `joy`, preserving positive supervision signals across 6 clean canonical labels.
3. **Targeted Model Progression (Held-out 500-sample test split, seed 42):**
   - **Initial Baseline:** 2,500 samples, unweighted loss (**Macro F1: 52.0%**, Fear F1: 0.0%).
   - **Intermediate Tuning:** 5,057 samples, weighted BCE loss + threshold tuning (**Macro F1: 61.0%**, Fear F1: 58.8%).
   - **Final Production Model:** 12,761 unique training samples, calibrated `max_length=50`, focal/damped class weights, and validation-tuned thresholds (**Macro F1: 70.39%**, **Micro F1: 72.12%**, **Exact-Match Accuracy: 59.20%**, **Joy F1: 82.1%**, **Fear F1: 75.0%**).
4. **Batched CPU Throughput:** Batched transformer + spaCy inference processes **500 journal entries in 6.876 seconds** (`72.72 entries/sec` on CPU — well under the `< 120s` target).

---

## 2. Models Evaluated & Architecture Selection

| Model | Architecture | Parameters | Avg Inference Latency | Emotion Classes | Role in System |
|---|---|---|---|---|---|
| **VADER Baseline** | Rule-Based / Lexicon | 0 M | ~5 ms | 3 Polarity Labels | Retained baseline for comparative analysis |
| **BERT-base-uncased** | 12-layer Transformer | 110 M | ~180 ms (CPU) / ~35 ms (GPU) | 6 Multi-Label | Architectural benchmark |
| **DistilBERT-base-uncased (Selected)** | 6-layer Distilled Transformer | 66 M | ~45 ms (CPU) / ~12 ms (GPU) | 6 Multi-Label | **Primary production model** |

---

## 3. Emotion Taxonomy & Dataset Mapping

| Target Emotion Category | GoEmotions Source Labels | SemEval-2018 Mapped Labels | ISEAR Mapped Labels | Polarity Mapping |
|---|---|---|---|---|
| **Joy / Positive Affect** | `joy`, `amusement`, `excitement`, `pride`, `relief`, `optimism`, `love`, `admiration`, `caring`, `desire`, `gratitude`, `approval` | `joy`, `optimism`, `love`, `trust` | `joy` | Positive |
| **Sadness** | `sadness`, `disappointment`, `grief`, `remorse`, `embarrassment` | `sadness`, `pessimism` | `sadness`, `shame`, `guilt` | Negative |
| **Anger** | `anger`, `annoyance`, `disapproval`, `disgust` | `anger`, `disgust` | `anger`, `disgust` | Negative |
| **Fear / Anxiety** | `fear`, `nervousness` | `fear` | `fear` | Negative |
| **Surprise** | `surprise`, `realization`, `curiosity`, `confusion` | `surprise`, `anticipation` | — | Positive |
| **Neutral (UI: Calm)** | `neutral` | `neutral` | — | Neutral |

---

## 4. Empirical Evaluation Results

### 4.1 Model Progression (Held-Out 500-Sample Test Split, Seed 42)

| Metric | Initial Baseline | Intermediate Tuning | **Production Model** |
|---|---:|---:|---:|
| **Macro F1** | 52.0% | 61.0% | **70.39%** |
| **Micro F1** | 65.6% | 66.2% | **72.12%** |
| **Macro Precision** | 54.3% | 51.8% | **66.94%** |
| **Macro Recall** | 53.3% | 77.1% | **74.99%** |
| **Exact-Match Accuracy** | — | — | **59.20%** |
| **Hamming Loss** | — | — | **0.1057** |

### 4.2 Per-Class Breakdown

| Emotion Category | Initial Baseline F1 | Intermediate F1 | Production Precision | Production Recall | **Production F1** | Test Support |
|---|---:|---:|---:|---:|---:|---:|
| **Joy** | 77.1% | 79.4% | **83.4%** | **80.8%** | **82.1%** | 193 |
| **Sadness** | 54.2% | 48.4% | **72.4%** | **65.6%** | **68.9%** | 32 |
| **Anger** | 52.1% | 59.2% | **60.2%** | **74.7%** | **66.7%** | 87 |
| **Fear** | 0.0% | 58.8% | **69.2%** | **81.8%** | **75.0%** | 11 |
| **Surprise** | 62.4% | 54.1% | **52.9%** | **72.5%** | **61.2%** | 51 |
| **Neutral / Calm** | 66.5% | 66.0% | **63.5%** | **74.4%** | **68.5%** | 164 |

### 4.3 Validation Decision Thresholds & Training Setup
- **Thresholds:** `joy=0.48`, `sadness=0.60`, `anger=0.46`, `fear=0.62`, `surprise=0.50`, `neutral=0.36`
- **Training Configuration:** `distilbert-base-uncased`, 12,761 train / 800 val / 500 test samples, `max_length=50`, AdamW (`lr=3e-5`, `weight_decay=0.01`), batch size 32, seed 42.
- **Reproduce Training:** `python scripts/train_emotion_model.py`
- **Reproduce Evaluation:** `python scripts/evaluate_models.py`
- **Reproduce 500-Entry Benchmark:** `python scripts/benchmark_throughput.py`
