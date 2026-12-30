import json
import re
from langchain_core.messages import ToolMessage
from pydantic import BaseModel


class EvidenceReference(BaseModel):
    evidence_id: int
    quote: str


class EvidenceSelection(BaseModel):
    references: list[EvidenceReference]


def collect_evidence(messages):
    evidence = []

    for message in messages:
        if isinstance(message, ToolMessage):
            if message.name in [
                "search_annual_reports", "read_source_page"
            ]:
                try:
                    items = json.loads(message.content)
                except (json.JSONDecodeError, TypeError):
                    continue

                if isinstance(items, dict):
                    items = [items]

                evidence.extend(items)

    return evidence


def collect_source_references(messages):
    sources = set()

    for message in messages:
        if not isinstance(message, ToolMessage):
            continue

        if message.name not in [
            "search_annual_reports",
            "read_source_page",
            "compare_annual_financial_metrics"
        ]:
            continue

        try:
            evidence = json.loads(message.content)
        except (json.JSONDecodeError, TypeError):
            continue

        if message.name == "compare_annual_financial_metrics":
            evidence = [
                evidence.get("old"),
                evidence.get("new")
            ]

        elif isinstance(evidence, dict):
            evidence = [evidence]

        for item in evidence:
            if isinstance(item, dict):
                if "source" in item and "pdf_page" in item:
                    sources.add(
                        (item["source"], str(item["pdf_page"]))
                    )

    return sources


def check_citations(answer, messages):
    sources = collect_source_references(messages)

    pattern = r"\[([^,\[\]]+), PDF page (\d+)\]"
    citations = re.findall(pattern, answer)

    return bool(citations) and all(
        citation in sources for citation in citations
    )


def select_evidence(model, answer, messages):
    evidence = collect_evidence(messages)

    candidates = [
        {"evidence_id": i, **item}
        for i, item in enumerate(evidence, start=1)
    ]

    selector = model.with_structured_output(
        EvidenceSelection,
        method="json_schema"
    )

    prompt = (
        "Select only evidence that directly supports the answer. "
        "For each reference, copy an exact supporting quote from its text. "
        "Return no references if the answer is unsupported.\n\n"
        f"Answer: {answer}\n\n"
        f"Evidence: {json.dumps(candidates, ensure_ascii=False)}"
    )

    return selector.invoke(prompt)


def render_cited_answer(answer, selection, messages):
    evidence = collect_evidence(messages)
    citations = []

    for reference in selection.references:
        index = reference.evidence_id - 1

        if not 0 <= index < len(evidence):
            continue

        item = evidence[index]

        quote = " ".join(reference.quote.split())
        source_text = " ".join(item["text"].split())

        if not quote or quote not in source_text:
            print("Rejected evidence:", reference.evidence_id)
            continue

        citation = (
            f"[{item['source']}, PDF page {item['pdf_page']}]"
        )

        if citation not in citations:
            citations.append(citation)

    if not citations:
        return None

    return answer + "\n\nSources: " + " ".join(citations)
