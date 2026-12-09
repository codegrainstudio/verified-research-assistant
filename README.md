# Verified Research Assistant

An MS Computer Science Agentic AI project for evidence-grounded academic research. The application combines a multi-agent LangGraph workflow, academic search, retrieval-augmented generation (RAG), citation verification, publication integrity screening and human-in-the-loop review.

**Status:** Local research prototype; backend regression suite and frontend production build completed. Not a production-hosted or formally validated scientific review platform.

## 1. Features

| Module | Function |
|---|---|
| Dashboard | Research workspace overview |
| Paper Discovery | Search academic databases, filter, deduplicate, rank and save publications |
| Agentic Research | Plan, retrieve evidence, verify claims, retry when evidence is insufficient and generate cited reports |
| Literature Review | Protocol, preliminary screening, human inclusion/exclusion, integrity-gated extraction, comparison matrix and synthesis |
| PDF Assistant | Extract, chunk, embed and retrieve document passages with page provenance |
| Document Auditor | Identify claims, evaluate external evidence and propose human-approved corrections |
| Citation Verifier | Compare Crossref/OpenAlex metadata, check publication integrity and format citations |
| Research Library | Save references, notes, tags and export bibliographies |
| Citation Network | Inspect a bounded sample of references and citing publications |
| Analytics | Inspect API requests, cache statistics and recorded workflow costs |

Exports include PDF, DOCX, and BibTeX. Original uploaded documents are preserved by the correction workflow; the revised output is a draft, not a layout-preserving PDF rewrite.

## 2. Architecture

```mermaid
flowchart TD
    UI[React / TypeScript interface] --> API[FastAPI]
    API --> G[Input guardrails]
    G --> P[Planner agent]
    P --> H{Human approval}
    H -->|Approve| R[Researcher agent]
    H -->|Reject| STOP[Stop]
    R --> V[Verifier agent]
    V -->|Insufficient evidence| RM[Bounded retry manager]
    RM --> RR[Targeted retrieval]
    RR --> V
    V -->|Finish or retry limit| W[Writer agent]
    W --> OUT[Evidence-grounded report]
    R --> MCP[MCP tools and research services]
    MCP --> A[Academic and web sources]
    MCP --> D[PDF retrieval]
    D --> VS[Chroma vector store]
    API --> DB[SQLite library and checkpoints]
```

The diagram illustrates the principal agentic research flow, not every API endpoint or routing branch. SLR and document auditing have separate service pipelines and human approval steps.

### Research integrations

- Academic: arXiv, OpenAlex, Crossref, PubMed, Europe PMC, CORE, DataCite, Semantic Scholar (registered; credential-dependent).
- Web evidence: Tavily remote/local MCP integrations and Exa fallback, subject to configuration and availability.
- Metadata agreement and publication integrity checks are distinct from scientific claim verification.
- Missing, corrected, retracted or uncleared academic publications are excluded from strict SLR evidence extraction; uncertainty is reported rather than silently treated as verified.

## 3. Technology stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, Pydantic, Uvicorn |
| Orchestration | LangGraph, SQLite checkpoints |
| LLM | Configured OpenAI model; evaluation used gpt-6-luna |
| Embeddings | text-embedding-3-small; 512 dimensions in recorded tests |
| Tool integration | MCP / FastMCP |
| Local storage | SQLite, ChromaDB |
| Document processing | PyMuPDF, python-docx, ReportLab |
| Citation formatting | citeproc-py / BibTeX |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS |
| UI libraries | React Flow, Recharts, Lucide, Motion, Axios, Sonner |

## 4. Project layout

```text
Verified Research Assistant/
├── backend/
│   ├── agents/
│   ├── api/
│   ├── core/
│   ├── evaluation/
│   ├── mcp_servers/
│   ├── models/
│   ├── rag/
│   ├── services/
│   ├── tools/
│   └── workflows/
├── frontend/
├── data/
├── docs/
├── tests/
├── vector_store/
├── requirements.txt
├── .env                  # local secrets; never commit
├── .gitignore
└── sample.pdf            # local test fixture
```

## 5. Installation (Windows PowerShell)

Prerequisites: Python 3.11 (tested with 3.11.9), Node.js and npm (tested with Node 26.13 and npm 11.20), internet access for remote services, and authorized API credentials. The requirements file captures the tested Windows environment; other operating systems may require platform-specific dependency adjustments (e.g. pywin32).

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd frontend
npm ci
cd ..
```

Use `npm install` if a package-lock.json is not provided. Keep the lockfile with the source for reproducible frontend installs.

### Environment configuration

Create a private local `.env` using the variable names expected by the current backend configuration and provider tools. At minimum configure the OpenAI API key. The configured model and provider-specific keys must match the implementation. Common provider names include `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENALEX_API_KEY`, and `CORE_API_KEY`. Semantic Scholar requires a configured key in this implementation's default search selection; Tavily and Exa require their own credentials to use those integrations. Inspect the relevant configuration files for their exact variable names.

Never publish real keys, local databases containing personal research data, or uploaded documents without authorization. Use a separate sanitized example environment file.

### Run the backend

Open a PowerShell terminal at the project root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.api.app:app --host 127.0.0.1 --port 8000
```

