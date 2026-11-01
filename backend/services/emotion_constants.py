"""
emotion_constants.py – Canonical emotion taxonomy, label mappings, and safety guardrails.

Supports Milestone 2 requirements:
- Exactly 6 canonical emotion categories (Ekman's 5 core emotions + neutral: Joy, Sadness, Anger, Fear, Surprise, Neutral)
- GoEmotions mapping (with prosocial affection mapped into Joy)
- SemEval-2018 Task 1 mapping
- ISEAR mapping
- Safety escalation keywords (Responsible AI Guardrails)
"""

# Canonical 6 emotion classes for MoodMentor Milestone 2
# (Ekman 5 core emotions + neutral baseline: Joy, Sadness, Anger, Fear, Surprise, Neutral)
EMOTION_LABELS: list[str] = [
    "joy",
    "sadness",
    "anger",
    "fear",
    "surprise",
    "neutral",
]

EMOTION_TO_ID: dict[str, int] = {label: idx for idx, label in enumerate(EMOTION_LABELS)}
ID_TO_EMOTION: dict[int, str] = {idx: label for label, idx in EMOTION_TO_ID.items()}

# Mapping from GoEmotions 28 fine-grained labels to MoodMentor 6 canonical categories.
# NOTE ON TAXONOMY DECISION:
# In the 6-class taxonomy (Ekman core emotions + Neutral), positive pro-social affective
# expressions ('love', 'admiration', 'caring', 'desire', 'gratitude') are intentionally
# mapped into 'joy' (high positive valence, appreciation, and fulfillment) rather than
# discarded. This retains all positive affective supervision signals in the dataset.
GOEMOTIONS_MAPPING: dict[str, str] = {
    # Joy / Happiness & Pro-social Positive Affect
    "joy": "joy",
    "amusement": "joy",
    "excitement": "joy",
    "pride": "joy",
    "relief": "joy",
    "optimism": "joy",
    "love": "joy",
    "admiration": "joy",
    "caring": "joy",
    "desire": "joy",
    "gratitude": "joy",
    "approval": "joy",
    # Sadness
    "sadness": "sadness",
    "disappointment": "sadness",
    "grief": "sadness",
    "remorse": "sadness",
    "embarrassment": "sadness",
    # Anger
    "anger": "anger",
    "annoyance": "anger",
    "disapproval": "anger",
    "disgust": "anger",
    # Fear
    "fear": "fear",
    "nervousness": "fear",
    # Surprise
    "surprise": "surprise",
    "realization": "surprise",
    "curiosity": "surprise",
    "confusion": "surprise",
    # Neutral
    "neutral": "neutral",
}

# Mapping from SemEval-2018 Task 1 Subtask E-c (Affect in Tweets)
# Note: 'love' and 'trust' are mapped to 'joy' (positive affect).
SEMEVAL_MAPPING: dict[str, str] = {
    "joy": "joy",
    "sadness": "sadness",
    "anger": "anger",
    "fear": "fear",
    "love": "joy",
    "surprise": "surprise",
    "optimism": "joy",
    "trust": "joy",
    "disgust": "anger",
    "anticipation": "surprise",
    "pessimism": "sadness",
}

# Mapping from ISEAR (International Survey on Emotion Antecedents and Reactions)
ISEAR_MAPPING: dict[str, str] = {
    "joy": "joy",
    "fear": "fear",
    "anger": "anger",
    "sadness": "sadness",
    "disgust": "anger",
    "shame": "sadness",
    "guilt": "sadness",
}

# Polarity mapping to evaluate SemEval binary polarity accuracy (target >= 90%)
EMOTION_POLARITY: dict[str, str] = {
    "joy": "positive",
    "sadness": "negative",
    "anger": "negative",
    "fear": "negative",
    "surprise": "positive",  # Context-dependent, default positive in wellness context
    "neutral": "neutral",
}

# Safety escalation keywords (Responsible AI Guardrails - Milestone 2 Slide 18)
# Flags urgent distress / self-harm for human support escalation
CRISIS_KEYWORDS: set[str] = {
    "kill myself",
    "suicide",
    "end my life",
    "want to die",
    "self harm",
    "cut myself",
    "better off dead",
    "no reason to live",
    "cant go on living",
    "can't go on living",
}
