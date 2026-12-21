from app.evaluation.dataset import QAItem
from app.evaluation.metrics import (hit_at_k, passage_recall, reciprocal_rank,
                                    refusal_metrics, summarize)
from app.rag.types import Chunk, RetrievedChunk


def rc(page, text="x", source="f.pdf"):
    return RetrievedChunk(Chunk(f"c{page}", text, "d", source, page, 0), 1.0)


ITEM = QAItem("q1", "factual", "?", "ref", "f.pdf", [3], "reciprocal rank fusion constant is usually sixty")


def test_hit_and_rank_metrics():
    got = [rc(1), rc(3), rc(2)]
    assert not hit_at_k(got, ITEM, 1) and hit_at_k(got, ITEM, 2)
    assert reciprocal_rank(got, ITEM, 3) == 0.5
    assert reciprocal_rank([rc(1)], ITEM, 3) == 0.0
    assert not hit_at_k([rc(3, source="other.pdf")], ITEM, 3)


def test_passage_recall_is_best_chunk_overlap():
    full = rc(3, "The reciprocal rank fusion constant is usually sixty")
    part = rc(2, "reciprocal rank")
    assert passage_recall([part, full], ITEM, 2) == 1.0
    assert 0 < passage_recall([part], ITEM, 1) < 1
    assert passage_recall([], ITEM, 3) == 0.0


def test_refusal_metrics():
    items = [ITEM, QAItem("q2", "unanswerable", "?", "no"), QAItem("q3", "unanswerable", "?", "no")]
    answers = {"q1": "The answer [1]", "q2": "I could not find the answer in the document.", "q3": "Made up"}
    m = refusal_metrics(answers, items)
    assert m["refusal_accuracy"] == 0.5 and m["false_refusal_rate"] == 0.0


def test_summarize():
    rows = [{"hit_at_1": 1, "hit_at_k": 1, "reciprocal_rank": 1.0, "passage_recall": 1.0, "latency_ms": 2.0},
            {"hit_at_1": 0, "hit_at_k": 1, "reciprocal_rank": 0.5, "passage_recall": 0.5, "latency_ms": 4.0}]
    s = summarize(rows)
    assert s["hit_at_1"] == 0.5 and s["hit_at_k"] == 1.0 and s["mrr"] == 0.75 and s["latency_ms_p50"] == 3.0
    assert summarize([]) == {"n_questions": 0}
