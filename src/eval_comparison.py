"""Paired 20-question benchmark. No model judge or fabricated accuracy scores."""
import argparse
import csv
import json
import multiprocessing as mp
import re
from pathlib import Path
from time import perf_counter

from src.agent import build_agent
from src.eval_agent import run_agent_case, save_json
from src.rag_chain import get_rag_components, format_docs
from src.verification import CITATION_PATTERN

DATASET = Path("data/evaluation/golden_dataset.json")
CONFIG = {
    "model": "qwen3:8b",
    "temperature": 0,
    "repair_enabled": True,
    "num_ctx": 8192,
    "reasoning": False,
    "index": "data/chroma_agentic",
    "retrieval_candidates": 20,
    "reranked_chunks": 5,
    "recursion_limit": 12,
    "baseline": "single-pass reranked RAG; same model and index as agent"
}


def run_baseline_case(retriever, chain, question):
    start = perf_counter()
    docs = []
    answer = ""
    status = "completed"
    error = None

    try:
        docs = retriever.invoke(question)
        answer = chain.invoke({"context": format_docs(docs), "question": question})
    except Exception as exc:
        answer = "Research failed."
        status = "error"
        error = f"{type(exc).__name__}: {exc}"

    contexts = [
        {
            "source": Path(doc.metadata["source"]).name,
            "pdf_page": doc.metadata["page"] + 1,
            "text": doc.page_content
        }
        for doc in docs
    ]
    citations = re.findall(CITATION_PATTERN, answer)
    sources = {(item["source"], str(item["pdf_page"])) for item in contexts}
    return {
        "question": question,
        "answer": answer,
        "status": status,
        "error": error,
        "contexts": contexts,
        "citation_check": (
            all(citation in sources for citation in citations) if citations else None
        ),
        "latency_seconds": round(perf_counter() - start, 2),
        "tool_calls": []
    }



def _worker_loop(connection, repair_enabled=False):
    """Keep models and retrieval resources loaded between questions."""
    try:
        retriever, chain = get_rag_components(
            model_name=CONFIG["model"], chroma_dir=CONFIG["index"]
        )
        agent = build_agent(repair_enabled=repair_enabled)
        connection.send(("ready", None))
        while True:
            command = connection.recv()
            if command is None:
                return
            variant, question = command
            if variant == "agent":
                result = run_agent_case(agent, question)
            else:
                result = run_baseline_case(retriever, chain, question)
            connection.send(("result", result))
    except (EOFError, KeyboardInterrupt):
        return
    except Exception as exc:
        connection.send(("error", f"{type(exc).__name__}: {exc}"))
    finally:
        connection.close()


class EvaluationWorker:
    """Supervise a reusable worker; terminate it if a case exceeds its deadline."""

    def __init__(self, timeout_seconds, *, repair_enabled=False):
        self.timeout_seconds = timeout_seconds
        self.repair_enabled = repair_enabled
        self.process = None
        self.connection = None

    def close(self):
        if self.process is not None:
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(5)
                if self.process.is_alive():
                    self.process.kill()
                    self.process.join(5)
            else:
                self.process.join()
            self.process.close()
            self.process = None
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def start(self):
        if self.process is not None and self.process.is_alive():
            return
        self.close()
        # Spawn avoids forking active model/tokenizer threads on macOS.
        context = mp.get_context("spawn")
        self.connection, child = context.Pipe()
        self.process = context.Process(target=_worker_loop, args=(child, self.repair_enabled))
        self.process.start()
        child.close()
        print("Loading evaluation worker...", flush=True)
        if not self.connection.poll(300):
            self.close()
            raise TimeoutError("Evaluation worker did not initialise in 300 seconds.")
        try:
            kind, payload = self.connection.recv()
        except EOFError as exc:
            self.close()
            raise RuntimeError("Evaluation worker exited during startup.") from exc
        if kind != "ready":
            self.close()
            raise RuntimeError(f"Evaluation worker could not initialise: {payload}")

    def run(self, variant, question):
        self.start()
        start = perf_counter()
        self.connection.send((variant, question))
        if self.connection.poll(self.timeout_seconds):
            try:
                kind, payload = self.connection.recv()
            except EOFError:
                kind, payload = "error", "Evaluation worker exited unexpectedly."
            if kind == "result":
                payload["case_timeout_seconds"] = self.timeout_seconds
                return payload
            status = "error"
            error = str(payload)
            answer = "Research failed."
        else:
            status = "timeout"
            error = f"Exceeded the {self.timeout_seconds:g}-second per-case deadline."
            answer = "Research stopped: evaluation timeout."
        elapsed = perf_counter() - start
        # A subsequent case starts a fresh worker; previous completed results
        # stay in the parent process and on disk.
        self.close()
        return {
            "question": question, "answer": answer, "status": status,
            "error": error, "citation_check": None, "tool_calls": [],
            "latency_seconds": round(elapsed, 2),
            "case_timeout_seconds": self.timeout_seconds,
            "partial_trace_available": False,
        }


