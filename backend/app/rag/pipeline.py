"""Core RAG pipeline for PDF ingestion, hybrid retrieval, and cited answer generation."""
import time
from dataclasses import dataclass
from pathlib import Path

from app.rag.chunking import chunk_pages
from app.rag.citations import NO_ANSWER, Citation, build_citations
from app.rag.embeddings import Embedder
from app.rag.generator import LLM, SYSTEM_PROMPT, build_user_prompt
from app.rag.pdf_loader import load_pdf_pages
from app.rag.retriever import Retriever
from app.rag.types import RetrievedChunk


@dataclass
class IngestStats:
    pages: int
    chunks: int


@dataclass
class AnswerResult:
    answer: str
    citations: list[Citation]
    retrieved: list[RetrievedChunk]
    mode: str
    latency_ms: int


class RAGPipeline:
    def __init__(
        self,
        retriever: Retriever,
        embedder: Embedder,
        llm_factory,
        chunk_size: int = 1000,
        chunk_overlap: int = 150,
        default_mode: str = "hybrid_rerank",
        top_k: int = 4,
    ) -> None:
        self.retriever = retriever
        self.embedder = embedder
        self._llm_factory = llm_factory
        self._llm: LLM | None = None
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.default_mode = default_mode
        self.top_k = top_k

    @property
    def llm(self) -> LLM:
        if self._llm is None:
            self._llm = self._llm_factory()
        return self._llm

    def ingest_pdf(self, path: str | Path, doc_id: str, source: str) -> IngestStats:
        pages = load_pdf_pages(path)
        chunks = chunk_pages(pages, doc_id, source, self.chunk_size, self.chunk_overlap)
        if not chunks:
            raise ValueError("The PDF produced no text chunks.")

        embeddings: list[list[float]] = []
        for start in range(0, len(chunks), 64):
            batch_texts = [chunk.text for chunk in chunks[start : start + 64]]
            embeddings.extend(self.embedder.embed_documents(batch_texts))

        self.retriever.store.add(chunks, embeddings)
        self.retriever.invalidate()
        return IngestStats(pages=len(pages), chunks=len(chunks))

    def delete_document(self, doc_id: str) -> None:
        self.retriever.store.delete_document(doc_id)
        self.retriever.invalidate()

    def retrieve(
        self,
        question: str,
        doc_ids: list[str] | None = None,
        mode: str | None = None,
        top_k: int | None = None,
    ) -> list[RetrievedChunk]:
        return self.retriever.retrieve(
            question,
            mode or self.default_mode,
            top_k or self.top_k,
            doc_ids,
        )

    def answer(
        self,
        question: str,
        doc_ids: list[str] | None = None,
        mode: str | None = None,
        top_k: int | None = None,
    ) -> AnswerResult:
        started = time.perf_counter()
        active_mode = mode or self.default_mode
        retrieved = self.retrieve(question, doc_ids, active_mode, top_k)

        if not retrieved:
            answer_text = NO_ANSWER
            citations: list[Citation] = []
        else:
            prompt = build_user_prompt(question, retrieved)
            answer_text = self.llm.generate(SYSTEM_PROMPT, prompt).strip()
            citations = build_citations(answer_text, retrieved)

        latency_ms = int((time.perf_counter() - started) * 1000)
        return AnswerResult(
            answer=answer_text,
            citations=citations,
            retrieved=retrieved,
            mode=active_mode,
            latency_ms=latency_ms,
        )
