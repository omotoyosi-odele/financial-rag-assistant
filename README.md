# Agentic Financial Research Assistant

A local AI research assistant for CIBC's 2024 and 2025 annual reports. It combines tool-calling LLMs, reranked retrieval, deterministic financial calculations and evidence verification. Built with Python, LangGraph, LangChain, Chroma, FlashRank, Qwen3 8B and Streamlit.

![Financial comparison with source references and tool trace](assets/agent-comparison.webp)

## Architecture

```mermaid
flowchart TD
    A[Annual report PDFs] --> B[Page parsing and metadata enrichment]
    B --> C[Overlapping chunks and MiniLM embeddings]
    C --> D[(Chroma vector index)]
    B --> P[Full PDF pages]
    Q[User question] --> M[Qwen3 8B via LangGraph and Ollama]
    M -->|Supported monetary comparison| T[Extract annual financial highlights]
    P --> T
    T -->|Valid values and periods| N[Python calculations and cited rendering]
    T -->|Unsupported metric or tool error| M
    M -->|Document search| S[Vector retrieval: top 20]
    D --> S
    S --> F[FlashRank reranking: top 5]
    F --> M
    M -->|Read source page| P
    P --> M
    M -->|Draft answer| V[Select exact evidence quotes]
    V --> H[Validate quote, numbers and fiscal-year context]
    H -->|Accepted| O[Render citations]
    H -->|Rejected| R[One bounded rewrite and recheck]
    R -->|Accepted| O
    R -->|Rejected| U[Abstain]
    M -->|Missing fiscal year| L[Ask for clarification]
    N --> UI[Streamlit answer and tool trace]
    O --> UI
    U --> UI
    L --> UI
```

### Engineering decisions

- **Agent routing:** The model selects research or structured comparison tools. Failed comparison calls return control to the agent instead of terminating the answer. LangGraph bounds the research loop.
- **Retrieval:** 411 PDF pages produce 2,775 overlapping chunks (1,000 characters, 200 overlap). MiniLM generates 384-dimensional embeddings. Chroma supports report-year filters; FlashRank reranks 20 candidates to five. Parent IDs allow full-page recovery. Fiscal periods and report publication years are treated separately.
- **Financial calculations:** The comparison tool parses annual financial highlights, aligns values with fiscal-year columns, and computes absolute and percentage changes in Python. It renders figures directly to avoid LLM transcription or arithmetic errors.
- **Evidence verification:** A structured selector identifies exact quotations. Python checks minimum quote length, quote membership, numerical support and source references. For single-year monetary answers, explicit annual headings or aligned table columns can establish the fiscal period without weakening amount checks. If the first draft fails, the Streamlit agent attempts one evidence-grounded rewrite and applies the same checks again.

## Evaluation

Both the single-pass reranked baseline and the initial agent were evaluated on the same 20 questions using Qwen3 8B, the same corpus, vector index and top-20-to-5 retrieval configuration. All 40 outcomes were reviewed against reference answers and source evidence.

| Initial paired benchmark | Reranked RAG | Agentic RAG |
|---|---:|---:|
| Fully correct outcomes (including appropriate abstentions) | 8/20 | 5/20 |
| Partially correct | 3/20 | 0/20 |
| Rubric points (out of 40) | 19 | 10 |
| Median recorded latency | 20.16 s | 50.39 s |

The structured comparison tool correctly calculated revenue growth of **CAD 3,527 million (+13.77%)**, where the baseline confused an FX contribution with total growth. However, the initial agent abstained on several answerable questions. This motivated a targeted verifier experiment.

### Targeted improvement

Six evidence-rich misses were investigated with a bounded repair step. One of the six was accepted. Analysis of saved drafts showed that fiscal-year numbers were being rejected even when a surrounding annual heading or table column established the correct year. An offline replay of the same saved drafts and evidence after the context fix accepted **5/6**, recovering four correct financial answers. This is a verifier regression experiment, not a new full-agent benchmark.

A subsequent live Streamlit run correctly returned the 2024 reported net income of CAD 7,154 million with its source.

![Live document research after fiscal-year context validation](assets/agent-verified-research.webp)

See [evaluation methodology and manual grading](data/evaluation/EVALUATION.md), [question set](data/evaluation/golden_dataset.json), [paired run](data/evaluation/paired_results.json), [grades](data/evaluation/paired_evaluation_grades.json), [targeted experiment](data/evaluation/targeted_repair_results.json) and [offline replay](data/evaluation/year_context_replay_results.json).

## Run locally

Use Python 3.10 and install [Ollama](https://ollama.com/). Start Ollama before launching the application.

```bash
conda create -n financial-rag python=3.10 -y
conda activate financial-rag
pip install -r requirements.txt
ollama pull qwen3:8b
```

Download the public [2024 annual report](https://www.cibc.com/content/dam/cibc-public-assets/about-cibc/investor-relations/pdfs/quarterly-results/2024/ar-24-en.pdf) and [2025 annual report](https://www.cibc.com/content/dam/cibc-public-assets/about-cibc/investor-relations/pdfs/quarterly-results/2025/ar-25-en.pdf). Place them in these paths:

```text
data/raw/cibc-annualreport-24.pdf
data/raw/cibc-annualreport-25.pdf
```

From the project root:

```bash
python -m src.ingest_agentic
python -m streamlit run app_agentic.py
```

Ingestion creates `data/chroma_agentic/` and refuses to overwrite an existing index. Skip ingestion if the agentic index already exists and matches the source files and embedding model. PDFs, vector databases and environment files are excluded from Git.

### Example questions

- Compare CIBC's reported net income in fiscal 2024 and 2025.
- How did total revenue change between 2024 and 2025?
- What was CIBC's reported net income in fiscal 2024, in Canadian dollars millions?

### Tests and evaluation

```bash
python -m unittest discover -s tests -v
python -m src.eval_replay
```

The replay reads the historical targeted results and does not call Ollama. To run a new paired benchmark without overwriting the saved one:

```bash
python -m src.eval_comparison --output data/evaluation/paired_rerun.json
```

The paired evaluator uses the current verification code with bounded repair disabled by default; the Streamlit application enables repair. New runs may differ from the historical results.

## Project structure

| Component | Responsibility |
|---|---|
| `app_agentic.py` | Streamlit interface and execution trace |
| `src/agent.py` | LangGraph orchestration and model tool calling |
| `src/ingest_agentic.py` | PDF ingestion, metadata and vector indexing |
| `src/retrieval.py` | Retrieval, reranking and parent-page recovery |
| `src/research_tools.py` | Search, full-page and comparison tools |
| `src/financial_facts.py` | Annual financial table extraction |
| `src/calculations.py` | Numerical change calculations |
| `src/verification.py` | Evidence selection, validation and bounded repair |
| `src/evidence_checks.py`, `src/year_context.py` | Deterministic evidence safeguards |
| `src/eval_*.py` | Smoke, paired, targeted and replay evaluation |
| `tests/` | Regression tests for routing and evidence validation |

The original naive and reranked RAG implementations remain in `src/naive_rag_chain.py` and `src/rag_chain.py`. Their standalone interface uses the legacy index and Llama 3.2; `requirements-legacy.txt` preserves the separate environment.

## Scope

This is an independent research prototype for two public CIBC annual reports. The deterministic comparison tool supports annual consolidated monetary metrics. Citation verification checks evidence presence and numeric support rather than proving general semantic entailment. Broader document formats, multi-company research and richer conversational context are natural extensions.
