"""Test bounded answer repair on six previously missed, evidence-rich cases."""
import json
from pathlib import Path

from src.eval_agent import save_json
from src.eval_comparison import CONFIG, EvaluationWorker

TARGETS = ("Q004", "Q005", "Q006", "Q007", "Q008", "Q014")
OUTPUT = Path("data/evaluation/targeted_repair_results.json")


def main():
    dataset = json.loads(Path("data/evaluation/golden_dataset.json").read_text())
    cases = {case["id"]: case for case in dataset}
    run = {
        "config": {**CONFIG, "repair_enabled": True, "case_timeout_seconds": 180},
        "targets": list(TARGETS),
        "records": []
    }
    if OUTPUT.exists():
        run = json.loads(OUTPUT.read_text())
        if run.get("targets") != list(TARGETS) or run.get("config", {}).get("repair_enabled") is not True:
            raise ValueError("Existing targeted results have a different configuration.")
    completed = {row["id"] for row in run["records"]}
    worker = EvaluationWorker(180, repair_enabled=True)
    try:
        for qid in TARGETS:
            if qid in completed:
                continue
            case = cases[qid]
            print(f"\n{len(run['records'])+1}/{len(TARGETS)} | {qid} | repair experiment",
                  flush=True)
            result = worker.run("agent", case["question"])
            run["records"].append({"id": qid, "reference_answer": case["ground_truth"], **result})
            save_json(OUTPUT, run)
            print(f"{result['status']} | {result['latency_seconds']}s\n{result['answer']}", flush=True)
            for trace in result.get("verification_trace", []):
                for attempt in trace["attempts"]:
                    print(f"  {attempt['stage']}: {attempt['reason']}", flush=True)
    finally:
        worker.close()
    print(f"\nTargeted results: {OUTPUT}", flush=True)


if __name__ == "__main__":
    main()
