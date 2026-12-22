import { useEffect, useRef } from "react";
import { fixed } from "../lib/format";
import type { RetrievedChunk } from "../lib/types";
import { FilePdfIcon } from "./Icons";

interface Props {
  retrieved: RetrievedChunk[] | undefined;
  activeRank?: number;
}

export default function EvidencePanel({ retrieved, activeRank }: Props) {
  const cardRefs = useRef<Record<number, HTMLElement | null>>({});

  useEffect(() => {
    if (activeRank != null) {
      cardRefs.current[activeRank]?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }, [activeRank]);

  const count = retrieved?.length ?? 0;

  return (
    <aside
      aria-label="Source evidence"
      className="surface flex max-h-[calc(100vh-5rem)] flex-col overflow-hidden lg:sticky lg:top-6"
    >
      <header className="flex items-center justify-between gap-3 border-b border-line px-4 py-3.5">
        <div>
          <h2 className="text-sm font-semibold">Source evidence</h2>
          <p className="text-xs text-muted">Excerpts retrieved from your PDFs</p>
        </div>
        {count > 0 && (
          <span className="rounded-full bg-subtle px-2.5 py-0.5 text-xs font-medium text-muted">
            {count} {count === 1 ? "passage" : "passages"}
          </span>
        )}
      </header>

      <div className="flex-1 space-y-3 overflow-y-auto p-3.5">
        {count === 0 ? (
          <div className="flex flex-col items-center gap-2 px-3 py-10 text-center">
            <FilePdfIcon className="h-5 w-5 text-muted" />
            <p className="text-sm font-medium text-text">No passages selected yet</p>
            <p className="max-w-[28ch] text-xs leading-relaxed text-muted">
              Ask a question to inspect the exact document excerpts and page numbers used to write the answer.
            </p>
          </div>
        ) : (
          retrieved!.map((chunk) => {
            const isHighlighted = activeRank === chunk.rank;
            return (
              <article
                key={chunk.chunk_id}
                ref={(element) => {
                  cardRefs.current[chunk.rank] = element;
                }}
                className={`rounded-lg border p-3.5 transition-shadow ${
                  isHighlighted
                    ? "border-accent bg-paper text-paper-text ring-2 ring-accent/40"
                    : "border-line/70 bg-paper text-paper-text"
                }`}
              >
                <div className="mb-2 flex items-center justify-between gap-2 font-sans text-xs">
                  <span className="truncate font-semibold">
                    [{chunk.rank}] {chunk.source} · p.{chunk.page_number}
                  </span>
                  {chunk.cited ? (
                    <span className="shrink-0 rounded-full bg-emerald-600/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">
                      Cited
                    </span>
                  ) : (
                    <span className="shrink-0 text-[11px] opacity-70">Score {fixed(chunk.score, 3)}</span>
                  )}
                </div>
                <p className="whitespace-pre-wrap font-serif text-[13.5px] leading-relaxed">{chunk.text}</p>
              </article>
            );
          })
        )}
      </div>
    </aside>
  );
}
