"""Retrieval modes: vector, bm25, hybrid (RRF), hybrid_rerank."""
from app.rag.bm25 import BM25Index
from app.rag.embeddings import Embedder
from app.rag.fusion import reciprocal_rank_fusion
from app.rag.reranker import Reranker
from app.rag.types import RetrievedChunk
from app.rag.vector_store import VectorStore

MODES = ("vector", "bm25", "hybrid", "hybrid_rerank")


class RetrievalError(Exception):
    pass


class Retriever:
    def __init__(
        self,
        store: VectorStore,
        embedder: Embedder | None,
        reranker: Reranker | None = None,
        candidate_k: int = 20,
    ) -> None:
        self.store = store
        self.embedder = embedder
        self.reranker = reranker
        self.candidate_k = candidate_k
        self._bm25: dict[tuple, BM25Index] = {}

    def invalidate(self) -> None:
        """Call after documents are added or removed so BM25 indexes are rebuilt."""
        self._bm25.clear()

    def _bm25_index(self, doc_ids: list[str] | None) -> BM25Index:
        key = ("*",) if doc_ids is None else tuple(sorted(doc_ids))
        if key not in self._bm25:
            self._bm25[key] = BM25Index(self.store.get_all(doc_ids))
        return self._bm25[key]

    def _vector(self, query: str, k: int, doc_ids) -> list[RetrievedChunk]:
        if self.embedder is None:
            raise RetrievalError("This retrieval mode needs an embedding model, none is configured.")
        return self.store.query(self.embedder.embed_query(query), k, doc_ids)

    def retrieve(
        self, query: str, mode: str, top_k: int, doc_ids: list[str] | None = None
    ) -> list[RetrievedChunk]:
        if mode not in MODES:
            raise RetrievalError(f"Unknown retrieval mode '{mode}'. Use one of {MODES}.")
        if doc_ids is not None and not doc_ids:
            return []
        if mode == "vector":
            return self._vector(query, top_k, doc_ids)
        if mode == "bm25":
            return self._bm25_index(doc_ids).search(query, top_k)
        pool = max(self.candidate_k, top_k)
        fused = reciprocal_rank_fusion(
            [self._vector(query, pool, doc_ids), self._bm25_index(doc_ids).search(query, pool)],
            top_n=pool,
        )
        if mode == "hybrid":
            return fused[:top_k]
        if self.reranker is None:
            raise RetrievalError("hybrid_rerank needs a reranker, none is configured.")
        return self.reranker.rerank(query, fused, top_k)
