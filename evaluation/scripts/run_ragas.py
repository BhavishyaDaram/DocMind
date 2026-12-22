"""Score the full pipeline with RAGAS (faithfulness, answer relevancy, context precision, context recall).

Needs real models and a Gemini key, so it is NOT run in CI. Example:

  export GEMINI_API_KEY=...
  python evaluation/scripts/run_ragas.py --mode hybrid_rerank --chunk-size 800 --name ragas_hybrid_rerank

Writes evaluation/reports/<name>.json containing per-question scores and means.
Free-tier Gemini limits apply: use --limit for a quick trial and --sleep to pace requests.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.evaluation.dataset import corpus_pdfs, load_dataset, validate_dataset  # noqa: E402
from app.evaluation.ragas_eval import collect_samples, score_with_ragas  # noqa: E402
from app.rag.embeddings import HuggingFaceEmbedder  # noqa: E402
from app.rag.generator import GeminiLLM  # noqa: E402
from app.rag.pipeline import RAGPipeline  # noqa: E402
from app.rag.reranker import CrossEncoderReranker  # noqa: E402
from app.rag.retriever import Retriever  # noqa: E402
from app.rag.vector_store import InMemoryVectorStore  # noqa: E402

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset-dir", default=str(ROOT / "evaluation" / "dataset"))
    ap.add_argument("--mode", default="hybrid_rerank", choices=["vector", "bm25", "hybrid", "hybrid_rerank"])
    ap.add_argument("--chunk-size", type=int, default=800)
    ap.add_argument("--top-k", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="Only score the first N answerable questions")
    ap.add_argument("--sleep", type=float, default=0.0, help="Seconds to wait between questions")
    ap.add_argument("--name", default="ragas")
    args = ap.parse_args()

    key = os.environ.get("GEMINI_API_KEY", "")
    model = os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")
    items = load_dataset(args.dataset_dir)
    problems = validate_dataset(items, args.dataset_dir)
    if problems:
        sys.exit("Invalid dataset: " + "; ".join(problems))
    answerable = [i for i in items if i.answerable]
    answerable = answerable[: args.limit] if args.limit else answerable

    embedder = HuggingFaceEmbedder(EMBEDDING_MODEL)
    retriever = Retriever(InMemoryVectorStore(), embedder, CrossEncoderReranker("cross-encoder/ms-marco-MiniLM-L-6-v2"))
    pipeline = RAGPipeline(retriever, embedder, lambda: GeminiLLM(key, model), args.chunk_size,
                           int(args.chunk_size * 0.15), args.mode, args.top_k)
    for pdf in corpus_pdfs(args.dataset_dir):
        pipeline.ingest_pdf(pdf, pdf.stem, pdf.name)

    samples = []
    for item in answerable:
        samples += collect_samples(pipeline, [item], args.mode, args.top_k)
        time.sleep(args.sleep)
    result = score_with_ragas(samples, key, model, EMBEDDING_MODEL)
    result["meta"] = {"mode": args.mode, "chunk_size": args.chunk_size, "top_k": args.top_k,
                      "n_questions": len(samples), "gemini_model": model}
    out = ROOT / "evaluation" / "reports" / f"{args.name}.json"
    out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(json.dumps(result["means"], indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
