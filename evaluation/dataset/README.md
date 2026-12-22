# Benchmark dataset

`qa_set.jsonl` holds 28 questions (23 answerable, 5 that the documents cannot answer) over
`docs/rag_field_notes.pdf`, a 6-page document written for this project.

## Read this before quoting any number from it

This corpus is a **smoke test**, not a quality benchmark. Its wording overlaps heavily with the
questions and each page covers a different topic, so even plain keyword search scores 100% on
it (see `../reports/`). It proves the evaluation harness, metrics and API work end to end. It
cannot show that hybrid retrieval or reranking helps, because there is no headroom.

For results you can put on a resume, build a benchmark from **your own PDFs**:

1. Put 2-3 PDFs you know well in `docs/` (under 5 MB each).
2. Write 20-30 questions in your own words. Avoid copying the sentence from the PDF, so
   keyword overlap is low and semantic retrieval has something to win.
3. Include at least 5 questions the documents cannot answer.
4. Add one line per question to `qa_set.jsonl`:

```json
{"id": "q01", "type": "factual", "question": "...", "reference_answer": "...",
 "source": "my.pdf", "pages": [3, 4], "expected_passage": "exact phrase from page 3 or 4"}
```

`type` is `factual`, `explain` or `unanswerable` (unanswerable rows use `null` / `[]`).
Page numbers are 1-based. `expected_passage` must appear verbatim on a listed page
(whitespace and case are ignored). Check your file with:

```bash
cd backend && python -m pytest tests/test_eval_dataset.py
```

Never edit questions after seeing results just to improve the numbers.

## Regenerating the bundled corpus

`python evaluation/scripts/build_corpus.py` rebuilds the PDF and `qa_set.jsonl` from
`evaluation/scripts/corpus.py` and fails if any expected passage is not on its claimed page.
