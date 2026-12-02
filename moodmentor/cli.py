"""
cli.py – Command-line interface for MoodMentor.

Provides fresh-device commands for analyzing text/corpus files, exporting reports,
initializing the database, checking system info, and launching the web platform.
"""

import argparse
import csv
import io
import json
import subprocess
import sys
import time
from pathlib import Path

from moodmentor import __version__


def _run_analysis(texts: list[str]) -> list[dict]:
    """Run VADER baseline, DistilBERT classifier, and recommendations on texts."""
    from backend.services.nlp import analyse_many
    from backend.services.emotion import get_emotion_classifier
    from backend.services.recommendation import generate_recommendations

    clf = get_emotion_classifier()
    vader_results = analyse_many(texts)
    emo_results = clf.classify_many([v["original_text"] for v in vader_results])

    combined: list[dict] = []
    for v_res, e_res in zip(vader_results, emo_results):
        merged = {**v_res, **e_res}
        merged["recommendations"] = generate_recommendations(
            dominant_emotion=merged["dominant_emotion"],
            emotions=merged["emotions"],
            limit=3,
        )
        combined.append(merged)
    return combined


def _export_results(results: list[dict], output_path: Path) -> None:
    """Write analysis results to JSON or CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    suffix = output_path.suffix.lower()

    if suffix == ".csv":
        fieldnames = [
            "original_text",
            "sentiment_label",
            "compound_score",
            "dominant_emotion",
            "top_confidence",
            "crisis_flag",
            "top_recommendation",
        ]
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            emos = r.get("emotions", {})
            top_conf = max(emos.values()) if emos else 0.0
            recs = r.get("recommendations", [])
            top_rec = recs[0]["title"] if recs else ""
            writer.writerow(
                {
                    "original_text": r.get("original_text", ""),
                    "sentiment_label": r.get("sentiment_label", ""),
                    "compound_score": r.get("compound_score", 0.0),
                    "dominant_emotion": r.get("dominant_emotion", ""),
                    "top_confidence": round(top_conf, 4),
                    "crisis_flag": r.get("crisis_flag", False),
                    "top_recommendation": top_rec,
                }
            )
        output_path.write_text(buf.getvalue(), encoding="utf-8")
    else:
        output_path.write_text(json.dumps(results, indent=2), encoding="utf-8")


def cmd_analyze(args: argparse.Namespace) -> int:
    texts: list[str] = []
    if args.text:
        texts = [args.text]
    elif args.file:
        fp = Path(args.file)
        if not fp.exists():
            print(f"Error: File not found: {fp}", file=sys.stderr)
            return 1
        raw = fp.read_text(encoding="utf-8", errors="replace")
        if fp.suffix.lower() == ".csv":
            reader = csv.DictReader(io.StringIO(raw))
            headers = reader.fieldnames or []
            col = args.column or (headers[0] if headers else "")
            if not col or col not in headers:
                print(f"Error: Column '{col}' not found in CSV.", file=sys.stderr)
                return 1
            for row in reader:
                val = (row.get(col) or "").strip()
                if val:
                    texts.append(val)
        else:
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
            texts = lines if len(lines) > 1 else ([raw.strip()] if raw.strip() else [])
    else:
        print("Error: Provide --text or --file.", file=sys.stderr)
        return 1

    if not texts:
        print("Error: No non-empty text entries found to analyze.", file=sys.stderr)
        return 1

    t0 = time.perf_counter()
    results = _run_analysis(texts)
    elapsed = time.perf_counter() - t0

    if args.output:
        out_path = Path(args.output)
        _export_results(results, out_path)
        print(f"Processed {len(results)} entry/entries in {elapsed:.2f}s -> saved to {out_path}")
    else:
        print(json.dumps(results, indent=2))
    return 0


def cmd_init_db(_args: argparse.Namespace) -> int:
    from backend.database import init_db, check_connection, ACTIVE_DB_BACKEND

    if not check_connection():
        print("Error: Unable to connect to configured database.", file=sys.stderr)
        return 1
    init_db()
    print(f"Database initialized successfully (backend={ACTIVE_DB_BACKEND}).")
    return 0


def cmd_info(_args: argparse.Namespace) -> int:
    from backend.database import check_connection, ACTIVE_DB_BACKEND
    from backend.services.emotion import MODEL_DIR

    info = {
        "package": "moodmentor",
        "version": __version__,
        "database_backend": ACTIVE_DB_BACKEND,
        "database_connected": check_connection(),
        "model_checkpoint_exists": MODEL_DIR.exists(),
        "model_checkpoint_path": str(MODEL_DIR),
    }
    print(json.dumps(info, indent=2))
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from backend.database import init_db

    init_db()
    procs: list[subprocess.Popen] = []
    try:
        if not args.frontend_only:
            procs.append(
                subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", args.host, "--port", str(args.api_port)]
                )
            )
        if not args.backend_only:
            procs.append(
                subprocess.Popen(
                    [sys.executable, "-m", "streamlit", "run", "frontend/app.py", "--server.port", str(args.ui_port)]
                )
            )
        for p in procs:
            p.wait()
    except KeyboardInterrupt:
        for p in procs:
            p.terminate()
    return 0


def cmd_benchmark(args: argparse.Namespace) -> int:
    from scripts.benchmark_throughput import run_benchmark

    report = run_benchmark(
        num_entries=args.entries,
        batch_size=args.batch_size,
        save_report=not args.no_save,
    )
    print(json.dumps(report, indent=2))
    return 0 if report["target_met"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="moodmentor",
        description="MoodMentor CLI – Emotional Tone Analyzer & Wellness Platform",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="Analyze text or a .txt/.csv corpus")
    p_analyze.add_argument("--text", "-t", type=str, help="Single text string to analyze")
    p_analyze.add_argument("--file", "-f", type=str, help="Path to .txt or .csv file")
    p_analyze.add_argument("--column", "-c", type=str, default="", help="CSV text column name")
    p_analyze.add_argument("--output", "-o", type=str, default="", help="Export path (.json or .csv)")
    p_analyze.set_defaults(func=cmd_analyze)

    p_init = sub.add_parser("init-db", help="Create database tables")
    p_init.set_defaults(func=cmd_init_db)

    p_info = sub.add_parser("info", help="Show system, database, and model readiness")
    p_info.set_defaults(func=cmd_info)

    p_serve = sub.add_parser("serve", help="Start FastAPI backend and Streamlit frontend")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--api-port", type=int, default=8000)
    p_serve.add_argument("--ui-port", type=int, default=8501)
    p_serve.add_argument("--backend-only", action="store_true")
    p_serve.add_argument("--frontend-only", action="store_true")
    p_serve.set_defaults(func=cmd_serve)

    p_bench = sub.add_parser("benchmark", help="Run 500-entry performance throughput benchmark")
    p_bench.add_argument("--entries", type=int, default=500, help="Number of journal entries")
    p_bench.add_argument("--batch-size", type=int, default=32, help="Transformer batch size")
    p_bench.add_argument("--no-save", action="store_true", help="Do not write docs/benchmark_results.json")
    p_bench.set_defaults(func=cmd_benchmark)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
