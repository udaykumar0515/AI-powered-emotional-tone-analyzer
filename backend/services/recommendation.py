"""
recommendation.py – Curated Wellness Recommendation Engine for MoodMentor.

Maps detected emotional tones (joy, sadness, anger, fear, surprise, neutral)
to evidence-based, low-friction micro-interventions across five categories:
- Mindfulness & Somatic Regulation
- Cognitive Reframing
- Physical Movement & Reset
- Gratitude & Savoring
- Interpersonal Communication Clarity
"""

from typing import Any

# Curated catalog of evidence-based wellness suggestions
RECOMMENDATION_CATALOG: dict[str, list[dict[str, str]]] = {
    "sadness": [
        {
            "suggestion_id": "sadness_self_compassion",
            "title": "Self-Compassion Pause",
            "category": "Mindfulness",
            "emotion_trigger": "sadness",
            "description": (
                "Place a comforting hand over your chest or forearm. Take three deep, "
                "unhurried breaths and acknowledge that feeling down is a natural human experience."
            ),
            "action_step": "Close your eyes for 2 minutes and offer yourself the same gentleness you would give a friend.",
        },
        {
            "suggestion_id": "sadness_restorative_walk",
            "title": "5-Minute Restorative Stroll",
            "category": "Physical Movement",
            "emotion_trigger": "sadness",
            "description": (
                "Gentle physical motion promotes neurochemical resets and lifts cognitive heaviness. "
                "Step away from your workstation or screens."
            ),
            "action_step": "Take a 5-minute stroll around your space or outdoors without looking at your phone.",
        },
        {
            "suggestion_id": "sadness_compassionate_journal",
            "title": "Compassionate Perspective Reframe",
            "category": "Cognitive Reframing",
            "emotion_trigger": "sadness",
            "description": (
                "Sadness often magnifies feelings of isolation or self-criticism. Re-anchoring your thoughts "
                "helps validate feelings without letting them define your identity."
            ),
            "action_step": "Write 2-3 sentences describing your current challenge from the viewpoint of someone who cares deeply about you.",
        },
    ],
    "anger": [
        {
            "suggestion_id": "anger_box_breathing",
            "title": "Box Breathing Reset (4-4-4-4)",
            "category": "Mindfulness",
            "emotion_trigger": "anger",
            "description": (
                "Inhale for 4 seconds, hold for 4 seconds, exhale for 4 seconds, and hold empty for 4 seconds. "
                "This rapid somatic technique activates parasympathetic vagal tone to down-regulate adrenaline."
            ),
            "action_step": "Complete 4 consecutive cycles of 4-4-4-4 box breathing right now.",
        },
        {
            "suggestion_id": "anger_tension_release",
            "title": "Progressive Tension Release",
            "category": "Physical Movement",
            "emotion_trigger": "anger",
            "description": (
                "Anger causes physiological clenching in the jaw, shoulders, and hands. Consciously releasing "
                "muscle tension signals safety to the brain's threat circuitry."
            ),
            "action_step": "Unclench your jaw, drop your shoulders down, and shake out both hands vigorously for 15 seconds.",
        },
        {
            "suggestion_id": "anger_boundary_reframe",
            "title": "Pause & Boundary Clarification",
            "category": "Cognitive Reframing",
            "emotion_trigger": "anger",
            "description": (
                "Anger is often an indicator that an important personal or professional boundary was crossed. "
                "Direct the energy into constructive clarity rather than reactive communication."
            ),
            "action_step": "Hold off on sending messages for 15 minutes. Write: 'What exact boundary needs to be established calmly here?'",
        },
    ],
    "fear": [
        {
            "suggestion_id": "fear_sensory_grounding",
            "title": "5-4-3-2-1 Sensory Grounding",
            "category": "Mindfulness",
            "emotion_trigger": "fear",
            "description": (
                "Anxiety pulls attention into speculative future catastrophes. Grounding brings cognitive processing "
                "back into your present sensory environment."
            ),
            "action_step": "Identify 5 things you can see, 4 you can touch, 3 you hear, 2 you smell, and 1 you taste.",
        },
        {
            "suggestion_id": "fear_decatastrophize",
            "title": "Reality Check & De-Catastrophizing",
            "category": "Cognitive Reframing",
            "emotion_trigger": "fear",
            "description": (
                "Fear magnifies unlikely worst-case scenarios. Grounding yourself in probability and agency "
                "reduces apprehension."
            ),
            "action_step": "Answer two questions: (1) What is the most realistic outcome? (2) What is one thing under my direct control right now?",
        },
        {
            "suggestion_id": "fear_micro_step",
            "title": "2-Minute Actionable Micro-Step",
            "category": "Physical Movement",
            "emotion_trigger": "fear",
            "description": (
                "Action is the fastest antidote to anxiety paralysis. Break down the daunting task into the smallest "
                "possible atomic step."
            ),
            "action_step": "Choose the very first micro-step that takes under 120 seconds to do, and complete it immediately.",
        },
    ],
    "joy": [
        {
            "suggestion_id": "joy_gratitude_savoring",
            "title": "Deliberate Savoring (60 Seconds)",
            "category": "Gratitude & Savoring",
            "emotion_trigger": "joy",
            "description": (
                "Positive emotions quickly pass due to the brain's hedonic adaptation. Consciously savoring "
                "deepens neural pathways for optimism and emotional resilience."
            ),
            "action_step": "Spend 60 uninterrupted seconds relishing why this moment or achievement feels rewarding.",
        },
        {
            "suggestion_id": "joy_share_uplift",
            "title": "Share the Spark (Peer Uplift)",
            "category": "Interpersonal Communication",
            "emotion_trigger": "joy",
            "description": (
                "Sharing genuine positive energy strengthens social connections and multiplies emotional well-being "
                "across teams and communities."
            ),
            "action_step": "Send a brief note of gratitude or a friendly shout-out to a collaborator who helped you along the way.",
        },
        {
            "suggestion_id": "joy_milestone_log",
            "title": "Milestone Victory Note",
            "category": "Cognitive Reframing",
            "emotion_trigger": "joy",
            "description": (
                "Preserving positive accomplishments creates a reliable emotional reservoir you can revisit during "
                "higher-stress periods."
            ),
            "action_step": "Write a 1-sentence note of this win in your personal journal or reflection log.",
        },
    ],
    "surprise": [
        {
            "suggestion_id": "surprise_orienting_breath",
            "title": "Orienting Breath & Neurological Pause",
            "category": "Mindfulness",
            "emotion_trigger": "surprise",
            "description": (
                "Surprise triggers a rapid orienting reflex that briefly suspends deliberate thinking. A purposeful "
                "physiological sigh restores equilibrium."
            ),
            "action_step": "Take two full inhales through your nose, followed by one long, slow exhale through your mouth.",
        },
        {
            "suggestion_id": "surprise_fact_check",
            "title": "Facts vs Assumptions Check",
            "category": "Cognitive Reframing",
            "emotion_trigger": "surprise",
            "description": (
                "When unexpected news arrives, minds tend to fill informational gaps with speculation. Differentiating "
                "verified facts prevents knee-jerk overreactions."
            ),
            "action_step": "List 2 facts you know for certain, and 2 key questions you need answered before drawing conclusions.",
        },
        {
            "suggestion_id": "surprise_sounding_board",
            "title": "Collaborative Sounding Board",
            "category": "Interpersonal Communication",
            "emotion_trigger": "surprise",
            "description": (
                "Discussing surprising developments with a neutral sounding board provides fresh perspective and "
                "prevents hasty conclusions."
            ),
            "action_step": "Message a trusted peer or mentor for a quick 5-minute sanity check on the new development.",
        },
    ],
    "neutral": [
        {
            "suggestion_id": "neutral_posture_hydration",
            "title": "Posture Check & Mindful Hydration",
            "category": "Physical Movement",
            "emotion_trigger": "neutral",
            "description": (
                "A balanced, neutral state is a prime opportunity to maintain baseline physical energy and avoid "
                "unconscious physical strain."
            ),
            "action_step": "Pour a glass of fresh water, roll your shoulders backward three times, and reset your seated posture.",
        },
        {
            "suggestion_id": "neutral_deep_work_focus",
            "title": "Deep Work Intention Setting",
            "category": "Cognitive Reframing",
            "emotion_trigger": "neutral",
            "description": (
                "Emotional equilibrium provides high mental bandwidth without cognitive interference. Direct this calm "
                "into high-value execution."
            ),
            "action_step": "Write down your single most critical objective for the next 60 minutes and eliminate ambient distractions.",
        },
        {
            "suggestion_id": "neutral_sensory_refresh",
            "title": "20-20-20 Visual Reset",
            "category": "Mindfulness",
            "emotion_trigger": "neutral",
            "description": (
                "Sustained screen focus produces unnoticed cognitive and ocular fatigue. A quick visual distance reset "
                "recharges cognitive stamina."
            ),
            "action_step": "Look at an object at least 20 feet away for 20 seconds, softening your gaze and breathing steadily.",
        },
    ],
}

