from fastapi import APIRouter, Depends, Query

from app.api.deps import get_db, get_pipeline
from app.rag.pipeline import RAGPipeline
from app.schemas.query import QueryLogOut, QueryRequest, QueryResponse
from app.services import query_service

router = APIRouter(prefix="/api/query", tags=["query"])


@router.post("", response_model=QueryResponse)
def ask(req: QueryRequest, db=Depends(get_db), pipeline: RAGPipeline = Depends(get_pipeline)):
    """Answer a question from the indexed PDFs. Returns the answer, its page citations and every retrieved passage."""
    return query_service.ask(db, pipeline, req)


@router.get("/history", response_model=list[QueryLogOut])
def history(limit: int = Query(50, ge=1, le=200), session_id: str | None = None, db=Depends(get_db)):
    return query_service.history(db, limit, session_id)
