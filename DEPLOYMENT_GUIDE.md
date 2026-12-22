# Deployment Guide

This guide covers deploying DocMind with Vercel (frontend), Render (Dockerized FastAPI backend), and a managed PostgreSQL database.

## Architecture Overview

| Component | Host | Notes |
|---|---|---|
| React frontend | Vercel (static) | Requires `VITE_API_URL` at build time |
| FastAPI backend | Render (Docker web service) | Runs `alembic upgrade head` then `uvicorn` via `entrypoint.sh` |
| PostgreSQL | Managed Postgres (Neon, Supabase, Render, etc.) | Stores document metadata, query logs, and benchmark runs |
| ChromaDB & PDFs | Backend container disk | Ephemeral on free-tier containers unless backed by persistent storage |

## Environment Variables

| Variable | Target | Value |
|---|---|---|
| `VITE_API_URL` | Vercel | Public backend URL, e.g. `https://docmind-api.onrender.com` (no trailing slash) |
| `DATABASE_URL` | Render | `postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require` |
| `GEMINI_API_KEY` | Render | Your Gemini API key (configured as a secret) |
| `GEMINI_MODEL` | Render | Optional model override (e.g. `gemini-3.6-flash`) |
| `CORS_ORIGINS` | Render | Frontend URL(s), e.g. `https://docmind.vercel.app` (comma-separated) |
| `RETRIEVAL_MODE`, `RERANKER_BACKEND`, `CHUNK_SIZE`, `TOP_K` | Render | Optional RAG configuration (see `.env.example`) |

Never commit `.env` files to source control.

## 1. Provision PostgreSQL

1. Create a PostgreSQL instance on your chosen provider and copy its connection string.
2. Ensure the SQLAlchemy driver prefix is `postgresql+psycopg://` (replace `postgres://` or `postgresql://` if needed) and retain `?sslmode=require` when TLS is required.
3. Database migrations run automatically on container startup via `backend/entrypoint.sh`. To run migrations manually:
   ```bash
   cd backend && DATABASE_URL="postgresql+psycopg://..." alembic upgrade head
   ```

## 2. Deploy the Backend on Render

1. Create a new **Web Service** connected to your repository.
2. Select **Docker** as the runtime, set the root directory to `backend`, and point the Dockerfile path to `./Dockerfile`.
3. Set the health check path to `/health`.
4. Add the required environment variables from the table above (leave `PORT` unset so Render injects it automatically).
5. Deploy and verify `https://<your-service>.onrender.com/docs` and `/health/ready`.

### Free-Tier Considerations

- **Cold starts:** Free instances spin down after periods of inactivity, causing the first request after idle time to take longer.
- **Ephemeral filesystem:** Container restarts wipe local files, including uploaded PDFs and the ChromaDB index. On startup, DocMind reconciles database records against ChromaDB and marks documents whose vectors are missing as `failed` so users know to re-upload them. For persistent storage in production, attach a persistent disk or swap in a managed vector store and object storage.
- **Memory footprint:** Running PyTorch alongside both the embedding model and cross-encoder can exceed 512 MB RAM on constrained tiers. If you hit out-of-memory restarts, set `RERANKER_BACKEND=none` and `RETRIEVAL_MODE=hybrid`, or upgrade to a larger instance.
- **Evaluation dataset:** Because `evaluation/` sits outside the `backend/` Docker build context, `/api/evaluation/dataset` returns `404` on Render unless you copy `evaluation/dataset` into `backend/` and configure `EVAL_DATASET_DIR`.

## 3. Deploy the Frontend on Vercel

1. Import the repository as a new Vercel project.
2. Set the root directory to `frontend`, framework preset to **Vite**, build command to `npm run build`, and output directory to `dist`.
3. Configure `VITE_API_URL` to point at your Render backend URL, then trigger a build (Vite inlines environment variables at build time).
4. `frontend/vercel.json` rewrites client-side routes to `index.html` so direct navigation to `/library`, `/ask`, or `/evaluation` works properly.
5. Set the Vercel deployment URL in the backend's `CORS_ORIGINS` variable and redeploy the backend if updated.

## 4. Post-Deployment Verification

- `GET /health` returns `{"status":"ok"}` and `GET /health/ready` reports `"database": "ok"`.
- The **Overview** page shows the API as connected.
- Uploading a small text-based PDF in **Library** completes with status `Ready`.
- Asking a question in **Ask** returns a cited answer and populates the **Source evidence** panel.
- Removing the document deletes it cleanly from the library.
