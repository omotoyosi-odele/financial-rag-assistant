"""Experimental four-query benchmark; reference answers need source verification."""
import argparse
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision, context_recall
from langchain_community.chat_models import ChatOllama
from langchain_community.embeddings import HuggingFaceEmbeddings
from src import rag_chain, naive_rag_chain

TEST_CASES = [{'question': 'Who became the CEO of CIBC in November 2025?', 'ground_truth': 'Harry Culham became the President and CEO of CIBC on November 1, 2025, succeeding Victor Dodig.'}, {'question': "What is CIBC's primary strategic focus mentioned in the 2024 report?", 'ground_truth': "CIBC's strategic focus includes digitizing the bank, expanding the US commercial and wealth management platform, and enhancing client experience through AI and innovation."}, {'question': "What are CIBC's three strategic priorities?", 'ground_truth': "CIBC's strategic priorities are: 1. Focus on high-growth segments, 2. Digitizing the bank to enhance efficiency, and 3. Expanding the U.S. Commercial Banking and Wealth Management platform."}, {'question': 'What was the reported Net Income for CIBC in fiscal 2024?', 'ground_truth': 'CIBC reported net income of $5,948 million for the fiscal year ended October 31, 2024.'}]


def run_evaluation(variant):
    module = rag_chain if variant == "reranked" else naive_rag_chain
    retriever, answer_chain = module.get_rag_components()
    rows = []
    for case in TEST_CASES:
        question = case["question"]
        docs = retriever.invoke(question)
        answer = answer_chain.invoke({"context": module.format_docs(docs), "question": question})
        rows.append({**case, "answer": answer, "contexts": [doc.page_content for doc in docs]})
    scores = evaluate(Dataset.from_list(rows),
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
        llm=ChatOllama(model="llama3.2", temperature=0),
        embeddings=HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2"))
    print(variant, scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=["baseline", "reranked"], default="reranked")
    run_evaluation(parser.parse_args().variant)
