import { useRef, useState } from "react";
import { api, messageOf } from "../lib/api";
import type { UploadResult } from "../lib/types";
import ErrorBanner from "./ErrorBanner";
import { CheckIcon, UploadIcon } from "./Icons";

interface Props {
  maxMb: number;
  maxFiles: number;
  onDone: () => void;
}

const RESULT_LABEL: Record<UploadResult["status"], string> = {
  ready: "Indexed and ready",
  duplicate: "Already in library",
  failed: "Could not be indexed",
  processing: "Indexing in progress",
};

export default function UploadZone({ maxMb, maxFiles, onDone }: Props) {
  const fileInput = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string>();
  const [results, setResults] = useState<UploadResult[]>([]);

  async function handleFiles(fileList: FileList | File[]) {
    const files = Array.from(fileList);
    if (!files.length) return;
    if (files.length > maxFiles) {
      setError(`You can upload up to ${maxFiles} PDFs at a time.`);
      return;
    }
    setUploading(true);
    setError(undefined);
    setResults([]);
    try {
      const uploadResults = await api.uploadDocuments(files);
      setResults(uploadResults);
      onDone();
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  }

  return (
    <section aria-labelledby="upload-title" className="space-y-3">
      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          void handleFiles(event.dataTransfer.files);
        }}
        className={`surface flex flex-col items-center gap-3 border-dashed px-6 py-9 text-center transition-colors ${
          dragging ? "border-accent bg-accent/5" : "hover:border-muted/60"
        }`}
      >
        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-subtle text-accent">
          <UploadIcon className="h-5 w-5" />
        </div>
        <div className="space-y-1">
          <h2 id="upload-title" className="text-base font-semibold">
            Upload PDFs to your library
          </h2>
          <p className="max-w-md text-sm text-muted">
            Drag and drop up to {maxFiles} files here, or browse from your computer ({maxMb} MB max per PDF).
          </p>
          <p className="text-xs text-muted">
            Works with text-based PDFs. Scanned image-only documents require OCR, which isn&apos;t supported yet.
          </p>
        </div>

        <input
          ref={fileInput}
          type="file"
          accept="application/pdf,.pdf"
          multiple
          hidden
          onChange={(event) => event.target.files && void handleFiles(event.target.files)}
        />
        <button
          type="button"
          className="btn btn-primary mt-1"
          disabled={uploading}
          onClick={() => fileInput.current?.click()}
        >
          {uploading ? "Reading and indexing…" : "Select PDF files"}
        </button>
      </div>

      {error && <ErrorBanner message={error} />}

      {results.length > 0 && (
        <ul className="surface divide-y divide-line text-sm" aria-live="polite">
          {results.map((result, index) => (
            <li key={`${result.filename}-${index}`} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
              <span className="min-w-0 truncate font-medium">{result.filename}</span>
              <span
                className={`inline-flex items-center gap-1.5 text-xs font-medium ${
                  result.status === "failed"
                    ? "text-err"
                    : result.status === "duplicate"
                      ? "text-muted"
                      : "text-ok"
                }`}
              >
                {result.status === "ready" && <CheckIcon className="h-3.5 w-3.5" />}
                {result.status === "failed" ? result.error ?? RESULT_LABEL.failed : RESULT_LABEL[result.status]}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