def write_review(path, cases, records):
    lookup = {(r["id"], r["variant"]): r for r in records}
    # 20 rows; both variants' answers and unfilled manual marks.
    fields = ["id", "category", "question", "reference_answer", "reference_sources"]
    for variant in ("reranked", "agent"):
        fields += [
            f"{variant}_answer", f"{variant}_status", f"{variant}_seconds",
            f"{variant}_tool_count", f"{variant}_source_check",
            f"{variant}_correctness", f"{variant}_support", f"{variant}_notes"
        ]
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for case in cases:
            row = {
                "id": case["id"], "category": case["category"],
                "question": case["question"], "reference_answer": case["ground_truth"],
                "reference_sources": json.dumps(case["sources"], ensure_ascii=False)
            }
            for variant in ("reranked", "agent"):
                result = lookup.get((case["id"], variant))
                if not result:
                    continue
                row.update({
                    f"{variant}_answer": result["answer"],
                    f"{variant}_status": result["status"],
                    f"{variant}_seconds": result["latency_seconds"],
                    f"{variant}_tool_count": len(result["tool_calls"]),
                    f"{variant}_source_check": result["citation_check"]
                })
            writer.writerow(row)
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path,
                        default=Path("data/evaluation/paired_results.json"))
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--case-timeout", type=float, default=180,
                        help="Wall-clock seconds per case, excluding worker startup.")
    args = parser.parse_args()
    if not 0 < args.case_timeout < float("inf"):
        parser.error("--case-timeout must be positive and finite.")
    cases = json.loads(DATASET.read_text(encoding="utf-8"))
    if len(cases) != 20 or len({c["id"] for c in cases}) != 20:
        raise ValueError("Expected the 20 distinct golden-dataset questions.")

    output = args.output
    review = output.with_name(output.stem + "_review.csv")
    if output.exists():
        if not args.resume:
            raise FileExistsError(f"{output} already exists. Use --resume or a new --output.")
        run = json.loads(output.read_text(encoding="utf-8"))
        if run["config"] != CONFIG or run["dataset"] != cases:
            raise ValueError("Saved configuration or dataset differs; use a new output.")
    else:
        run = {"config": CONFIG, "dataset": cases, "records": []}

    if args.resume and review.exists():
        print("The review CSV will be regenerated from run results. Mark answers after the run completes.",
              flush=True)

    records = run["records"]
    finished = {(r["id"], r["variant"]) for r in records}
    if len(finished) != len(records):
        raise ValueError("Duplicate saved cases; inspect results before resuming.")
    if len(finished) == 2 * len(cases):
        print("All paired runs are already present.", flush=True)
        return

    worker = EvaluationWorker(
        args.case_timeout,
        repair_enabled=CONFIG["repair_enabled"]
    )
    # Preserve the original CONFIG so a saved run can resume. Record the
    # changed timeout policy separately and at the level of each new case.
    run.setdefault("evaluation_protocol_notes", []).append(
        f"Per-case timeout {args.case_timeout:g}s from record {len(records) + 1}; "
        "earlier records were run without a wall-clock limit. Timeout records "
        "have no recoverable partial tool trace."
    )
    try:
        for index, case in enumerate(cases):
            # Alternate order to reduce systematic warm-up advantage.
            variants = ("reranked", "agent") if index % 2 == 0 else ("agent", "reranked")
            for variant in variants:
                key = (case["id"], variant)
                if key in finished:
                    continue

                print(f"{len(records) + 1}/40 | {case['id']} | {variant}", flush=True)
                result = worker.run(variant, case["question"])

                record = {"id": case["id"], "category": case["category"], "variant": variant, **result}
                records.append(record)
                finished.add(key)
                save_json(output, run)
                write_review(review, cases, records)
                print(f"{record['status']} | {record['latency_seconds']:.2f}s | "
                      f"{len(record['tool_calls'])} tool call(s)", flush=True)
    finally:
        worker.close()

    print(f"Results: {output}\nManual review: {review}", flush=True)


if __name__ == "__main__":
    main()
