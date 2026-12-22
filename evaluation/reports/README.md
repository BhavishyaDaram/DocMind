# Reports

| File | What it is |
|---|---|
| `bm25_chunk_sizes.json`, `bm25_chunk_sizes_summary.csv` | BM25-only retrieval on the bundled smoke-test corpus at 5 chunk sizes. **Actually run** (it needs no model). Every configuration scores 100% hit rate, which shows the corpus is too easy to separate configurations. |

Not yet produced, because they need Hugging Face models, a Gemini key and network access that
were unavailable when this project was written:

* `modes_comparison.json`: vector vs BM25 vs hybrid vs hybrid + rerank
* `ragas_*.json`: RAGAS faithfulness, answer relevancy, context precision, context recall

Generate them on your machine (see the README) and commit the output. Do not quote scores
that are not in this folder.
