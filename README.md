# DocMind

DocMind is a document question-answering application built on Retrieval-Augmented Generation (RAG). Upload PDFs, ask questions in plain language, and verify every claim against the exact page and passage it came from.

## Problem and Solution

Standard LLM chat interfaces often mix document facts with general model memory, making it hard to verify whether an answer actually came from your files.

DocMind addresses this by keeping retrieval and verification central to the workflow:

- **Page-scoped indexing:** PDFs are extracted page by page and chunked within page boundaries so every indexed passage maps to a specific file and page number.
- **Hybrid retrieval with reranking:** Combines semantic vector search (ChromaDB + MiniLM embeddings) with Okapi BM25 keyword search using Reciprocal Rank Fusion (RRF), followed by optional cross-encoder reranking.
- **Verified citations & strict refusal:** Prompts instruct Gemini to ground answers solely in the retrieved excerpts and cite them inline as `[n]`. Unmatched citation indices are filtered out, and questions without supporting context receive a clear refusal instead of a guess.
- **Side-by-side evidence:** Clicking any page citation in an answer scrolls directly to the corresponding source excerpt in the Evidence panel.

## Features

- **Document Library:** Multi-file PDF upload with SHA-256 content-hash deduplication, upload size/type validation, processing status tracking, and deletion across disk, SQL, and ChromaDB.
- **Flexible Retrieval Modes:** Switch per query between `vector`, `bm25`, `hybrid` (RRF), and `hybrid_rerank` (RRF + cross-encoder), and filter searches to specific documents.
- **Interactive Q&A Workspace:** Markdown-formatted answers with clickable page citation pills, copyable responses, query history, and an Evidence panel showing retrieved excerpts and scores.
- **Evaluation Harness:** Built-in benchmarking API, UI page, and CLI scripts to measure `Hit@1`, `Hit@k`, `MRR`, passage recall, refusal accuracy, and RAGAS metrics across modes and chunk sizes.
- **Dark & Light Themes:** Responsive React + TypeScript interface styled with Tailwind CSS.

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript UI] -->|REST API| API[FastAPI]
  API --> Services[Service Layer]
  Services --> DB[(PostgreSQL / SQLite<br/>Metadata, Query Logs, Eval Runs)]
  Services --> Pipeline[RAG Pipeline]
  Pipeline --> Chroma[(ChromaDB<br/>Vector Index)]
  Pipeline --> Disk[(Local PDF Storage)]
  Pipeline --> LLM[Gemini LLM]

  subgraph Retrieval
    Vector[Vector Search] --> RRF[Reciprocal Rank Fusion]
    BM25[BM25 Keyword Search] --> RRF
    RRF --> Rerank[Cross-Encoder Reranker]
  end

  Pipeline --> Retrieval
```

### Data Flow

1. **Ingestion (`POST /api/documents`):** Validates `.pdf` headers and size limits, deduplicates by SHA-256 hash, extracts text per page via `pypdf`, splits text into page-bounded chunks, generates embeddings, and stores vectors in ChromaDB with `doc_id`, `source`, and `page_number` metadata.
2. **Question Answering (`POST /api/query`):** Retrieves candidate passages using the chosen retrieval mode, passes numbered excerpts `[n] (filename, p.X)` to Gemini at `temperature=0`, maps valid `[n]` citations back to source pages, logs the query, and returns the answer alongside all retrieved passages.

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL (`psycopg`), SQLite (local quick start), `pypdf`
- **Retrieval & AI:** ChromaDB, `sentence-transformers` (`all-MiniLM-L6-v2`, `ms-marco-MiniLM-L-6-v2`), LangChain (`langchain-huggingface`, `langchain-google-genai`), custom pure-Python BM25 & RRF
- **Evaluation:** Custom retrieval metrics + RAGAS (`evaluation/`)
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS
- **Infrastructure:** Docker, Docker Compose, Nginx

## Project Structure

```text
DocMind/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routers (health, documents, query, evaluation)
│   │   ├── core/         # Settings, error types, logging setup
│   │   ├── database/     # SQLAlchemy engine & session management
│   │   ├── evaluation/   # Dataset loader, retrieval metrics, benchmark runner, RAGAS wrapper
│   │   ├── models/       # ORM models (Document, QueryLog, EvalRun)
│   │   ├── rag/          # PDF loader, chunker, BM25, RRF, vector store, reranker, LLM, pipeline
│   │   ├── schemas/      # Pydantic request/response contracts
│   │   └── services/     # Business logic & startup index reconciliation
│   ├── migrations/       # Alembic database migrations
│   ├── tests/            # Offline pytest test suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/   # Layout, UploadZone, DocumentTable, ChatMessage, EvidencePanel, etc.
│   │   ├── lib/          # API client, formatters, theme hook, types
│   │   └── pages/        # Overview, Library, Ask, Evaluation
│   ├── Dockerfile
│   └── package.json
├── evaluation/
│   ├── dataset/          # Smoke-test PDF corpus & qa_set.jsonl
│   ├── reports/          # Saved benchmark outputs
│   └── scripts/          # CLI runners for benchmarks, comparisons, and RAGAS
├── docker-compose.yml
├── DEPLOYMENT_GUIDE.md
└── .env.example
```

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 20+
- A Google Gemini API key (`GEMINI_API_KEY`)

### Option 1: Local Development (without Docker)

#### 1. Start the Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp ../.env.example .env
# Edit backend/.env and set GEMINI_API_KEY.
# For local development without PostgreSQL, keep:
# DATABASE_URL=sqlite:///./storage/docmind.db

alembic upgrade head
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000` (interactive OpenAPI docs at `http://localhost:8000/docs`).

