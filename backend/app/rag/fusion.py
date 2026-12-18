"""Reciprocal Rank Fusion: merge ranked lists without comparing raw scores."""
from app.rag.types import RetrievedChunk


def reciprocal_rank_fusion(
    ranked_lists: list[list[RetrievedChunk]], k: int = 60, top_n: int | None = None
) -> list[RetrievedChunk]:
    scores: dict[str, float] = {}
    first_seen: dict[str, RetrievedChunk] = {}
    order: dict[str, int] = {}
    for results in ranked_lists:
        for rank, item in enumerate(results, start=1):
            cid = item.chunk.id
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
            first_seen.setdefault(cid, item)
            order.setdefault(cid, len(order))
    ranked = sorted(scores, key=lambda cid: (-scores[cid], order[cid]))
    fused = [RetrievedChunk(first_seen[cid].chunk, scores[cid]) for cid in ranked]
    return fused[:top_n] if top_n is not None else fused
