import time
from dataclasses import dataclass
from pathlib import Path

from app.evaluation.dataset import QAItem, corpus_pdfs, load_dataset, validate_dataset
from app.evaluation.metrics import (hit_at_k, passage_recall, reciprocal_rank,
                                    refusal_metrics, summarize)
from app.rag.chunking import chunk_pages
from app.rag.embeddings import Embedder
from app.rag.generator import LLM, SYSTEM_PROMPT, build_user_prompt
from app.rag.pdf_loader import load_pdf_pages
from app.rag.reranker import Reranker
from app.rag.retriever import MODES, Retriever
from app.rag.vector_store import InMemoryVectorStore


@dataclass(frozen=True)
class RunConfig:
    mode: str
    chunk_size: int
    chunk_overlap: int
    top_k: int

    @property
    def id(self) -> str:
        return f"{self.mode}|chunk{self.chunk_size}|ov{self.chunk_overlap}|k{self.top_k}"


def make_configs(modes, chunk_sizes, overlap_ratio=0.15, top_k=4) -> list[RunConfig]:
    return [RunConfig(m, c, int(c * overlap_ratio), top_k) for c in chunk_sizes for m in modes]


def _build_store(dataset_dir, chunk_size, overlap, embedder):
    store = InMemoryVectorStore()
    for pdf in corpus_pdfs(dataset_dir):
        pages = load_pdf_pages(pdf)
        chunks = chunk_pages(pages, pdf.stem, pdf.name, chunk_size, overlap)
        vectors = embedder.embed_documents([c.text for c in chunks]) if embedder else None
        store.add(chunks, vectors)
    return store


def run_benchmark(
    dataset_dir: str | Path,
    configs: list[RunConfig],
    embedder: Embedder | None = None,
    reranker: Reranker | None = None,
    llm: LLM | None = None,
) -> dict:
    items: list[QAItem] = load_dataset(dataset_dir)
    problems = validate_dataset(items, dataset_dir)
    if problems:
        raise ValueError("Invalid dataset: " + "; ".join(problems))
    answerable = [i for i in items if i.answerable]

    rows, summaries, skipped = [], [], []
    stores: dict[tuple[int, int], InMemoryVectorStore] = {}
    for cfg in configs:
        if cfg.mode not in MODES:
            skipped.append({"config": cfg.id, "reason": f"unknown mode {cfg.mode}"})
            continue
        if cfg.mode != "bm25" and embedder is None:
            skipped.append({"config": cfg.id, "reason": "needs an embedding model (none supplied)"})
            continue
        if cfg.mode == "hybrid_rerank" and reranker is None:
            skipped.append({"config": cfg.id, "reason": "needs a reranker (none supplied)"})
            continue
        key = (cfg.chunk_size, cfg.chunk_overlap)
        if key not in stores:
            stores[key] = _build_store(dataset_dir, *key, embedder)
        retriever = Retriever(stores[key], embedder, reranker)
        cfg_rows, answers = [], {}
        for item in items:
            started = time.perf_counter()
            retrieved = retriever.retrieve(item.question, cfg.mode, cfg.top_k)
            latency = (time.perf_counter() - started) * 1000
            if llm is not None:
                text = llm.generate(SYSTEM_PROMPT, build_user_prompt(item.question, retrieved)) if retrieved else ""
                answers[item.id] = text
            if not item.answerable:
                continue
            cfg_rows.append({
                "config": cfg.id, "mode": cfg.mode, "chunk_size": cfg.chunk_size,
                "chunk_overlap": cfg.chunk_overlap, "top_k": cfg.top_k, "question_id": item.id,
                "hit_at_1": hit_at_k(retrieved, item, 1), "hit_at_k": hit_at_k(retrieved, item, cfg.top_k),
                "reciprocal_rank": reciprocal_rank(retrieved, item, cfg.top_k),
                "passage_recall": passage_recall(retrieved, item, cfg.top_k),
                "latency_ms": latency, "retrieved_pages": [r.chunk.page_number for r in retrieved],
            })
        summary = {"config": cfg.id, "mode": cfg.mode, "chunk_size": cfg.chunk_size,
                   "chunk_overlap": cfg.chunk_overlap, "top_k": cfg.top_k, **summarize(cfg_rows)}
        if llm is not None:
            summary.update(refusal_metrics(answers, items))
        rows += cfg_rows
        summaries.append(summary)
    return {
        "meta": {"dataset_dir": str(dataset_dir), "n_questions_total": len(items),
                 "n_answerable": len(answerable), "n_unanswerable": len(items) - len(answerable),
                 "embedding": type(embedder).__name__ if embedder else None,
                 "reranker": type(reranker).__name__ if reranker else None,
                 "llm": type(llm).__name__ if llm else None},
        "summary": summaries, "rows": rows, "skipped": skipped,
    }
