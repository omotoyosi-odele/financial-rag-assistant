"""Single-pass reranked RAG, also used as the controlled comparison baseline."""

from pathlib import Path
from flashrank import Ranker, RerankRequest
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

# Keep the older standalone application runnable in its legacy environment.
try:
    from langchain_huggingface import HuggingFaceEmbeddings
except ImportError:
    from langchain_community.embeddings import HuggingFaceEmbeddings

try:
    from langchain_ollama import ChatOllama
except ImportError:
    from langchain_community.chat_models import ChatOllama


CHROMA_DIR = "data/chroma_db"


def format_docs(docs):
    return "\n\n".join(
        f"[{Path(doc.metadata['source']).name}, PDF page {doc.metadata['page'] + 1}]\n"
        f"{doc.page_content}"
        for doc in docs
    )


def get_rag_components(model_name="llama3.2", chroma_dir=CHROMA_DIR):
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )
    vector_store = Chroma(
        persist_directory=chroma_dir, embedding_function=embeddings
    )
    ranker = Ranker(model_name="ms-marco-MiniLM-L-12-v2")

    def retrieve(question):
        docs = vector_store.similarity_search(question, k=20)
        if not docs:
            return []
        passages = [{"id": i, "text": doc.page_content} for i, doc in enumerate(docs)]
        ranked = ranker.rerank(RerankRequest(query=question, passages=passages))
        return [docs[item["id"]] for item in ranked[:5]]

    # Direct FlashRank avoids the version-sensitive compression-retriever
    # wrapper. The original LCEL interface is retained.
    retriever = RunnableLambda(retrieve)
    model_kwargs = {"model": model_name, "temperature": 0}
    if model_name == "qwen3:8b":
        model_kwargs.update(num_ctx=8192, reasoning=False)
    llm = ChatOllama(**model_kwargs)

    template = """You are a financial research assistant analysing CIBC's annual reports.
Use only the retrieved context for company-specific factual claims.
Distinguish fiscal years, reported versus adjusted results, and annual versus quarterly figures.
If a required fiscal year is unspecified, ask which year or clearly label both years.
If the context is insufficient or the question is outside the reports, abstain.
Use the source references provided in the context to cite factual answers.
Do not invent financial values or additional details.

Context:
{context}

Question: {question}
Answer:"""
    prompt = PromptTemplate.from_template(template)
    return retriever, prompt | llm | StrOutputParser()


def get_rag_chain():
    retriever, answer_chain = get_rag_components()
    return (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | answer_chain
    )


if __name__ == "__main__":
    print(get_rag_chain().invoke(
        "Explain the leadership transition details for the CEO role in 2025."
    ))
