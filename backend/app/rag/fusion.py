"""Reciprocal Rank Fusion: merge ranked lists without comparing raw scores."""
from app.rag.types import RetrievedChunk


def reciprocal_rank_fusion(
    ranked_lists: list[list[RetrievedChunk]], k: int = 60, top_n: int | None = None
) -> list[RetrievedChunk]:
    scores: dict[str, float] = {}
    first_seen: dict[str, RetrievedChunk] = {}
    insertion_order: dict[str, int] = {}

    for results in ranked_lists:
        for rank, item in enumerate(results, start=1):
            chunk_id = item.chunk.id
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
            first_seen.setdefault(chunk_id, item)
            insertion_order.setdefault(chunk_id, len(insertion_order))

    ranked_ids = sorted(scores, key=lambda chunk_id: (-scores[chunk_id], insertion_order[chunk_id]))
    fused = [RetrievedChunk(first_seen[chunk_id].chunk, scores[chunk_id]) for chunk_id in ranked_ids]
    return fused[:top_n] if top_n is not None else fused
