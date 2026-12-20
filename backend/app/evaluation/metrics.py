"""Retrieval metrics. Page-level hit rate, MRR and a lexical passage-recall proxy.

These need no LLM. RAGAS metrics (faithfulness, answer relevancy, context precision,
context recall) are LLM-judged and live in ragas_eval.py.
"""
import statistics

from app.evaluation.dataset import QAItem
from app.rag.citations import is_refusal
from app.rag.text_utils import tokenize
from app.rag.types import RetrievedChunk


def _is_hit(chunk, item: QAItem) -> bool:
    return chunk.source == item.source and chunk.page_number in item.pages


def hit_at_k(retrieved: list[RetrievedChunk], item: QAItem, k: int) -> bool:
    return any(_is_hit(r.chunk, item) for r in retrieved[:k])


def reciprocal_rank(retrieved: list[RetrievedChunk], item: QAItem, k: int) -> float:
    for rank, r in enumerate(retrieved[:k], start=1):
        if _is_hit(r.chunk, item):
            return 1.0 / rank
    return 0.0


def passage_recall(retrieved: list[RetrievedChunk], item: QAItem, k: int) -> float:
    """Return the highest share of expected passage content words matched in a single chunk."""
    target_tokens = set(tokenize(item.expected_passage or ""))
    if not target_tokens:
        return 0.0
    best_overlap = 0.0
    for result in retrieved[:k]:
        overlap = len(target_tokens & set(tokenize(result.chunk.text))) / len(target_tokens)
        best_overlap = max(best_overlap, overlap)
    return best_overlap


def refusal_metrics(answers: dict[str, str], items: list[QAItem]) -> dict[str, float]:
    unanswerable = [item for item in items if not item.answerable and item.id in answers]
    answerable = [item for item in items if item.answerable and item.id in answers]
    correct_refusals = sum(is_refusal(answers[item.id]) for item in unanswerable)
    false_refusals = sum(is_refusal(answers[item.id]) for item in answerable)
    return {
        "refusal_accuracy": correct_refusals / len(unanswerable) if unanswerable else float("nan"),
        "false_refusal_rate": false_refusals / len(answerable) if answerable else float("nan"),
    }


def summarize(rows: list[dict]) -> dict[str, float]:
    count = len(rows)
    if not count:
        return {"n_questions": 0}
    latencies = [row["latency_ms"] for row in rows]
    return {
        "n_questions": count,
        "hit_at_1": sum(row["hit_at_1"] for row in rows) / count,
        "hit_at_k": sum(row["hit_at_k"] for row in rows) / count,
        "mrr": sum(row["reciprocal_rank"] for row in rows) / count,
        "passage_recall": sum(row["passage_recall"] for row in rows) / count,
        "latency_ms_mean": statistics.fmean(latencies),
        "latency_ms_p50": statistics.median(latencies),
    }
