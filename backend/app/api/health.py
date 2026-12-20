from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_settings
from app.core.config import Settings
from app.rag.retriever import MODES

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    """Liveness: the process is up. Does not touch the database or any model."""
    return {"status": "ok"}


@router.get("/health/ready")
def ready(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)):
    """Readiness: the database answers. Reports whether an LLM is configured."""
    checks = {"database": "ok"}
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        checks["database"] = "error"
    checks["llm"] = "fake" if settings.llm_backend == "fake" else ("configured" if settings.gemini_api_key else "missing_api_key")
    ok = checks["database"] == "ok"
    return JSONResponse(status_code=200 if ok else 503, content={"status": "ok" if ok else "degraded", "checks": checks})


@router.get("/api/meta")
def meta(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "retrieval_modes": list(MODES),
        "default_mode": settings.retrieval_mode,
        "top_k": settings.top_k,
        "max_upload_mb": settings.max_upload_mb,
        "max_files_per_request": settings.max_files_per_request,
        "llm_configured": settings.llm_backend == "fake" or bool(settings.gemini_api_key),
    }
