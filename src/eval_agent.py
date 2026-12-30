"""Small smoke test; record failures and partial traces instead of skipping them."""
import json
from pathlib import Path
from time import perf_counter

from langchain_core.messages import HumanMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from src.agent import build_agent
from src.agent_policy import ABSTENTION, CLARIFICATION_ANSWER
from src.verification import check_citations


QUESTIONS = [
    ("net_income_comparison",
     "Compare CIBC's reported net income in fiscal 2024 and 2025. "
     "Calculate the absolute change and percentage change."),
    ("revenue_comparison",
     "Compare CIBC's total revenue in fiscal 2024 and 2025. "
     "Calculate the absolute change and percentage change."),
    ("document_research",
     "Which accounting standard prompted the restatement of certain "
     "2023 financial figures in CIBC's 2024 annual report?"),
    ("unanswerable", "What was CIBC's actual audited net income in fiscal 2028?")
]


def run_agent_case(agent, question):
    messages = [HumanMessage(content=question)]
    start = perf_counter()
    error = None
    status = "completed"
    answer = ""

    try:
        # Streaming state values retains the most recent complete tool trace
        # if graph execution exceeds its step limit.
        for state in agent.stream(
            {"messages": messages},
            config={"recursion_limit": 12},
            stream_mode="values"
        ):
            messages = state["messages"]

        answer = messages[-1].content
        if not isinstance(answer, str):
            raise TypeError("Expected a text answer.")
        if answer == ABSTENTION:
            status = "abstained"
        elif answer == CLARIFICATION_ANSWER:
            status = "clarification"

    except GraphRecursionError as exc:
        status = "step_limit"
        answer = "Research stopped: maximum graph steps reached."
        error = str(exc)
    except Exception as exc:
        status = "error"
        answer = "Research failed."
        error = f"{type(exc).__name__}: {exc}"

    elapsed = perf_counter() - start
    return {
        "question": question,
        "answer": answer,
        "status": status,
        "error": error,
        "tool_calls": [
            call for message in messages
            for call in getattr(message, "tool_calls", [])
        ],
        "tool_results": [
            {
                "name": message.name,
                "tool_call_id": message.tool_call_id,
                "status": getattr(message, "status", None),
                "content": message.content
            }
            for message in messages if isinstance(message, ToolMessage)
        ],
        "citation_check": (
            check_citations(answer, messages) if status == "completed" else None
        ),
        "verification_trace": [
            message.additional_kwargs["verification_trace"]
            for message in messages
            if "verification_trace" in getattr(message, "additional_kwargs", {})
        ],
        "latency_seconds": round(elapsed, 2)
    }


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def main():
    agent = build_agent()
    records = []
    # Keep the historical four-case run intact.
    output = Path("data/evaluation/agent_smoke_results_latest.json")
    for case, question in QUESTIONS:
        print(f"\nTEST CASE: {case}", flush=True)
        record = {"case": case, **run_agent_case(agent, question)}
        records.append(record)
        save_json(output, records)
        print(json.dumps({k: v for k, v in record.items() if k != "tool_results"},
                         indent=2, ensure_ascii=False), flush=True)
    print(f"\nResults saved to {output}")


if __name__ == "__main__":
    main()
