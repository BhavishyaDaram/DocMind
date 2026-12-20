from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EvalRunRequest(BaseModel):
    modes: list[Literal["vector", "bm25", "hybrid", "hybrid_rerank"]] = Field(default_factory=lambda: ["bm25"], min_length=1)
    chunk_sizes: list[int] = Field(default_factory=lambda: [800], min_length=1, max_length=6)
    top_k: int = Field(default=4, ge=1, le=10)
    include_answers: bool = False  # also generate answers (needs a working LLM) for refusal accuracy


class EvalRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: str
    config: dict
    results: dict | None
    error_message: str | None
    created_at: datetime
    finished_at: datetime | None


class DatasetInfo(BaseModel):
    n_questions: int
    n_answerable: int
    n_unanswerable: int
    documents: list[str]
    problems: list[str]
