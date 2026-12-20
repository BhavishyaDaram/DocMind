"""Question answering: scope the search to ready documents, run the pipeline, log the query."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BadRequestError, NoDocumentsError, NotFoundError, ServiceUnavailableError
from app.models import Document, QueryLog
from app.rag.generator import LLMError
from app.rag.pipeline import RAGPipeline
from app.rag.retriever import RetrievalError
from app.schemas.query import CitationOut, QueryRequest, QueryResponse, RetrievedChunkOut


def ask(db: Session, pipeline: RAGPipeline, request: QueryRequest) -> QueryResponse:
    ready_ids = list(db.scalars(select(Document.id).where(Document.status == "ready")))
    if request.document_ids:
        unknown = sorted(set(request.document_ids) - set(ready_ids))
        if unknown:
            raise NotFoundError(f"Document(s) not found or not ready: {', '.join(unknown)}")
        scope_ids = list(dict.fromkeys(request.document_ids))
    else:
        scope_ids = ready_ids

    if not scope_ids:
        raise NoDocumentsError("Upload a PDF and wait for indexing to finish before asking a question.")

    try:
        result = pipeline.answer(request.question, scope_ids, request.mode, request.top_k)
    except LLMError as exc:
        raise ServiceUnavailableError(str(exc)) from exc
    except RetrievalError as exc:
        raise BadRequestError(str(exc)) from exc

    cited_ranks = {citation.n for citation in result.citations}
    citations = [
        CitationOut(
            n=citation.n,
            document_id=citation.document_id,
            source=citation.source,
            page_number=citation.page_number,
            chunk_id=citation.chunk_id,
        )
        for citation in result.citations
    ]
    query_log = QueryLog(
        session_id=request.session_id,
        question=request.question,
        answer=result.answer,
        retrieval_mode=result.mode,
        document_ids=scope_ids,
        citations=[citation.model_dump() for citation in citations],
        latency_ms=result.latency_ms,
    )
    db.add(query_log)
    db.commit()

    retrieved_out = [
        RetrievedChunkOut(
            rank=rank,
            chunk_id=item.chunk.id,
            document_id=item.chunk.doc_id,
            source=item.chunk.source,
            page_number=item.chunk.page_number,
            score=round(item.score, 4),
            text=item.chunk.text,
            cited=rank in cited_ranks,
        )
        for rank, item in enumerate(result.retrieved, start=1)
    ]

    return QueryResponse(
        query_id=query_log.id,
        answer=result.answer,
        citations=citations,
        retrieved=retrieved_out,
        mode=result.mode,
        latency_ms=result.latency_ms,
    )


def history(db: Session, limit: int = 50, session_id: str | None = None) -> list[QueryLog]:
    stmt = select(QueryLog).order_by(QueryLog.created_at.desc(), QueryLog.id.desc()).limit(limit)
    if session_id:
        stmt = stmt.where(QueryLog.session_id == session_id)
    return list(db.scalars(stmt))
