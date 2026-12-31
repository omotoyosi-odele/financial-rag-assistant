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

The two retrieval systems were evaluated in three paired experiments using the same local Qwen3 8B model, index, corpus and 20-to-5 reranking configuration. The results cover **30 distinct questions and 100 recorded benchmark responses**, including repeat runs on the original question set.

The rubric awards 2 points for a complete correct answer or appropriate abstention/clarification, 1 for a partial answer and 0 for a materially wrong answer, missed question or execution failure. Grades are AI-assisted assessments against reference answers and report evidence, rather than independently validated human ratings.

| Evaluation | Reranked RAG | Agentic RAG |
|---|---:|---:|
| Initial benchmark (20 questions) | 19/40 (47.5%) | 10/40 (25.0%) |
| Improved agent, original questions | 19/40 (47.5%) | 20/40 (50.0%) |
| Frozen holdout (10 new questions) | 10/20 (50.0%) | 8/20 (40.0%) |

### Reliability and coverage

In the initial run, all three substantive agent answers were correct, while the baseline returned several materially incorrect answers. The agent's low coverage prompted a bounded repair pathway and fiscal-year-aware evidence checks. The six-case offline replay recovered four correct financial answers (acceptance 1/6 → 5/6); the fresh 20-question rerun confirmed those four recoveries. Repair also introduced one materially wrong answer involving an unrelated credit-commitment amount, demonstrating that citation membership and numeric presence are not sufficient for semantic grounding.

The ten holdout questions were frozen before the updated benchmark results were examined. In this small within-corpus test, the baseline scored higher overall and both systems provided three fully correct substantive answers. All three substantive agent answers were correct; the baseline confused annual net interest income with other financial quantities on a comparison question. The deterministic comparison tool correctly calculated a **CAD 2,074 million increase (+15.14%)**. These observations illustrate the accuracy–coverage–latency trade-off rather than establishing overall agent superiority.

| Holdout execution metric | Reranked RAG | Agentic RAG |
|---|---:|---:|
| Fully correct substantive answers | 3/10 | 3/10 |
| Appropriate abstentions | 2/2 | 1/2 |
| Timeouts | 0 | 2 |
| Median latency | 19.04 s | 67.68 s |

![Live document research after fiscal-year context validation](assets/agent-verified-research.webp)

See the [evaluation report and question-by-question grading](data/evaluation/EVALUATION.md), [development questions](data/evaluation/golden_dataset.json), [holdout questions](data/evaluation/holdout_dataset.json), [original run](data/evaluation/paired_results.json), [updated run](data/evaluation/paired_rerun.json), [holdout run](data/evaluation/holdout_results.json) and [offline replay](data/evaluation/year_context_replay_results.json).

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

The paired evaluator and Streamlit application now both enable bounded repair. To rerun the frozen holdout, first move the existing `holdout_results.json` and `holdout_results_review.csv` (if present) to a separate archive directory, then use:

```bash
python -m src.eval_holdout
```

The holdout runner verifies the frozen dataset hash and saves results separately. Existing holdout results are protected against accidental overwrite; `--resume` resumes an incomplete run. New runs may differ from the historical results.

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

The implementation, evaluation review and documentation were developed with AI assistance.
