import { Link } from "react-router-dom";
import DocumentTable from "../components/DocumentTable";
import ErrorBanner from "../components/ErrorBanner";
import { AskIcon, FilePdfIcon } from "../components/Icons";
import Spinner from "../components/Spinner";
import UploadZone from "../components/UploadZone";
import { api } from "../lib/api";
import { useAsync } from "../lib/useAsync";

export default function Library() {
  const docs = useAsync(() => api.listDocuments());
  const meta = useAsync(() => api.meta());

  const readyDocs = docs.data?.filter((doc) => doc.status === "ready") ?? [];
  const totalPassages = readyDocs.reduce((sum, doc) => sum + doc.chunk_count, 0);

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-2xl font-bold tracking-tight">Library</h1>
          <p className="text-sm text-muted">
            PDFs are split into page-grounded passages and indexed for keyword and semantic search.
          </p>
        </div>
        {readyDocs.length > 0 && (
          <Link to="/ask" className="btn btn-primary">
            <AskIcon className="h-4 w-4" />
            <span>Ask these documents</span>
          </Link>
        )}
      </header>

      {meta.error && <ErrorBanner message={meta.error} onRetry={meta.reload} />}

      <UploadZone
        maxMb={meta.data?.max_upload_mb ?? 25}
        maxFiles={meta.data?.max_files_per_request ?? 5}
        onDone={docs.reload}
      />

      <section aria-labelledby="docs-title" className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 id="docs-title" className="text-base font-semibold">
            Indexed documents
          </h2>
          {docs.data && docs.data.length > 0 && (
            <p className="text-xs text-muted">
              {readyDocs.length} ready · {totalPassages.toLocaleString()} passages
            </p>
          )}
        </div>

        {docs.error && <ErrorBanner message={docs.error} onRetry={docs.reload} />}
        {docs.loading && !docs.data && (
          <div className="surface p-6">
            <Spinner label="Loading your document library…" />
          </div>
        )}
        {docs.data && docs.data.length === 0 && (
          <div className="surface flex flex-col items-center gap-2 px-6 py-10 text-center">
            <FilePdfIcon className="h-6 w-6 text-muted" />
            <p className="text-sm font-medium">No documents uploaded yet</p>
            <p className="max-w-sm text-xs text-muted">
              Upload one or more PDF files above to make them searchable in the Ask workspace.
            </p>
          </div>
        )}
        {docs.data && docs.data.length > 0 && (
          <DocumentTable
            docs={docs.data}
            onDelete={async (id) => {
              await api.deleteDocument(id);
              docs.reload();
            }}
          />
        )}
      </section>
    </div>
  );
}
