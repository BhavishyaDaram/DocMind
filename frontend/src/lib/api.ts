import type {
  DatasetInfo, DocumentOut, EvalRun, Meta, Mode, QueryLog, QueryResponse, Ready, UploadResult,
} from "./types";

// Set VITE_API_URL at build time. The localhost fallback only exists for `npm run dev`.
const BASE = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, init);
  } catch {
    throw new ApiError(0, "network_error", `Cannot reach the DocMind API at ${BASE}. Is the backend running?`);
  }
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    const err = body?.error;
    const message = err?.message ?? (typeof body?.detail === "string" ? body.detail : `Request failed (${res.status}).`);
    throw new ApiError(res.status, err?.code ?? "http_error", message);
  }
  return body as T;
}

const json = (method: string, data: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(data),
});

export const api = {
  meta: () => request<Meta>("/api/meta"),
  ready: () => request<Ready>("/health/ready"),
  listDocuments: () => request<DocumentOut[]>("/api/documents"),
  deleteDocument: (id: string) => request<void>(`/api/documents/${id}`, { method: "DELETE" }),
  uploadDocuments: async (files: File[]) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return (await request<{ results: UploadResult[] }>("/api/documents", { method: "POST", body: form })).results;
  },
  ask: (q: { question: string; document_ids?: string[]; mode?: Mode; session_id?: string }) =>
    request<QueryResponse>("/api/query", json("POST", q)),
  history: (limit = 20) => request<QueryLog[]>(`/api/query/history?limit=${limit}`),
  evalDataset: () => request<DatasetInfo>("/api/evaluation/dataset"),
  startEval: (body: { modes: Mode[]; chunk_sizes: number[]; top_k: number; include_answers: boolean }) =>
    request<EvalRun>("/api/evaluation/runs", json("POST", body)),
  evalRuns: () => request<EvalRun[]>("/api/evaluation/runs"),
};

export const messageOf = (e: unknown): string => (e instanceof Error ? e.message : "Something went wrong.");