# Alias mapping for non-canonical tags
_EMOTION_ALIASES = {
    "love": "joy",
    "caring": "joy",
    "gratitude": "joy",
    "optimism": "joy",
    "nervousness": "fear",
    "anxiety": "fear",
    "remorse": "sadness",
    "grief": "sadness",
    "disappointment": "sadness",
    "annoyance": "anger",
    "disgust": "anger",
    "curiosity": "surprise",
}


def normalize_emotion(emotion: str) -> str:
    """Normalize raw emotion string into one of the 6 canonical categories."""
    e = (emotion or "").strip().lower()
    return _EMOTION_ALIASES.get(e, e if e in RECOMMENDATION_CATALOG else "neutral")


def generate_recommendations(
    dominant_emotion: str,
    emotions: dict[str, float] | None = None,
    limit: int = 3,
) -> list[dict[str, Any]]:
    """
    Generate curated wellness recommendations tailored to the emotional profile.

    Parameters
    ----------
    dominant_emotion : str
        Primary detected emotion (e.g. sadness, anger, joy).
    emotions : dict[str, float] | None
        Optional dictionary of continuous confidence scores across all categories.
    limit : int
        Number of curated recommendations to return (default: 3).

    Returns
    -------
    list[dict[str, Any]]
        List of suggestion items with id, title, category, description, action_step.
    """
    canon_dom = normalize_emotion(dominant_emotion)
    primary_items = list(RECOMMENDATION_CATALOG.get(canon_dom, RECOMMENDATION_CATALOG["neutral"]))

    # If limit matches catalog size and no secondary emotion dominates, return primary
    if limit >= len(primary_items) or not emotions:
        return primary_items[:limit]

    # Look for a strong secondary emotion (score > 0.20 and different from primary)
    sorted_emos = sorted(
        [(normalize_emotion(k), v) for k, v in emotions.items() if normalize_emotion(k) != canon_dom],
        key=lambda x: x[1],
        reverse=True,
    )

    if sorted_emos and sorted_emos[0][1] >= 0.20:
        sec_emo = sorted_emos[0][0]
        sec_items = RECOMMENDATION_CATALOG.get(sec_emo, [])
        if sec_items:
            # Combine 2 primary + 1 secondary
            combined = primary_items[: limit - 1] + [sec_items[0]]
            return combined

    return primary_items[:limit]
