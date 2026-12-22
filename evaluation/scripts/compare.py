"""Turn a benchmark JSON into markdown comparison tables.

  python evaluation/scripts/compare.py evaluation/reports/modes_comparison.json --baseline vector

Prints: (1) retrieval modes at each chunk size with deltas versus the baseline mode,
(2) chunk sizes for each mode, (3) hybrid before/after reranking. Deltas are percentage points.
With ~23 answerable questions one question is ~4.3 points: treat smaller differences as noise.
"""
import argparse
import json
from pathlib import Path


def row(s, base=None):
    cells = [s["mode"], str(s["chunk_size"]), f"{s['hit_at_1']:.2f}", f"{s['hit_at_k']:.2f}", f"{s['mrr']:.2f}",
             f"{s['passage_recall']:.2f}", f"{s['latency_ms_p50']:.1f}"]
    delta = "" if base is None else f"{(s['hit_at_k'] - base['hit_at_k']) * 100:+.1f}"
    return "| " + " | ".join(cells + [delta]) + " |"


def table(title, rows, header_delta):
    print(f"\n### {title}\n")
    print(f"| mode | chunk | hit@1 | hit@k | MRR | passage recall | p50 ms | {header_delta} |")
    print("|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--baseline", default="vector")
    args = ap.parse_args()
    data = json.loads(Path(args.report).read_text())
    summary = data["summary"]
    meta = data["meta"]
    print(f"Dataset: {meta['n_answerable']} answerable + {meta['n_unanswerable']} unanswerable questions; "
          f"embedding={meta['embedding']}, reranker={meta['reranker']}")
    for size in sorted({s["chunk_size"] for s in summary}):
        group = [s for s in summary if s["chunk_size"] == size]
        base = next((s for s in group if s["mode"] == args.baseline), None)
        table(f"Retrieval modes, chunk size {size}", [row(s, base) for s in group], f"Δ hit@k vs {args.baseline} (pts)")
        hybrid = next((s for s in group if s["mode"] == "hybrid"), None)
        rer = next((s for s in group if s["mode"] == "hybrid_rerank"), None)
        if hybrid and rer:
            table(f"Reranking before/after, chunk size {size}", [row(hybrid), row(rer, hybrid)], "Δ hit@k vs hybrid (pts)")
    for mode in sorted({s["mode"] for s in summary}):
        group = sorted((s for s in summary if s["mode"] == mode), key=lambda s: s["chunk_size"])
        if len(group) > 1:
            base = group[0]
            table(f"Chunk sizes, mode {mode}", [row(s, base) for s in group], f"Δ hit@k vs chunk {base['chunk_size']} (pts)")


if __name__ == "__main__":
    main()
