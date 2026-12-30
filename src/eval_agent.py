import json
from pathlib import Path
from time import perf_counter

from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError

from src.agent import build_agent
from src.verification import check_citations


QUESTIONS = [
    (
        "net_income_comparison",
        "Compare CIBC's reported net income in fiscal 2024 and 2025. "
        "Calculate the absolute change and percentage change."
    ),
    (
        "revenue_comparison",
        "Compare CIBC's total revenue in fiscal 2024 and 2025. "
        "Calculate the absolute change and percentage change."
    ),
    (
        "document_research",
        "Which accounting standard prompted the restatement of certain "
        "2023 financial figures in CIBC's 2024 annual report?"
    ),
    (
        "unanswerable",
        "What was CIBC's actual audited net income in fiscal 2028?"
    )
]


def main():
    agent = build_agent()
    records = []

    for case, question in QUESTIONS:
        print(f"\nTEST CASE: {case}")
        start = perf_counter()

        try:
            result = agent.invoke(
                {"messages": [HumanMessage(content=question)]},
                config={"recursion_limit": 12}
            )
        except GraphRecursionError:
            print("Maximum graph steps reached.")
            continue

        elapsed = perf_counter() - start
        messages = result["messages"]
        answer = messages[-1].content

        tool_calls = [
            call
            for message in messages
            for call in getattr(message, "tool_calls", [])
        ]

        record = {
            "case": case,
            "question": question,
            "answer": answer,
            "tool_calls": tool_calls,
            "citation_check": check_citations(answer, messages),
            "latency_seconds": round(elapsed, 2)
        }

        records.append(record)

        print(json.dumps(record, indent=2, ensure_ascii=False))

    output = Path("data/evaluation/agent_smoke_results.json")
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"\nResults saved to {output}")


if __name__ == "__main__":
    main()
