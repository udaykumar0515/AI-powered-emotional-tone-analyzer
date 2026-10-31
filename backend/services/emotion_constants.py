"""
emotion_constants.py – Canonical emotion taxonomy, label mappings, and safety guardrails.

Supports Milestone 2 requirements:
- At least 6 emotion categories (here 6 core emotions + neutral)
- GoEmotions mapping
- SemEval-2018 Task 1 mapping
- ISEAR mapping
- Safety escalation keywords (Responsible AI Guardrails)
"""

# Canonical 7 emotion classes for MoodMentor Milestone 2
# (6 core emotional tones + neutral baseline)
EMOTION_LABELS: list[str] = [
    "joy",
    "sadness",
    "anger",
    "fear",
    "love",
    "surprise",
    "neutral",
]

EMOTION_TO_ID: dict[str, int] = {label: idx for idx, label in enumerate(EMOTION_LABELS)}
ID_TO_EMOTION: dict[int, str] = {idx: label for label, idx in EMOTION_TO_ID.items()}

# Mapping from GoEmotions 28 fine-grained labels to MoodMentor 7 categories
GOEMOTIONS_MAPPING: dict[str, str] = {
    # Joy / Happiness
    "joy": "joy",
    "amusement": "joy",
    "excitement": "joy",
    "pride": "joy",
    "relief": "joy",
    "optimism": "joy",
    # Sadness
    "sadness": "sadness",
    "disappointment": "sadness",
    "grief": "sadness",
    "remorse": "sadness",
    # Anger
    "anger": "anger",
    "annoyance": "anger",
    "disapproval": "anger",
    "disgust": "anger",
    # Fear
    "fear": "fear",
    "nervousness": "fear",
    # Love / Affection
    "love": "love",
    "admiration": "love",
    "caring": "love",
    "desire": "love",
    "gratitude": "love",
    # Surprise
    "surprise": "surprise",
    "realization": "surprise",
    "curiosity": "surprise",
    "confusion": "surprise",
    # Neutral
    "neutral": "neutral",
    "approval": "joy",
    "embarrassment": "sadness",
}

# Mapping from SemEval-2018 Task 1 Subtask E-c (Affect in Tweets)
SEMEVAL_MAPPING: dict[str, str] = {
    "joy": "joy",
    "sadness": "sadness",
    "anger": "anger",
    "fear": "fear",
    "love": "love",
    "surprise": "surprise",
    "optimism": "joy",
    "trust": "love",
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
    "love": "positive",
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
