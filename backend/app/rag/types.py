"""Plain data types shared by the RAG modules (no third-party imports)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    doc_id: str
    source: str
    page_number: int  # 1-based, as printed in a PDF viewer
    chunk_index: int


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float
