"""Run the frozen ten-question holdout with the deployed repair pathway enabled.

This runner reuses the same baseline, agent, timeout and review writer as the
paired evaluator; only the question set and result paths differ.
"""
import argparse
import hashlib
import json
from pathlib import Path

from src.eval_agent import save_json
from src.eval_comparison import CONFIG, EvaluationWorker, write_review

DATASET = Path("data/evaluation/holdout_dataset.json")
FROZEN_SHA256 = "4e90c78f2533af80451d8e492f4dd074f580af3e6bd49f1636b215a8ed08948e"
OUTPUT = Path("data/evaluation/holdout_results.json")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--case-timeout", type=float, default=180.0)
    args = parser.parse_args()
    if not 0 < args.case_timeout < float("inf"):
        parser.error("--case-timeout must be positive and finite.")

    raw = DATASET.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FROZEN_SHA256:
        raise ValueError("Frozen holdout dataset has changed; do not run.")
    cases = json.loads(raw)
    if len(cases) != 10 or len({c["id"] for c in cases}) != 10:
        raise ValueError("Expected ten distinct holdout questions.")

    config = {
        **CONFIG, "repair_enabled": True,
        "dataset_sha256": FROZEN_SHA256, "case_timeout_seconds": args.case_timeout,
        "evaluation": "frozen question holdout",
    }
    review = OUTPUT.with_name(OUTPUT.stem + "_review.csv")
    if OUTPUT.exists():
        if not args.resume:
            raise FileExistsError(f"{OUTPUT} exists. Use --resume.")
        run = json.loads(OUTPUT.read_text(encoding="utf-8"))
        if run["config"] != config or run["dataset"] != cases:
            raise ValueError("Saved configuration or questions differ.")
    else:
        run = {"config": config, "dataset": cases, "records": []}

    records = run["records"]
    finished = {(r["id"], r["variant"]) for r in records}
    if len(finished) != len(records):
        raise ValueError("Duplicate saved cases.")
    if len(finished) == 2 * len(cases):
        print("All holdout runs are already present.", flush=True)
        return

    worker = EvaluationWorker(args.case_timeout, repair_enabled=True)
    try:
        for index, case in enumerate(cases):
            variants = ("reranked", "agent") if index % 2 == 0 else ("agent", "reranked")
            for variant in variants:
                key = (case["id"], variant)
                if key in finished:
                    continue
                print(f"\n{len(records)+1}/{2*len(cases)} | {case['id']} | {variant}",
                      flush=True)
                result = worker.run(variant, case["question"])
                records.append({"id": case["id"], "category": case["category"],
                                "variant": variant, **result})
                finished.add(key)
                save_json(OUTPUT, run)
                write_review(review, cases, records)
                print(f"{result['status']} | {result['latency_seconds']:.2f}s | "
                      f"{len(result['tool_calls'])} tool call(s)", flush=True)
    finally:
        worker.close()
    print(f"Results: {OUTPUT}\nManual review: {review}", flush=True)


if __name__ == "__main__":
    main()