> Note: On the first query using semantic retrieval or reranking, `sentence-transformers` downloads the Hugging Face embedding and cross-encoder models locally. Subsequent requests reuse the cached models.

#### 2. Start the Frontend

In a separate terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

### Option 2: Docker Compose (with PostgreSQL)

```bash
cp .env.example .env
# Edit .env to set GEMINI_API_KEY and POSTGRES_PASSWORD

docker compose up --build
```

- **Frontend:** `http://localhost:5173`
- **Backend API & Docs:** `http://localhost:8000/docs`

## Running Tests

The backend test suite uses an in-memory vector store, SQLite, hashed bag-of-words embeddings, and an extractive test LLM so it runs quickly and completely offline:

```bash
cd backend
python -m pytest
```

Frontend type-checking and production build verification:

```bash
cd frontend
npm run build
```

## API Overview

| Endpoint | Description |
|---|---|
| `GET /health` | Liveness probe |
| `GET /health/ready` | Readiness check (database connectivity & LLM configuration) |
| `GET /api/meta` | Retrieval modes, defaults, and upload constraints |
| `POST /api/documents` | Upload PDFs (`files` multipart field) with per-file status results |
| `GET /api/documents` | List uploaded documents and indexing status |
| `GET /api/documents/{id}` | Retrieve metadata for a single document |
| `DELETE /api/documents/{id}` | Delete a document, its stored PDF, and its vector entries |
| `POST /api/query` | Ask a question with optional `document_ids`, `mode`, `top_k`, and `session_id` |
| `GET /api/query/history` | Fetch recent query logs |
| `GET /api/evaluation/dataset` | Inspect the configured evaluation dataset and validation status |
| `POST /api/evaluation/runs` | Launch an asynchronous benchmark run (`202 Accepted`) |
| `GET /api/evaluation/runs` | List benchmark runs |
| `GET /api/evaluation/runs/{id}` | Poll status and results for a specific run |

All error responses follow a consistent envelope: `{"error": {"code": "...", "message": "..."}}`.

## Evaluation

See [`evaluation/README.md`](evaluation/README.md) and [`evaluation/dataset/README.md`](evaluation/dataset/README.md) for details on running retrieval benchmarks (`Hit@1`, `Hit@k`, `MRR`, passage recall, refusal accuracy) and RAGAS evaluations, as well as instructions for building a benchmark from your own documents.

## Deployment

See [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md) for instructions on deploying the frontend to Vercel, the FastAPI backend to Render, and PostgreSQL to a managed host.

## Current Limitations

- **Scanned PDFs:** Only PDFs with selectable text are supported; OCR is not implemented.
- **Response Streaming:** Answers are returned once generation completes rather than streamed token by token.
- **Authentication:** No user accounts or multi-tenant isolation; queries support an optional anonymous `session_id`.
