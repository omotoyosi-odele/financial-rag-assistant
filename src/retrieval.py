from src.ingest_agentic import load_pages
from flashrank import Ranker, RerankRequest
from pathlib import Path
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

CHROMA_DIR = "data/chroma_agentic"


def get_vector_store():
    if not Path(CHROMA_DIR).exists():
        raise FileNotFoundError("Vector database not found.")

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    return Chroma(
        persist_directory=CHROMA_DIR,
        embedding_function=embeddings
    )


def search_reports(vector_store, query, report_year=None, k=3):
    filters = None

    if report_year is not None:
        filters = {"report_year": report_year}

    return vector_store.similarity_search(
        query,
        k=k,
        filter=filters
    )


def get_parent_pages():
    pages = load_pages()

    return {
        page.metadata["parent_id"]: page
        for page in pages
    }


def read_parent_page(parent_pages, parent_id):
    return parent_pages[parent_id]


def rerank_results(ranker, query, documents, top_n=5):
    passages = [
        {"id": i, "text": doc.page_content}
        for i, doc in enumerate(documents)
    ]

    request = RerankRequest(
        query=query,
        passages=passages
    )

    ranked = ranker.rerank(request)

    return ranked[:top_n]


if __name__ == "__main__":
    store = get_vector_store()

    query = "CIBC reported net income for fiscal year 2024 financial highlights"

    results = search_reports(
        store,
        query=query,
        report_year=2024,
        k=20
    )

    ranker = Ranker(
        model_name="ms-marco-MiniLM-L-12-v2"
    )

    reranked = rerank_results(ranker, query, results)

    for i, result in enumerate(reranked, start=1):
        original_doc = results[result["id"]]

        print(f"\nNew rank: {i}")
        print("Original rank:", result["id"] + 1)
        print("Score:", result["score"])
        print("PDF page:", original_doc.metadata["page_label"])
        print("Content:", result["text"][:300])

    parent_pages = get_parent_pages()

    best_doc = results[reranked[0]["id"]]
    parent_id = best_doc.metadata["parent_id"]

    parent = read_parent_page(parent_pages, parent_id)

    print("\nParent ID:", parent_id)
    print("Parent page length:", len(parent.page_content))
    print("Parent page content:", parent.page_content[:500])
