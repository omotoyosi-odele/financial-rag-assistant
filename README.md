# Agentic Financial Research Assistant

A local financial research prototype that answers questions over CIBC's 2024 and 2025 annual reports. It combines tool-calling language models, retrieval-augmented generation (RAG), deterministic financial calculations and source attribution. The project is independent of CIBC and is not an investment advice system.

![Financial comparison with source references and tool trace](assets/agent-comparison.webp)

## Architecture

```mermaid
flowchart TD
    A[Annual report PDFs] --> B[Page parsing, metadata and chunking]
    B --> C[MiniLM embeddings]
    C --> D[(Chroma vector index)]
    B --> P[Full source pages]
    Q[User question] --> M[Qwen3 8B agent via Ollama and LangGraph]
    M -->|Annual metric comparison| T[Parse financial highlights table]
    P --> T
    T --> N[Python calculations]
    N --> R[Render figures with source references]
    M -->|Document research| S[Vector search: 20 candidates]
    D --> S
    S --> F[FlashRank: top 5]
    F --> M
    P -->|Optional full-page retrieval| M
    M -->|Draft answer| V[Structured evidence selection and quote check]
    V -->|Valid source references| O[Answer with citations]
    V -->|Insufficient evidence| U[Abstain]
    R --> UI[Streamlit answer and research trace]
    O --> UI
    U --> UI
```

### Key design decisions

- **Agent orchestration:** LangGraph controls tool availability, routes results, and bounds iterative research. Qwen3 8B runs locally through Ollama. The agent chooses between document research and structured comparisons.
- **Retrieval:** 411 PDF pages become 2,775 overlapping chunks (1,000 characters, 200 overlap). MiniLM embeds chunks into 384-dimensional vectors. Chroma supports report-year filtering, followed by FlashRank cross-encoder reranking. Parent IDs allow recovery of the complete PDF page.
- **Numerical reliability:** Early tests with Llama 3.2 and Qwen3 showed that fluent answers and valid citations did not guarantee the correct fiscal period or financial value. The comparison tool parses the detailed annual financial highlights table, checks column alignment, selects the requested year and calculates changes in Python. It renders the result directly rather than asking the LLM to rewrite the numbers.
- **Source attribution:** For document research, the model selects evidence IDs and exact quotes in a structured response. Python verifies that the quotes occur in retrieved evidence and constructs the citations. Source membership is checked separately; this is not a complete semantic entailment verifier.
- **Report-year ambiguity:** A fiscal year mentioned in a question is not always the report's publication year. If a past report year is unavailable, document search falls back to the available corpus. Requests explicitly filtered to years beyond the corpus receive an out-of-scope tool result.

## Evaluation

One local smoke-test run on an Apple M4 with 16 GB RAM (Qwen3 8B, Python 3.10.19):

| Test | Observed outcome | Valid source references | Time |
|---|---|---|---:|
| Reported net income comparison | CAD 7,154M → 8,454M; +1,300M (+18.17%) | Yes | 9.26 s |
| Total revenue comparison | CAD 25,606M → 29,133M; +3,527M (+13.77%) | Yes | 2.67 s |
| Document research | IFRS 17 identified as the reason for restatement | Yes | 31.43 s |
| Unanswerable future-year question | Abstained rather than inventing audited 2028 figures | No citations (expected) | 4.04 s |

The actual run is saved in [agent_smoke_results.json](data/evaluation/agent_smoke_results.json). These four cases demonstrate the comparison, document-research and abstention paths.

A subsequent UI test demonstrates the report-year fallback: a question about 2023 restatements retrieves evidence from the available 2024 report and identifies IFRS 17.

![Document research answer after report-year fallback was introduced](assets/agent-document-research.webp)

## Run locally

Use Python 3.10 and install [Ollama](https://ollama.com/). Start Ollama before launching the assistant.

```bash
conda create -n financial-rag python=3.10 -y
conda activate financial-rag
pip install -r requirements.txt
ollama pull qwen3:8b
```

The dependency versions match the working local environment. Initial dependency and model downloads require network access.

Download the public annual reports from [CIBC's official website](https://www.cibc.com/) and place them in the following paths (create the directory if needed):

```text
data/raw/cibc-annualreport-24.pdf
data/raw/cibc-annualreport-25.pdf
```

From the project root:

```bash
python -m src.ingest_agentic
python -m streamlit run app_agentic.py
```

Ingestion creates `data/chroma_agentic/` and refuses to overwrite an existing index. If rebuilding after changing the source PDFs, remove or move **only** the generated agentic index after confirming the path. The source PDFs and generated databases are excluded from Git.

Run the four-case smoke test:

```bash
python -m src.eval_agent
```

## Project structure

| File | Responsibility |
|---|---|
| `app_agentic.py` | Streamlit interface, tool trace and source-reference status |
| `src/agent.py` | LangGraph orchestration and Qwen3 model |
| `src/ingest_agentic.py` | PDF loading, metadata, chunking and indexing |
| `src/retrieval.py` | Vector search, reranking and parent-page recovery |
| `src/research_tools.py` | Research and comparison tool definitions |
| `src/financial_facts.py` | Deterministic financial table extraction |
| `src/calculations.py` | Absolute and percentage change tools |
| `src/verification.py` | Evidence selection, quote matching and citation checks |
| `src/eval_agent.py` | Smoke-test runner |

### Original RAG baseline

The original vector-search and FlashRank-enhanced RAG pipelines remain in `src/naive_rag_chain.py` and `src/rag_chain.py`, with `src/ingest.py` and `app.py`. They use a separate Chroma index and legacy dependencies. To explore them, use a separate Python 3.10 environment with `requirements-legacy.txt` and Ollama's `llama3.2` model. The original experimental evaluation and draft 20-question reference dataset are retained in `src/eval.py` and `data/evaluation/golden_dataset.json`.

## Scope and extensions

The current corpus is CIBC's 2024 and 2025 annual reports; the deterministic comparison tool supports consolidated annual monetary metrics in their detailed financial highlights tables. Each question is processed independently. Potential extensions include broader report formats, multi-company research, multi-turn context and claim-level evidence verification.

The implementation and portfolio documentation were developed with AI-assisted debugging and review.
