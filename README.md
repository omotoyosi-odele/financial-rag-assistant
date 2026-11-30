# Financial RAG Assistant

An independent retrieval-augmented generation (RAG) project for querying CIBC's public 2024 and 2025 annual reports. It compares a vector-search baseline with two-stage retrieval using FlashRank and generates answers locally with Llama 3.2 via Ollama. This is a personal research prototype, not an official CIBC product.

## Architecture

```mermaid
flowchart TD
    A[Annual report PDFs] --> B[PDF parsing and chunking]
    B --> C[MiniLM embeddings]
    C --> D[(ChromaDB)]
    Q[User question] --> E[Vector similarity search]
    D --> E
    E --> F[Baseline: top 15 chunks]
    E --> G[Enhanced: top 20 candidates]
    G --> H[FlashRank: top 5 chunks]
    F --> I[Prompt and Llama 3.2 via Ollama]
    H --> I
    I --> J[Streamlit answer interface]
```

## Implementation

- **Ingestion:** PyPDF directory loader, recursive character splitting (1,000 characters, 200 overlap), local `all-MiniLM-L6-v2` embeddings and persistent ChromaDB.
- **Baseline:** Vector similarity retrieval of 15 chunks.
- **Enhanced retrieval:** Retrieve 20 candidates and rerank to five with `ms-marco-MiniLM-L-12-v2` using FlashRank.
- **Generation:** LangChain Expression Language and Llama 3.2 via Ollama at temperature 0.
- **Interface:** Streamlit chat interface with display history; each question is processed independently.

## Evaluation and limitations

The project includes a draft RAGAS benchmark for faithfulness, answer relevancy, context precision and context recall. The supplied benchmark contains four questions; reference answers still require verification against the reports. The evaluation script now captures the exact retrieved context used for generation, and supports both retrieval variants. No new benchmark results have been produced. Historical figures in the original project notes cannot be reproduced from the supplied files and are not presented as validated results.

The two variants use different retrieval depths and prompts, so a comparison is not an isolated ablation of reranking. Fiscal-year ambiguity, source citations, hybrid search and larger verified benchmarks are future work. Local inference does not by itself guarantee complete privacy or factual correctness.

## Setup

Use Python 3.10 and install Ollama from https://ollama.com/.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull llama3.2
```

Start Ollama if it is not already running. Download the 2024 and 2025 annual reports from CIBC's official website (https://www.cibc.com/) and place the PDFs in `data/raw/` (create the directory if necessary). Run from the repository root:

```bash
python -m src.ingest
streamlit run app.py
```

Ingestion rebuilds the local Chroma index. Model downloads and dependency installation require network access initially. The original dependency pins are retained as a starting point; installation and execution have not been retested for this portfolio snapshot.

## Experimental evaluation

```bash
python -m src.eval --variant baseline
python -m src.eval --variant reranked
```

The benchmark explicitly configures local Ollama and local embeddings as evaluation components; compatibility with the pinned RAGAS version and judge quality remain untested. Do not interpret these commands as a verified benchmark result.

## Repository structure

- `app.py` — Streamlit interface
- `src/ingest.py` — document ingestion and indexing
- `src/naive_rag_chain.py` — baseline retrieval
- `src/rag_chain.py` — FlashRank-enhanced retrieval
- `src/eval.py` — experimental evaluation

The source PDFs, generated vector database and local environment files are not distributed. Portfolio documentation and small evaluation integration fixes were prepared with AI assistance.
