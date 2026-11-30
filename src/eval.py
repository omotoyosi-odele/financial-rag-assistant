"""Evaluate 16 answerable benchmark questions; inspect four diagnostic cases separately."""
import argparse
import json
from pathlib import Path
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision, context_recall
from langchain_community.chat_models import ChatOllama
from langchain_community.embeddings import HuggingFaceEmbeddings
from src import rag_chain, naive_rag_chain

DATASET_PATH = Path(__file__).resolve().parents[1] / "data/evaluation/golden_dataset.json"


def run_evaluation(variant):
    test_cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    module = rag_chain if variant == "reranked" else naive_rag_chain
    retriever, answer_chain = module.get_rag_components()
    rows = []
    diagnostics = []
    for case in test_cases:
        question = case["question"]
        docs = retriever.invoke(question)
        answer = answer_chain.invoke({"context": module.format_docs(docs), "question": question})
        row = {"question": question, "ground_truth": case["ground_truth"], "answer": answer, "contexts": [doc.page_content for doc in docs]}
        if case["category"] in {"temporal_ambiguity", "unanswerable"}:
            diagnostics.append({"id": case["id"], **row})
        else:
            rows.append(row)
    print("Diagnostic cases (manual review):", json.dumps(diagnostics, ensure_ascii=False, indent=2))
    scores = evaluate(Dataset.from_list(rows),
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
        llm=ChatOllama(model="llama3.2", temperature=0),
        embeddings=HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2"))
    print(variant, scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=["baseline", "reranked"], default="reranked")
    run_evaluation(parser.parse_args().variant)