- API base: http://127.0.0.1:8000/api/v1
- Swagger UI: http://127.0.0.1:8000/docs

### Run the frontend

Open a separate terminal:

```powershell
cd frontend
npm run dev
```

Open http://localhost:5173 (or the URL printed by Vite). Keep the backend running.

### Production build

```powershell
cd frontend
npm run build
npm run preview
```

The frontend build is generated in `frontend/dist/`. Preview is a local build check, not a production deployment; confirm the backend URL and allowed frontend origin if preview uses a different port.

## 6. Typical usage

1. Search for publications and review source warnings, metadata and citation provenance.
2. Open Agentic Research, enter a specific research question, inspect the generated plan and approve or reject it.
3. Review the final report, supporting passages, reference identities, limitations and cost.
4. For a literature review, define inclusion/exclusion criteria, review every candidate, approve screening, then extract and synthesize available evidence.
5. For PDF tasks, upload an authorized document, consent to indexing/processing, retrieve evidence or initiate an audit.
6. Review every proposed correction. Preserve unverified claims pending independent review; do not treat human approval as a factual verification.
7. Export or save relevant publications and reports.

## 7. Evaluation

Three paired research questions were tested with the same configured LLM. The baseline generated answers without external tools; the agentic system used the actual workflow with human plan approval. Answers were assessed through an AI-assisted independent cited-source review, using conservative whole-claim judgments.

| Metric | Traditional LLM | Agentic system |
|---|---:|---:|
| Fully supported claims | 6/13 | 9/9 |
| Strict cited-source grounding | 46.15% | 100% |
| Claim citation coverage | 84.62% | 100% |
| Valid citation identities | 10/11 | 9/9 |
| Incorrect citation identities | 1 | 0 |
| Claims not fully established | 7 | 0 |
| Confirmed contradicted/unsupported claims | 0 | 0 |
| Mean execution time (two comparable runs) | 9.094 s | 258.841 s |
| Recorded LLM tokens | 3,040 | 30,580 |
| Estimated API cost (three runs) | $0.0011976 | $0.0048416 |

The agentic condition showed stronger citation grounding in these cases, with higher time and token cost. The evaluation does not establish universal factual accuracy or superiority. The third agentic answer was recovered after a client timeout; its exact elapsed time is unavailable and it contained only one supported claim, with limited coverage of the question. Unknown or incompletely supported claims are not necessarily false. The review was not blinded or human-certified, and the sample is small.

Evaluation artifacts in `data/evaluation/`:
- `comparative_results.json`: raw collection.
- `comparative_results.recovered.scored.json`: evaluated results including recovered third report.
- `comparative_summary.final.json`: paired comparison summary.

To run a new collection (paid API calls and human approval required), archive existing results first and run from the root while the backend is running:

```powershell
python -m backend.evaluation.comparative_evaluation collect --cases 3
```

The collection script avoids automatically duplicating completed or unfinished sessions. Independent source assessment is required before computing any new evaluation scores.

## 8. Testing

The recorded regression round covered 64 backend test modules. All passed by the end of targeted reruns. One synthetic extraction fixture was updated for the stricter integrity gate; the live audit test was updated to distinguish known external timeouts from unexpected application failures and require substantive evidence assessment. The final audit rerun passed with no external API errors. This is a cumulative result, not one error-free execution of the whole suite.

Representative commands from the project root:

```powershell
python -m tests.test_guardrails
python -m tests.test_verified_citation
python -m tests.test_slr_integrity_strict
python -m tests.test_persistent_workflow
python -m tests.test_document_slr_api
```

Some other modules make live paid requests or require interactive human review. Run selectively, including the sample PDF where required.

Frontend production build: succeeded (3,357 modules transformed, 3.87 seconds in the recorded run). Vite reported a large chunk warning and a dependency-level directive warning. Build success does not prove every browser interaction has been tested.

## 9. Known limitations

- External APIs may time out, rate-limit requests or return incomplete metadata. Seven academic providers succeeded in the recorded expanded-source regression; Semantic Scholar remained pending configuration.
- Retrieved records and citation networks are bounded samples, not an exhaustive database census.
- Citation metadata verification does not establish scientific correctness. Citation counts differ by provider and can change.
- Strict integrity checks may reduce usable evidence coverage. Reports may remain incomplete or contain no supported claims.
- Literature synthesis is primarily abstract-based, with PRISMA-style counts; no formal PRISMA compliance, full-text eligibility assessment, risk-of-bias assessment or meta-analysis is claimed.
- Document audits may process selected pages and claims; coverage is disclosed. Text extraction can miss layout, figures, or citation markers.
- Local sessions and caches have different persistence characteristics; production authentication, multi-user isolation, retention policies and deployment hardening are outside this local prototype's validated scope.
- Further frontend code splitting and asynchronous long-running workflow handling are potential improvements.

## 10. Academic context

MS Computer Science — Agentic AI course project, Sukkur IBA University. The project prioritizes traceable evidence, explicit uncertainty, human control and measurable trade-offs rather than promising hallucination-free output.
