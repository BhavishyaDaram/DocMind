"""Passage rerankers with lazy model loading for the cross-encoder backend."""
from typing import Protocol

from app.rag.text_utils import tokenize
from app.rag.types import RetrievedChunk


class Reranker(Protocol):
    def rerank(self, query: str, items: list[RetrievedChunk], top_n: int) -> list[RetrievedChunk]: ...


class CrossEncoderReranker:
    def __init__(self, model_name: str) -> None:
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(model_name)

    def rerank(self, query: str, items: list[RetrievedChunk], top_n: int) -> list[RetrievedChunk]:
        if not items:
            return []
        scores = self._model.predict([(query, item.chunk.text) for item in items])
        ranked = sorted(zip(scores, items), key=lambda pair: float(pair[0]), reverse=True)
        return [RetrievedChunk(item.chunk, float(score)) for score, item in ranked[:top_n]]


class OverlapReranker:
    """Lightweight lexical-overlap reranker used for offline tests."""

    def rerank(self, query: str, items: list[RetrievedChunk], top_n: int) -> list[RetrievedChunk]:
        query_tokens = set(tokenize(query))
        denominator = len(query_tokens) or 1
        scored = [
            RetrievedChunk(item.chunk, len(query_tokens & set(tokenize(item.chunk.text))) / denominator)
            for item in items
        ]
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_n]
