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
        {
            "suggestion_id": "sadness_trusted_checkin",
            "title": "Low-Pressure Warm Check-In",
            "category": "Interpersonal Communication",
            "emotion_trigger": "sadness",
            "description": (
                "Brief social connection buffers emotional heaviness without requiring a heavy conversation."
            ),
            "action_step": "Send a short message to a supportive friend or colleague simply sharing how your day is going.",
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
        {
            "suggestion_id": "anger_cool_water_reset",
            "title": "Cold Water Sensory Reset",
            "category": "Physical Movement",
            "emotion_trigger": "anger",
            "description": (
                "Cool temperature on the wrists or face triggers the mammalian dive reflex, rapidly lowering heart rate."
            ),
            "action_step": "Run cool water over your wrists for 30 seconds while taking two slow exhales.",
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
        {
            "suggestion_id": "fear_physiological_sigh",
            "title": "Double-Inhale Physiological Sigh",
            "category": "Mindfulness",
            "emotion_trigger": "fear",
            "description": (
                "Two stacked nasal inhales followed by an extended exhale offloads carbon dioxide and calms autonomic arousal."
            ),
            "action_step": "Perform 3 slow double-inhale sighs, making each exhale twice as long as your inhale.",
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
            "suggestion_id": "joy_achievement_log",
            "title": "Achievement Victory Note",
            "category": "Cognitive Reframing",
            "emotion_trigger": "joy",
            "description": (
                "Preserving positive accomplishments creates a reliable emotional reservoir you can revisit during "
                "higher-stress periods."
            ),
            "action_step": "Write a 1-sentence note of this win in your personal journal or reflection log.",
        },
        {
            "suggestion_id": "joy_stretch_energize",
            "title": "Energized Posture & Momentum Lock",
            "category": "Physical Movement",
            "emotion_trigger": "joy",
            "description": (
                "Channeling positive momentum into light movement reinforces creative focus for your next priority."
            ),
            "action_step": "Stand up, reach overhead for 15 seconds, and jot down one priority to tackle with this energy.",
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
        {
            "suggestion_id": "surprise_priority_triage",
            "title": "60-Second Priority Triage",
            "category": "Cognitive Reframing",
            "emotion_trigger": "surprise",
            "description": (
                "Unexpected changes feel chaotic until sorted into immediate vs. deferrable items."
            ),
            "action_step": "Write down what changes right now versus what can safely wait until tomorrow.",
        },
    ],
    "neutral": [
        {
            "suggestion_id": "neutral_posture_hydration",
            "title": "Posture Check & Mindful Hydration",
            "category": "Physical Movement",
            "emotion_trigger": "neutral",
            "description": (
                "A calm, balanced state is a prime opportunity to maintain baseline physical energy and avoid "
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
                "Calm emotional equilibrium provides high mental bandwidth without cognitive interference. Direct this clarity "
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
        {
            "suggestion_id": "neutral_gratitude_anchor",
            "title": "Quiet Appreciation Check-In",
            "category": "Gratitude & Savoring",
            "emotion_trigger": "neutral",
            "description": (
                "Using calm moments to notice one steady aspect of your day builds baseline emotional resilience."
            ),
            "action_step": "Take 30 seconds to note one small thing going smoothly in your routine today.",
        },
    ],
}

# Alias mapping for non-canonical tags
_EMOTION_ALIASES = {
    "calm": "neutral",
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


def _rank_candidates(
    items: list[dict[str, str]],
    exclude_ids: set[str] | None = None,
    deprioritize_ids: set[str] | None = None,
) -> list[dict[str, str]]:
    """Filter out excluded suggestions and push already-seen ones behind fresh picks."""
    excl = exclude_ids or set()
    deprio = deprioritize_ids or set()
    fresh = [it for it in items if it["suggestion_id"] not in excl and it["suggestion_id"] not in deprio]
    seen_ok = [it for it in items if it["suggestion_id"] not in excl and it["suggestion_id"] in deprio]
    ranked = fresh + seen_ok
    return ranked if ranked else list(items)


def get_alternative_recommendation(
    emotion_trigger: str,
    exclude_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Return a single fresh alternative recommendation for retry requests."""
    canon = normalize_emotion(emotion_trigger)
    pool = list(RECOMMENDATION_CATALOG.get(canon, RECOMMENDATION_CATALOG["neutral"]))
    excl = exclude_ids or set()
    candidates = [it for it in pool if it["suggestion_id"] not in excl]
    if candidates:
        return candidates[0]
    # Fallback across other categories if current category exhausted
    for other_emo, other_items in RECOMMENDATION_CATALOG.items():
        if other_emo == canon:
            continue
        for it in other_items:
            if it["suggestion_id"] not in excl:
                return it
    return pool[0]


def generate_recommendations(
    dominant_emotion: str,
    emotions: dict[str, float] | None = None,
    limit: int = 3,
    exclude_ids: set[str] | None = None,
    deprioritize_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Generate personalized, evidence-based wellness recommendations tailored to
    the user's detected emotional profile and prior feedback history.
    """
    canon_dom = normalize_emotion(dominant_emotion)
    primary_items = _rank_candidates(
        list(RECOMMENDATION_CATALOG.get(canon_dom, RECOMMENDATION_CATALOG["neutral"])),
        exclude_ids=exclude_ids,
        deprioritize_ids=deprioritize_ids,
    )

    if not emotions:
        return primary_items[:limit]

    # Look for a strong secondary emotion (score >= 0.20 and different from primary)
    sorted_emos = sorted(
        [(normalize_emotion(k), v) for k, v in emotions.items() if normalize_emotion(k) != canon_dom],
        key=lambda x: x[1],
        reverse=True,
    )

    if sorted_emos and sorted_emos[0][1] >= 0.20:
        sec_emo = sorted_emos[0][0]
        sec_raw = list(RECOMMENDATION_CATALOG.get(sec_emo, []))
        if sec_raw:
            sec_items = _rank_candidates(
                sec_raw,
                exclude_ids=exclude_ids,
                deprioritize_ids=deprioritize_ids,
            )
            primary_count = max(1, limit - 1)
            combined = primary_items[:primary_count] + [sec_items[0]]
            return combined[:limit]

    return primary_items[:limit]
