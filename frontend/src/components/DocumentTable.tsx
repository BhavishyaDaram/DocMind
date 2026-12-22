import { useState } from "react";
import { formatBytes, formatDate } from "../lib/format";
import type { DocumentOut } from "../lib/types";
import { FilePdfIcon } from "./Icons";
import StatusBadge from "./StatusBadge";

interface Props {
  docs: DocumentOut[];
  onDelete: (id: string) => Promise<void>;
}

export default function DocumentTable({ docs, onDelete }: Props) {
  const [confirmingId, setConfirmingId] = useState<string>();
  const [deletingId, setDeletingId] = useState<string>();

  async function handleDelete(id: string) {
    setDeletingId(id);
    try {
      await onDelete(id);
    } finally {
      setDeletingId(undefined);
      setConfirmingId(undefined);
    }
  }

  return (
    <div className="surface overflow-x-auto">
      <table className="w-full min-w-[660px] text-left text-sm">
        <thead className="border-b border-line bg-subtle/40 text-xs uppercase tracking-wider text-muted">
          <tr>
            <th className="px-4 py-3 font-semibold">Document</th>
            <th className="px-4 py-3 font-semibold">Pages</th>
            <th className="px-4 py-3 font-semibold">Passages</th>
            <th className="px-4 py-3 font-semibold">Size</th>
            <th className="px-4 py-3 font-semibold">Added</th>
            <th className="px-4 py-3 font-semibold">Status</th>
            <th className="px-4 py-3 text-right font-semibold">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {docs.map((doc) => (
            <tr key={doc.id} className="transition-colors hover:bg-subtle/30">
              <td className="max-w-[280px] px-4 py-3.5">
                <div className="flex items-center gap-2.5">
                  <FilePdfIcon className="h-4 w-4 shrink-0 text-muted" />
                  <span className="truncate font-medium">{doc.filename}</span>
                </div>
                {doc.error_message && <p className="mt-1 pl-6 text-xs text-err">{doc.error_message}</p>}
              </td>
              <td className="px-4 py-3.5 tabular-nums text-muted">{doc.page_count ?? "—"}</td>
              <td className="px-4 py-3.5 tabular-nums text-muted">{doc.chunk_count || "—"}</td>
              <td className="px-4 py-3.5 tabular-nums text-muted">{formatBytes(doc.size_bytes)}</td>
              <td className="px-4 py-3.5 text-muted">{formatDate(doc.created_at)}</td>
              <td className="px-4 py-3.5">
                <StatusBadge status={doc.status} />
              </td>
              <td className="px-4 py-3.5 text-right">
                {confirmingId === doc.id ? (
                  <span className="inline-flex items-center gap-2">
                    <button
                      type="button"
                      className="btn btn-danger px-2.5 py-1 text-xs"
                      disabled={deletingId === doc.id}
                      onClick={() => void handleDelete(doc.id)}
                    >
                      {deletingId === doc.id ? "Removing…" : "Remove"}
                    </button>
                    <button
                      type="button"
                      className="btn btn-quiet px-2.5 py-1 text-xs"
                      disabled={deletingId === doc.id}
                      onClick={() => setConfirmingId(undefined)}
                    >
                      Cancel
                    </button>
                  </span>
                ) : (
                  <button
                    type="button"
                    className="btn btn-quiet px-2.5 py-1 text-xs"
                    onClick={() => setConfirmingId(doc.id)}
                    aria-label={`Remove ${doc.filename}`}
                  >
                    Remove
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
