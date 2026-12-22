import { Link } from "react-router-dom";
import ErrorBanner from "../components/ErrorBanner";
import { AskIcon, LibraryIcon, SearchIcon } from "../components/Icons";
import Spinner from "../components/Spinner";
import StatusBadge from "../components/StatusBadge";
import { api } from "../lib/api";
import { formatDate, formatLatency, formatMode } from "../lib/format";
import { useAsync } from "../lib/useAsync";

export default function Dashboard() {
  const ready = useAsync(() => api.ready());
  const meta = useAsync(() => api.meta());
  const docs = useAsync(() => api.listDocuments());
  const history = useAsync(() => api.history(6));

  const readyDocs = docs.data?.filter((doc) => doc.status === "ready") ?? [];
  const totalPassages = readyDocs.reduce((sum, doc) => sum + doc.chunk_count, 0);

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1.5">
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">Workspace overview</h1>
          <p className="max-w-[60ch] text-sm leading-relaxed text-muted">
            Upload your PDFs, ask questions in plain language, and trace every claim back to its source page.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {readyDocs.length > 0 ? (
            <Link to="/ask" className="btn btn-primary">
              <AskIcon className="h-4 w-4" />
              <span>Ask a question</span>
            </Link>
          ) : (
            <Link to="/library" className="btn btn-primary">
              <LibraryIcon className="h-4 w-4" />
              <span>Upload your first PDF</span>
            </Link>
          )}
        </div>
      </header>

      <div aria-live="polite">
        {ready.error ? (
          <ErrorBanner message={ready.error} onRetry={ready.reload} />
        ) : ready.data ? (
          <div className="surface flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-sm">
            <div className="flex items-center gap-2.5">
              <span
                className={`h-2 w-2 rounded-full ${
                  ready.data.status === "ok" && meta.data?.llm_configured !== false ? "bg-ok" : "bg-warn"
                }`}
                aria-hidden="true"
              />
              <span className="font-medium">
                {ready.data.status !== "ok"
                  ? "Backend degraded"
                  : meta.data && !meta.data.llm_configured
                    ? "API connected — Gemini API key required to generate answers"
                    : "API connected and ready"}
              </span>
            </div>
            {meta.data && (
              <span className="text-xs text-muted">
                Default search: {formatMode(meta.data.default_mode)} · Top {meta.data.top_k} passages
              </span>
            )}
          </div>
        ) : (
          <div className="surface px-4 py-3">
            <Spinner label="Checking backend connection…" />
          </div>
        )}
      </div>

      <section aria-label="Workspace metrics" className="grid gap-4 sm:grid-cols-3">
        <div className="surface p-4">
          <p className="text-xs font-medium text-muted">Ready documents</p>
          <p className="mt-1.5 text-2xl font-bold tabular-nums">{docs.data ? readyDocs.length : "—"}</p>
          <p className="mt-1 text-xs text-muted">
            {docs.data ? `${docs.data.length} total uploaded` : "Loading library…"}
          </p>
        </div>

        <div className="surface p-4">
          <p className="text-xs font-medium text-muted">Indexed passages</p>
          <p className="mt-1.5 text-2xl font-bold tabular-nums">
            {docs.data ? totalPassages.toLocaleString() : "—"}
          </p>
          <p className="mt-1 text-xs text-muted">Page-scoped text chunks</p>
        </div>

        <div className="surface p-4">
          <p className="text-xs font-medium text-muted">Recent queries</p>
          <p className="mt-1.5 text-2xl font-bold tabular-nums">{history.data ? history.data.length : "—"}</p>
          <p className="mt-1 text-xs text-muted">
            {meta.data ? `Mode: ${formatMode(meta.data.default_mode)}` : "Loading configuration…"}
          </p>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section aria-labelledby="idx-title" className="surface flex flex-col p-5">
          <div className="flex items-center justify-between gap-3">
            <h2 id="idx-title" className="text-base font-semibold">
              Document library
            </h2>
            {docs.data && docs.data.length > 0 && (
              <Link to="/library" className="text-xs font-semibold text-accent hover:underline">
                Manage all
              </Link>
            )}
          </div>

          {docs.error && (
            <div className="mt-4">
              <ErrorBanner message={docs.error} onRetry={docs.reload} />
            </div>
          )}
          {docs.loading && !docs.data && (
            <div className="mt-4">
              <Spinner label="Loading your documents…" />
            </div>
          )}
          {docs.data && docs.data.length === 0 && (
            <div className="mt-4 flex flex-1 flex-col items-start justify-center gap-3 rounded-lg border border-dashed border-line bg-subtle/40 p-5">
              <p className="text-sm font-medium">Your library is empty</p>
              <p className="text-xs leading-relaxed text-muted">
                Add one or more PDF files to index their pages and start asking grounded questions.
              </p>
              <Link to="/library" className="btn btn-primary px-3 py-1.5 text-xs">
                Go to Library
              </Link>
            </div>
          )}
          {docs.data && docs.data.length > 0 && (
            <ul className="mt-4 divide-y divide-line text-sm">
              {docs.data.slice(0, 5).map((doc) => (
                <li key={doc.id} className="flex items-center justify-between gap-3 py-2.5">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{doc.filename}</p>
                    <p className="text-xs text-muted">
                      {doc.page_count != null ? `${doc.page_count} pages` : "Pending"} · {doc.chunk_count} passages
                    </p>
                  </div>
                  <StatusBadge status={doc.status} />
                </li>
              ))}
            </ul>
          )}
        </section>

        <section aria-labelledby="recent-title" className="surface flex flex-col p-5">
          <div className="flex items-center justify-between gap-3">
            <h2 id="recent-title" className="text-base font-semibold">
              Recent questions
            </h2>
            {readyDocs.length > 0 && (
              <Link to="/ask" className="text-xs font-semibold text-accent hover:underline">
                Open Ask
              </Link>
            )}
          </div>

          {history.error && (
            <div className="mt-4">
              <ErrorBanner message={history.error} onRetry={history.reload} />
            </div>
          )}
          {history.loading && !history.data && (
            <div className="mt-4">
              <Spinner label="Loading recent questions…" />
            </div>
          )}
          {history.data && history.data.length === 0 && (
            <div className="mt-4 flex flex-1 flex-col items-start justify-center gap-2 rounded-lg border border-dashed border-line bg-subtle/40 p-5">
              <SearchIcon className="h-4 w-4 text-muted" />
              <p className="text-sm font-medium">No questions asked yet</p>
              <p className="text-xs leading-relaxed text-muted">
                Questions you ask in the workspace will appear here with their search mode and response time.
              </p>
            </div>
          )}
          {history.data && history.data.length > 0 && (
            <ul className="mt-4 divide-y divide-line text-sm">
              {history.data.map((entry) => (
                <li key={entry.id} className="py-2.5">
                  <Link
                    to={`/ask?q=${encodeURIComponent(entry.question)}`}
                    className="group block rounded-md transition-colors hover:text-accent"
                  >
                    <p className="truncate font-medium group-hover:underline">{entry.question}</p>
                    <p className="mt-0.5 text-xs text-muted">
                      {formatDate(entry.created_at)} · {formatMode(entry.retrieval_mode)} ·{" "}
                      {formatLatency(entry.latency_ms)}
                    </p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
