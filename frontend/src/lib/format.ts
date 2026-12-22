import type { Mode } from "./types";

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatDate(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime())
    ? iso
    : date.toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function formatLatency(ms: number): string {
  if (ms < 1000) return `${Math.round(ms)} ms`;
  return `${(ms / 1000).toFixed(1)} s`;
}

const MODE_LABELS: Record<Mode, string> = {
  vector: "Vector search",
  bm25: "Keyword (BM25)",
  hybrid: "Hybrid",
  hybrid_rerank: "Hybrid + Reranker",
};

export function formatMode(mode: Mode): string {
  return MODE_LABELS[mode] ?? mode;
}

export const pct = (value: number | null | undefined): string =>
  value == null ? "—" : `${(value * 100).toFixed(0)}%`;

export const fixed = (value: number | null | undefined, digits = 2): string =>
  value == null ? "—" : value.toFixed(digits);
