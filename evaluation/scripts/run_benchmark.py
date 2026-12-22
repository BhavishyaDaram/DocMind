"""Run the retrieval benchmark and export JSON + CSV.

Examples (from the repository root, with backend dependencies installed):

  # Needs no model at all: BM25 only, three chunk sizes
  python evaluation/scripts/run_benchmark.py --modes bm25 --chunk-sizes 500 800 1000 --embedding none --name bm25_chunk_sizes

  # Full comparison: baseline vector vs hybrid vs hybrid+rerank (downloads two Hugging Face models)
  python evaluation/scripts/run_benchmark.py --modes vector bm25 hybrid hybrid_rerank --chunk-sizes 800 --embedding huggingface --reranker cross_encoder --name modes_comparison

  # Also generate answers with Gemini to measure refusal accuracy (needs GEMINI_API_KEY)
  python evaluation/scripts/run_benchmark.py ... --with-answers
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.evaluation.runner import make_configs, run_benchmark  # noqa: E402
from app.rag.embeddings import FakeEmbedder, HuggingFaceEmbedder  # noqa: E402
from app.rag.generator import FakeLLM, GeminiLLM  # noqa: E402
from app.rag.reranker import CrossEncoderReranker, OverlapReranker  # noqa: E402

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset-dir", default=str(ROOT / "evaluation" / "dataset"))
    ap.add_argument("--modes", nargs="+", default=["bm25"], choices=["vector", "bm25", "hybrid", "hybrid_rerank"])
    ap.add_argument("--chunk-sizes", nargs="+", type=int, default=[800])
    ap.add_argument("--overlap-ratio", type=float, default=0.15)
    ap.add_argument("--top-k", type=int, default=4)
    ap.add_argument("--embedding", choices=["huggingface", "fake", "none"], default="none")
    ap.add_argument("--reranker", choices=["cross_encoder", "overlap", "none"], default="none")
    ap.add_argument("--with-answers", action="store_true", help="Generate answers with Gemini (refusal accuracy)")
    ap.add_argument("--name", default="benchmark")
    ap.add_argument("--out-dir", default=str(ROOT / "evaluation" / "reports"))
    args = ap.parse_args()

    embedder = {"huggingface": lambda: HuggingFaceEmbedder(EMBEDDING_MODEL), "fake": FakeEmbedder, "none": lambda: None}[args.embedding]()
    reranker = {"cross_encoder": lambda: CrossEncoderReranker(RERANKER_MODEL), "overlap": OverlapReranker, "none": lambda: None}[args.reranker]()
    llm = GeminiLLM(os.environ.get("GEMINI_API_KEY", ""), os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")) if args.with_answers else None

    configs = make_configs(args.modes, args.chunk_sizes, args.overlap_ratio, args.top_k)
    result = run_benchmark(args.dataset_dir, configs, embedder, reranker, llm)
    result["meta"]["created_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    result["meta"]["name"] = args.name

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.name}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    if result["summary"]:
        keys = list(dict.fromkeys(k for row in result["summary"] for k in row))
        with open(out / f"{args.name}_summary.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=keys)
            writer.writeheader()
            writer.writerows(result["summary"])
    for s in result["summary"]:
        print(f"{s['config']:<32} hit@1={s['hit_at_1']:.2f} hit@{s['top_k']}={s['hit_at_k']:.2f} "
              f"mrr={s['mrr']:.2f} passage_recall={s['passage_recall']:.2f} p50={s['latency_ms_p50']:.1f}ms")
    for s in result["skipped"]:
        print(f"SKIPPED {s['config']}: {s['reason']}")
    print(f"wrote {out / (args.name + '.json')}")


if __name__ == "__main__":
    main()
