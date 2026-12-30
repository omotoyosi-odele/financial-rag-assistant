"""Replay saved verification attempts without contacting Ollama."""
import json
from pathlib import Path

from langchain_core.messages import AIMessage, ToolMessage

from src.verification import EvidenceSelection, validate_and_render


def replay(data):
    results = []
    for record in data["records"]:
        # Calculator calls are reconstructed so their operands remain checked.
        messages = [AIMessage(content="", tool_calls=record.get("tool_calls", []))]
        messages.extend(
            ToolMessage(
                name=result["name"], tool_call_id=result["tool_call_id"],
                status=result.get("status", "success"), content=result["content"],
            )
            for result in record.get("tool_results", [])
        )
        attempts = []
        first_accepted = None
        for trace in record.get("verification_trace", []):
            for attempt in trace.get("attempts", []):
                selection = EvidenceSelection(references=attempt["references"])
                new_answer, new_reason = validate_and_render(
                    attempt["answer"], selection, messages
                )
                attempts.append({
                    "stage": attempt["stage"], "previous_reason": attempt["reason"],
                    "replay_reason": new_reason, "replay_answer": new_answer,
                })
                if new_answer is not None and first_accepted is None:
                    first_accepted = new_answer
        results.append({
            "id": record["id"], "question": record["question"],
            "reference_answer": record["reference_answer"],
            "original_status": record["status"],
            "replay_status": "accepted" if first_accepted else "rejected",
            "replay_answer": first_accepted, "attempts": attempts,
        })
    return results


def main():
    source = Path("data/evaluation/targeted_repair_results.json")
    destination = source.with_name("year_context_replay_results.json")
    results = replay(json.loads(source.read_text(encoding="utf-8")))
    for result in results:
        print(result["id"], result["replay_status"])
        for attempt in result["attempts"]:
            print(f"  {attempt['stage']}: {attempt['previous_reason']} -> {attempt['replay_reason']}")
        if result["replay_answer"]:
            print(result["replay_answer"])
    accepted = sum(r["replay_status"] == "accepted" for r in results)
    print(f"Offline acceptance: {accepted}/{len(results)} (not a fresh agent run)")
    destination.write_text(json.dumps({
        "method": "Offline replay of existing saved answers and references",
        "records": results,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved:", destination)


if __name__ == "__main__":
    main()
