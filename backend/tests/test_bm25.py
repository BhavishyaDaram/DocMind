from app.rag.bm25 import BM25Index
from app.rag.types import Chunk


def chunk(i, text):
    return Chunk(f"c{i}", text, "d", "f.pdf", 1, i)


CHUNKS = [
    chunk(0, "Gradient descent minimises the loss function"),
    chunk(1, "Support vector machines are supervised learning algorithms"),
    chunk(2, "Error code E1042 means the disk is full"),
    chunk(3, "Neural networks learn by gradient descent and backpropagation"),
]


def test_exact_rare_term_ranks_first():
    results = BM25Index(CHUNKS).search("what is error E1042", 2)
    assert results[0].chunk.id == "c2"


def test_scores_are_sorted_and_positive():
    results = BM25Index(CHUNKS).search("gradient descent", 4)
    assert [r.chunk.id for r in results][:2] in (["c0", "c3"], ["c3", "c0"])
    assert all(r.score > 0 for r in results)
    assert results == sorted(results, key=lambda r: r.score, reverse=True)


def test_no_match_and_empty_index():
    assert BM25Index(CHUNKS).search("zebra", 3) == []
    assert BM25Index([]).search("anything", 3) == []
    assert BM25Index(CHUNKS).search("the of and", 3) == []  # only stopwords


def test_k_limits_results():
    assert len(BM25Index(CHUNKS).search("gradient descent learning", 1)) == 1
