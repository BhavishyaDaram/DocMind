# Evaluation

```
evaluation/
  dataset/   qa_set.jsonl + docs/*.pdf  (see dataset/README.md: bundled data is a smoke test)
  scripts/   run_benchmark.py  run_ragas.py  compare.py  build_corpus.py  corpus.py
  reports/   JSON/CSV output of the runs
```

The reusable code (dataset loading, metrics, benchmark runner) lives in `backend/app/evaluation/`
so the API's Evaluation page and these scripts share one implementation.

## Metrics

| Metric | How it is computed | Needs LLM? |
|---|---|---|
| Hit@1, Hit@k | A retrieved chunk is from the source file and one of the question's answer pages | No |
| MRR | Mean of 1 / rank of the first hit | No |
| Passage recall | Best share of the expected passage's content words found in a single retrieved chunk (lexical proxy for context recall) | No |
| Refusal accuracy / false refusals | Does the answer contain the refusal sentence on unanswerable / answerable questions | Yes (Gemini) |
| Faithfulness, answer relevancy, context precision, context recall | RAGAS | Yes (Gemini judge + embeddings) |

Only answerable questions are scored for retrieval metrics. With 23 of them, one question is worth
about 4.3 percentage points: treat smaller differences as noise.

## Commands (from the repository root)

```bash
# No models needed: BM25 over several chunk sizes
python evaluation/scripts/run_benchmark.py --modes bm25 --chunk-sizes 500 800 1000 --embedding none --name bm25_chunk_sizes

# Baseline (vector) vs BM25 vs hybrid vs hybrid + cross-encoder rerank
python evaluation/scripts/run_benchmark.py --modes vector bm25 hybrid hybrid_rerank --chunk-sizes 800 \
    --embedding huggingface --reranker cross_encoder --name modes_comparison
python evaluation/scripts/compare.py evaluation/reports/modes_comparison.json --baseline vector

# Chunk-size comparison for one mode
python evaluation/scripts/run_benchmark.py --modes hybrid --chunk-sizes 400 600 800 1000 1500 \
    --embedding huggingface --name hybrid_chunk_sizes

# RAGAS (needs GEMINI_API_KEY; start with --limit 5 on the free tier)
python evaluation/scripts/run_ragas.py --mode hybrid_rerank --chunk-size 800 --limit 5 --sleep 4 --name ragas_trial
```

`compare.py` prints markdown tables with deltas versus a baseline mode, versus hybrid (for the
before/after reranking comparison), and versus the smallest chunk size.
