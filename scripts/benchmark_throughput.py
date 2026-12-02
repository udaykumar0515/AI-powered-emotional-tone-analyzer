"""
benchmark_throughput.py – Measure 500-entry end-to-end NLP + DistilBERT + recommendation throughput.

Target performance: process >= 500 journal entries in under 120 seconds.
"""

import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.services.nlp import analyse_many
from backend.services.emotion import get_emotion_classifier
from backend.services.recommendation import generate_recommendations

_SAMPLE_CORPUS = [
    "I feel overwhelmed by the upcoming deadline and worried we might slip.",
    "Had an energizing brainstorm with the design team today, really proud of our progress!",
    "The repeated scope changes in this sprint are getting very frustrating.",
    "Everything went smoothly during the review; feeling steady and focused.",
    "Unexpected client feedback arrived this morning—need time to process the changes.",
    "Missing family while working late this week; feeling quite drained and down.",
    "Celebrated a major production launch with colleagues and felt deeply appreciated.",
    "Steady day clearing routine tickets and organizing sprint tasks.",
]


def run_benchmark(num_entries: int = 500, batch_size: int = 32, save_report: bool = True) -> dict:
    """Run a 500-entry throughput benchmark and return structured timing metrics."""
    texts = [_SAMPLE_CORPUS[i % len(_SAMPLE_CORPUS)] + f" (Entry #{i + 1})" for i in range(num_entries)]

    # Warm up model once (outside cold-start weight loading or measured separately)
    t_load_start = time.perf_counter()
    clf = get_emotion_classifier()
    model_load_sec = round(time.perf_counter() - t_load_start, 3)

    t0 = time.perf_counter()

    t_vader_0 = time.perf_counter()
    vader_results = analyse_many(texts)
    vader_sec = round(time.perf_counter() - t_vader_0, 3)

    t_emo_0 = time.perf_counter()
    emo_results = clf.classify_many([v["original_text"] for v in vader_results], batch_size=batch_size)
    emotion_sec = round(time.perf_counter() - t_emo_0, 3)

    t_rec_0 = time.perf_counter()
    recs = [
        generate_recommendations(
            dominant_emotion=e["dominant_emotion"],
            emotions=e["emotions"],
            limit=3,
        )
        for e in emo_results
    ]
    rec_sec = round(time.perf_counter() - t_rec_0, 3)

    total_sec = round(time.perf_counter() - t0, 3)
    target_sec = 120.0

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "device": str(clf.device),
        },
        "num_entries": num_entries,
        "batch_size": batch_size,
        "model_load_seconds": model_load_sec,
        "pipeline_breakdown_seconds": {
            "nlp_preprocessing_and_vader": vader_sec,
            "distilbert_emotion_inference": emotion_sec,
            "recommendation_generation": rec_sec,
        },
        "total_processing_seconds": total_sec,
        "entries_per_second": round(num_entries / total_sec, 2) if total_sec > 0 else 0.0,
        "target_seconds": target_sec,
        "target_met": total_sec < target_sec,
        "recommendations_generated": sum(len(r) for r in recs),
    }

    if save_report:
        out_path = Path("docs") / "benchmark_results.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return summary


if __name__ == "__main__":
    report = run_benchmark()
    print(json.dumps(report, indent=2))
