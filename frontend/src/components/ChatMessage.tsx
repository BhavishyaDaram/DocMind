import { useState, type ReactNode } from "react";
import { formatLatency, formatMode } from "../lib/format";
import type { QueryResponse } from "../lib/types";
import { CheckIcon, CopyIcon } from "./Icons";

export interface ChatItem {
  id: string;
  role: "user" | "assistant";
  text: string;
  response?: QueryResponse;
  error?: string;
}

interface Props {
  item: ChatItem;
  activeRank?: number;
  onCite: (messageId: string, rank: number) => void;
}

type Block =
  | { kind: "h"; text: string }
  | { kind: "p"; text: string }
  | { kind: "ul"; items: string[] }
  | { kind: "ol"; items: string[] };

const NO_ANSWER_PREFIX = "i could not find the answer in the document";

function parseBlocks(text: string): Block[] {
  const blocks: Block[] = [];
  let paragraph: string[] = [];

  const flushParagraph = () => {
    if (paragraph.length) {
      blocks.push({ kind: "p", text: paragraph.join(" ") });
      paragraph = [];
    }
  };

  for (const rawLine of text.replace(/\r\n/g, "\n").split("\n")) {
    const line = rawLine.trim();
    if (!line) {
      flushParagraph();
      continue;
    }

    const headingMatch = /^#{1,6}\s+(.*)$/.exec(line);
    const bulletMatch = /^[*-]\s+(.*)$/.exec(line);
    const numberedMatch = /^\d+[.)]\s+(.*)$/.exec(line);
    const lastBlock = blocks[blocks.length - 1];

    if (headingMatch) {
      flushParagraph();
      blocks.push({ kind: "h", text: headingMatch[1] });
    } else if (bulletMatch) {
      flushParagraph();
      if (lastBlock && lastBlock.kind === "ul") lastBlock.items.push(bulletMatch[1]);
      else blocks.push({ kind: "ul", items: [bulletMatch[1]] });
    } else if (numberedMatch) {
      flushParagraph();
      if (lastBlock && lastBlock.kind === "ol") lastBlock.items.push(numberedMatch[1]);
      else blocks.push({ kind: "ol", items: [numberedMatch[1]] });
    } else {
      paragraph.push(line);
    }
  }

  flushParagraph();
  return blocks;
}

function renderInline(
  text: string,
  item: ChatItem,
  activeRank: number | undefined,
  onCite: Props["onCite"],
  keyPrefix: string,
): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*|\[\d+(?:\s*,\s*\d+)*\])/g).map((part, index) => {
    const key = `${keyPrefix}-${index}`;

    if (part.length > 4 && part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={key} className="font-semibold text-text">
          {renderInline(part.slice(2, -2), item, activeRank, onCite, key)}
        </strong>
      );
    }

    const marker = /^\[(\d+(?:\s*,\s*\d+)*)\]$/.exec(part);
    if (!marker) return <span key={key}>{part}</span>;

    return (
      <span key={key} className="whitespace-nowrap">
        {marker[1].split(",").map((rawNum) => {
          const rank = Number(rawNum.trim());
          const known = item.response?.retrieved.some((chunk) => chunk.rank === rank);
          if (!known) return <span key={rank}>[{rank}]</span>;

          const citation = item.response?.citations.find((c) => c.n === rank);
          const page = citation?.page_number;
          const isActive = activeRank === rank;

          return (
            <button
              key={rank}
              type="button"
              onClick={() => onCite(item.id, rank)}
              aria-label={`Inspect source ${rank}${page ? `, page ${page}` : ""}`}
              className={`mx-0.5 inline-flex items-center rounded-md px-1.5 py-0.5 align-baseline text-xs font-semibold transition-colors ${
                isActive ? "bg-accent text-accent-ink" : "bg-accent/15 text-accent hover:bg-accent/25"
              }`}
            >
              {page ? `p.${page}` : `[${rank}]`}
            </button>
          );
        })}
      </span>
    );
  });
}

function AnswerBody({ item, activeRank, onCite }: Props) {
  const inline = (text: string, key: string) => renderInline(text, item, activeRank, onCite, key);

  return (
    <div className="space-y-3 text-[15px] leading-relaxed text-text">
      {parseBlocks(item.text).map((block, index) => {
        const key = `b${index}`;
        switch (block.kind) {
          case "h":
            return (
              <h3 key={key} className="pt-1 text-base font-semibold text-text">
                {inline(block.text, key)}
              </h3>
            );
          case "ul":
            return (
              <ul key={key} className="ml-5 list-disc space-y-1.5 marker:text-accent">
                {block.items.map((text, itemIndex) => (
                  <li key={`${key}-${itemIndex}`}>{inline(text, `${key}-${itemIndex}`)}</li>
                ))}
              </ul>
            );
          case "ol":
            return (
              <ol key={key} className="ml-5 list-decimal space-y-1.5 marker:text-accent">
                {block.items.map((text, itemIndex) => (
                  <li key={`${key}-${itemIndex}`}>{inline(text, `${key}-${itemIndex}`)}</li>
                ))}
              </ol>
            );
          default:
            return <p key={key}>{inline(block.text, key)}</p>;
        }
      })}
    </div>
  );
}

export default function ChatMessage({ item, activeRank, onCite }: Props) {
  const [copied, setCopied] = useState(false);

  if (item.role === "user") {
    return (
      <div className="reveal flex justify-end">
        <p className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-tr-sm border border-line bg-subtle px-4 py-2.5 text-sm leading-relaxed text-text">
          {item.text}
        </p>
      </div>
    );
  }

  if (item.error) {
    return (
      <div role="alert" className="reveal rounded-xl border border-err/35 bg-err/10 px-4 py-3 text-sm text-err">
        {item.error}
      </div>
    );
  }

  const response = item.response;
  const isUnanswerable = item.text.toLowerCase().includes(NO_ANSWER_PREFIX);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(item.text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      /* Clipboard access may be unavailable in restricted contexts. */
    }
  }

  return (
    <div className="reveal surface max-w-[68ch] space-y-3 p-4 sm:p-5">
      <AnswerBody item={item} activeRank={activeRank} onCite={onCite} />

      {isUnanswerable && (
        <p className="rounded-lg bg-subtle px-3 py-2 text-xs text-muted">
          No supporting answer appeared in the selected documents. Try rephrasing your question or expanding your document filter.
        </p>
      )}

      {response && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-2.5 text-xs text-muted">
          <span>
            {response.retrieved.length} {response.retrieved.length === 1 ? "passage" : "passages"} checked ·{" "}
            {formatMode(response.mode)} · {formatLatency(response.latency_ms)}
            {response.citations.length > 0 &&
              ` · ${response.citations.length} ${response.citations.length === 1 ? "citation" : "citations"}`}
          </span>
          <button
            type="button"
            onClick={() => void handleCopy()}
            className="inline-flex items-center gap-1 rounded px-2 py-1 text-xs font-medium text-muted transition-colors hover:bg-subtle hover:text-text"
            aria-label="Copy answer"
          >
            {copied ? <CheckIcon className="h-3.5 w-3.5 text-ok" /> : <CopyIcon className="h-3.5 w-3.5" />}
            <span>{copied ? "Copied" : "Copy"}</span>
          </button>
        </div>
      )}
    </div>
  );
}
