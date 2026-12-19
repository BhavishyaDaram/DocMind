from app.rag.fusion import reciprocal_rank_fusion
from app.rag.types import Chunk, RetrievedChunk


def r(cid):
    return RetrievedChunk(Chunk(cid, cid, "d", "f", 1, 0), 0.0)


def test_chunk_high_in_both_lists_wins():
    fused = reciprocal_rank_fusion([[r("a"), r("b"), r("c")], [r("c"), r("a"), r("d")]])
    assert fused[0].chunk.id == "a"
    assert {x.chunk.id for x in fused} == {"a", "b", "c", "d"}


def test_scores_use_rrf_formula():
    fused = reciprocal_rank_fusion([[r("a")], [r("a")]], k=60)
    assert abs(fused[0].score - 2 / 61) < 1e-12


def test_top_n_empty_and_single_list():
    assert reciprocal_rank_fusion([]) == []
    assert reciprocal_rank_fusion([[], []]) == []
    assert [x.chunk.id for x in reciprocal_rank_fusion([[r("a"), r("b"), r("c")]], top_n=2)] == ["a", "b"]


def test_ties_keep_first_seen_order():
    fused = reciprocal_rank_fusion([[r("a")], [r("b")]])
    assert [x.chunk.id for x in fused] == ["a", "b"]
