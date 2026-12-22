export type DocStatus = "processing" | "ready" | "failed";
export type Mode = "vector" | "bm25" | "hybrid" | "hybrid_rerank";

export interface DocumentOut {
  id: string;
  filename: string;
  size_bytes: number;
  page_count: number | null;
  chunk_count: number;
  status: DocStatus;
  error_message: string | null;
  created_at: string;
}

export interface UploadResult {
  filename: string;
  status: "ready" | "duplicate" | "failed" | "processing";
  document: DocumentOut | null;
  error_code: string | null;
  error: string | null;
}

export interface Citation {
  n: number;
  document_id: string;
  source: string;
  page_number: number;
  chunk_id: string;
}

export interface RetrievedChunk {
  rank: number;
  chunk_id: string;
  document_id: string;
  source: string;
  page_number: number;
  score: number;
  text: string;
  cited: boolean;
}

export interface QueryResponse {
  query_id: number;
  answer: string;
  citations: Citation[];
  retrieved: RetrievedChunk[];
  mode: Mode;
  latency_ms: number;
}

export interface QueryLog {
  id: number;
  session_id: string | null;
  question: string;
  answer: string;
  retrieval_mode: Mode;
  latency_ms: number;
  created_at: string;
}

export interface Meta {
  retrieval_modes: Mode[];
  default_mode: Mode;
  top_k: number;
  max_upload_mb: number;
  max_files_per_request: number;
  llm_configured: boolean;
}

export interface Ready {
  status: "ok" | "degraded";
  checks: Record<string, string>;
}

export interface DatasetInfo {
  n_questions: number;
  n_answerable: number;
  n_unanswerable: number;
  documents: string[];
  problems: string[];
}

export interface EvalSummaryRow {
  config: string;
  mode: Mode;
  chunk_size: number;
  top_k: number;
  n_questions: number;
  hit_at_1: number;
  hit_at_k: number;
  mrr: number;
  passage_recall: number;
  latency_ms_p50: number;
  refusal_accuracy?: number | null;
  false_refusal_rate?: number | null;
}

export interface EvalResults {
  meta: { n_answerable: number; n_unanswerable: number; embedding: string | null; reranker: string | null; llm: string | null };
  summary: EvalSummaryRow[];
  skipped: { config: string; reason: string }[];
}

export interface EvalRun {
  id: string;
  status: "running" | "completed" | "failed";
  config: { modes: Mode[]; chunk_sizes: number[]; top_k: number; include_answers: boolean };
  results: EvalResults | null;
  error_message: string | null;
  created_at: string;
  finished_at: string | null;
}
