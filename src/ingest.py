import os
import shutil
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

# Define the relative paths
DATA_DIR = "data/raw"
CHROMA_DIR = "data/chroma_db"

def main():
    print("Loading PDFs from directory...")
    
    # 1. Load all PDFs from the raw data folder
    loader = PyPDFDirectoryLoader(DATA_DIR)
    documents = loader.load()
    
    if not documents:
        print("No PDFs found. Please ensure the CIBC Annual Reports are in data/raw/")
        return
        
    # Rebuild the generated index only after confirming PDFs exist.
    if os.path.exists(CHROMA_DIR):
        shutil.rmtree(CHROMA_DIR)

    print(f"Loaded {len(documents)} pages. Chunking text...")

    # 2. Split the text into manageable overlapping chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len
    )
    chunks = text_splitter.split_documents(documents)
    
    print(f"Split documents into {len(chunks)} chunks.")
    print("Downloading open-source embedding model (this may take a minute on the first run)...")

    # 3. Embed the chunks using a fast, local HuggingFace model
    # "all-MiniLM-L6-v2" is a highly efficient model perfect for semantic search
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    print("Generating embeddings and saving locally to ChromaDB...")
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=CHROMA_DIR
    )
    
    print(f"Success! Vector database saved to {CHROMA_DIR}")

if __name__ == "__main__":
    main()