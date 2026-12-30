from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from pathlib import Path
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

DATA_DIR = "data/raw"
CHROMA_DIR = "data/chroma_agentic"

REPORT_YEARS = {
    "cibc-annualreport-24.pdf": 2024,
    "cibc-annualreport-25.pdf": 2025
}


def load_pages():
    loader = PyPDFDirectoryLoader(DATA_DIR)
    pages = loader.load()

    if not pages:
        raise ValueError("No PDF documents found.")

    for page in pages:
        filename = Path(page.metadata["source"]).name

        page.metadata["report_year"] = REPORT_YEARS[filename]
        page.metadata["parent_id"] = f"{filename}:{page.metadata['page']}"

    return pages


def split_pages(pages):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len
    )

    return splitter.split_documents(pages)

def index_chunks(chunks):
    if Path(CHROMA_DIR).exists():
        raise FileExistsError("Agentic vector database already exists.")

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=CHROMA_DIR
    )

    return vector_store

def main():
    pages = load_pages()
    chunks = split_pages(pages)

    print("Number of pages:", len(pages))
    print("Number of chunks:", len(chunks))
    print("Sample metadata:", chunks[0].metadata)

    vector_store = index_chunks(chunks)
    print("Vector database created successfully.")

if __name__ == "__main__":
    main()
