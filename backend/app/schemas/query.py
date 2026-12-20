from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Mode = Literal["vector", "bm25", "hybrid", "hybrid_rerank"]


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    document_ids: list[str] | None = None
    mode: Mode | None = None
    top_k: int | None = Field(default=None, ge=1, le=10)
    session_id: str | None = Field(default=None, max_length=64)


class CitationOut(BaseModel):
    n: int
    document_id: str
    source: str
    page_number: int
    chunk_id: str


class RetrievedChunkOut(BaseModel):
    rank: int  # equals the [n] used in the answer
    chunk_id: str
    document_id: str
    source: str
    page_number: int
    score: float
    text: str
    cited: bool


class QueryResponse(BaseModel):
    query_id: int
    answer: str
    citations: list[CitationOut]
    retrieved: list[RetrievedChunkOut]
    mode: str
    latency_ms: int


class QueryLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: str | None
    question: str
    answer: str
    retrieval_mode: str
    latency_ms: int
    created_at: datetime
