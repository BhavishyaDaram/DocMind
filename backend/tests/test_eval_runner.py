from app.evaluation.runner import make_configs, run_benchmark
from app.rag.embeddings import FakeEmbedder
from app.rag.generator import FakeLLM
from app.rag.reranker import OverlapReranker
from tests._paths import DATASET_DIR


def test_bm25_benchmark_runs_without_any_model():
    cfgs = make_configs(["bm25"], [500, 1000])
    out = run_benchmark(DATASET_DIR, cfgs)
    assert [s["chunk_size"] for s in out["summary"]] == [500, 1000]
    assert all(s["n_questions"] == 23 for s in out["summary"])
    assert all(0 <= s["hit_at_k"] <= 1 for s in out["summary"])
    assert out["meta"]["n_unanswerable"] == 5 and out["skipped"] == []


def test_modes_needing_missing_components_are_skipped_not_faked():
    out = run_benchmark(DATASET_DIR, make_configs(["vector", "hybrid", "hybrid_rerank"], [800]))
    assert out["summary"] == [] and len(out["skipped"]) == 3


def test_all_modes_with_fake_components_and_refusal_metrics():
    out = run_benchmark(DATASET_DIR, make_configs(["vector", "bm25", "hybrid", "hybrid_rerank"], [800]),
                        FakeEmbedder(), OverlapReranker(), FakeLLM())
    assert len(out["summary"]) == 4 and out["skipped"] == []
    assert all("refusal_accuracy" in s for s in out["summary"])
