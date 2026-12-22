import { FormEvent, KeyboardEvent, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import ChatMessage, { ChatItem } from "../components/ChatMessage";
import ErrorBanner from "../components/ErrorBanner";
import EvidencePanel from "../components/EvidencePanel";
import { LibraryIcon, SendIcon } from "../components/Icons";
import Spinner from "../components/Spinner";
import { api, messageOf } from "../lib/api";
import { formatMode } from "../lib/format";
import type { Mode } from "../lib/types";
import { useAsync } from "../lib/useAsync";

const STARTER_PROMPTS = [
  "Summarize the main topics covered in these documents.",
  "What key terms, metrics, or methods are defined?",
  "What limitations or trade-offs are mentioned?",
];

const createId = () =>
  typeof crypto !== "undefined" && crypto.randomUUID ? crypto.randomUUID() : String(Date.now() + Math.random());

export default function Ask() {
  const [searchParams] = useSearchParams();
  const docs = useAsync(() => api.listDocuments());
  const meta = useAsync(() => api.meta());

  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [mode, setMode] = useState<Mode>();
  const [question, setQuestion] = useState(() => searchParams.get("q") ?? "");
  const [submitting, setSubmitting] = useState(false);
  const [messages, setMessages] = useState<ChatItem[]>([]);
  const [activeCitation, setActiveCitation] = useState<{ messageId: string; rank?: number }>();

  const sessionId = useRef(createId());
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const readyDocs = useMemo(() => docs.data?.filter((doc) => doc.status === "ready") ?? [], [docs.data]);
  const evidenceMessage =
    messages.find((msg) => msg.id === activeCitation?.messageId) ??
    [...messages].reverse().find((msg) => msg.response);

  useEffect(() => {
    const prefill = searchParams.get("q");
    if (prefill) setQuestion(prefill);
  }, [searchParams]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, submitting]);

  async function submitQuestion(rawText: string) {
    const text = rawText.trim();
    if (!text || submitting) return;

    const userMessage: ChatItem = { id: createId(), role: "user", text };
    setMessages((prev) => [...prev, userMessage]);
    setQuestion("");
    setSubmitting(true);

    try {
      const response = await api.ask({
        question: text,
        document_ids: selectedDocIds.length ? selectedDocIds : undefined,
        mode,
        session_id: sessionId.current,
      });
      const assistantMessage: ChatItem = {
        id: createId(),
        role: "assistant",
        text: response.answer,
        response,
      };
      setMessages((prev) => [...prev, assistantMessage]);
      setActiveCitation({ messageId: assistantMessage.id });
    } catch (err) {
      setMessages((prev) => [...prev, { id: createId(), role: "assistant", text: "", error: messageOf(err) }]);
    } finally {
      setSubmitting(false);
      inputRef.current?.focus();
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    void submitQuestion(question);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void submitQuestion(question);
    }
  }

  function toggleDocument(id: string) {
    setSelectedDocIds((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  }

  if (docs.loading && !docs.data) {
    return (
      <div className="mx-auto max-w-5xl py-10">
        <Spinner label="Loading your document library…" />
      </div>
    );
  }

  if (docs.error) {
    return (
      <div className="mx-auto max-w-3xl py-6">
        <ErrorBanner message={docs.error} onRetry={docs.reload} />
      </div>
    );
  }

  if (readyDocs.length === 0) {
    return (
      <div className="mx-auto max-w-md py-16">
        <div className="surface space-y-4 p-8 text-center">
          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-subtle text-accent">
            <LibraryIcon className="h-5 w-5" />
          </div>
          <div className="space-y-1.5">
            <h1 className="text-xl font-bold">Add a PDF to get started</h1>
            <p className="text-sm text-muted">
              DocMind answers strictly from the documents in your library. Upload at least one PDF first.
            </p>
          </div>
          <Link to="/library" className="btn btn-primary">
            Go to Library
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto grid max-w-6xl gap-6 lg:grid-cols-[minmax(0,1fr)_390px]">
      <section aria-label="Question and answer workspace" className="flex min-h-[75vh] min-w-0 flex-col">
        <header className="surface mb-5 space-y-3 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-lg font-bold tracking-tight">Ask your documents</h1>
              <p className="text-xs text-muted">
                Click any page chip in an answer to inspect the exact source passage.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <label className="flex items-center gap-2 text-xs text-muted">
                <span>Search mode</span>
                <select
                  className="field w-auto py-1.5 text-xs"
                  value={mode ?? meta.data?.default_mode ?? "hybrid_rerank"}
                  onChange={(event) => setMode(event.target.value as Mode)}
                >
                  {(meta.data?.retrieval_modes ?? (["hybrid_rerank"] as Mode[])).map((retrievalMode) => (
                    <option key={retrievalMode} value={retrievalMode}>
                      {formatMode(retrievalMode)}
                    </option>
                  ))}
                </select>
              </label>
              {messages.length > 0 && (
                <button
                  type="button"
                  className="btn btn-quiet px-2.5 py-1.5 text-xs"
                  onClick={() => {
                    setMessages([]);
                    setActiveCitation(undefined);
                  }}
                >
                  Clear
                </button>
              )}
            </div>
          </div>

          <fieldset className="flex flex-wrap items-center gap-1.5 pt-1">
            <legend className="sr-only">Filter documents to search</legend>
            <button
              type="button"
              aria-pressed={selectedDocIds.length === 0}
              onClick={() => setSelectedDocIds([])}
              className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                selectedDocIds.length === 0
                  ? "border-accent bg-accent/15 text-accent"
                  : "border-line text-muted hover:text-text"
              }`}
            >
              All documents ({readyDocs.length})
            </button>
            {readyDocs.map((doc) => {
              const selected = selectedDocIds.includes(doc.id);
              return (
                <button
                  key={doc.id}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => toggleDocument(doc.id)}
                  className={`max-w-[220px] truncate rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                    selected
                      ? "border-accent bg-accent/15 text-accent"
                      : "border-line text-muted hover:text-text"
                  }`}
                >
                  {doc.filename}
                </button>
              );
            })}
          </fieldset>
        </header>

        <div className="flex-1 space-y-5" aria-live="polite">
          {messages.length === 0 && (
            <div className="surface space-y-4 p-6">
              <div className="space-y-1">
                <h2 className="text-sm font-semibold">Ready when you are</h2>
                <p className="text-sm text-muted">
                  Ask anything about {selectedDocIds.length ? "your selected PDFs" : "your library"}. Answers stay
                  grounded in the indexed passages and refuse when information isn&apos;t present.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {STARTER_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => {
                      setQuestion(prompt);
                      inputRef.current?.focus();
                    }}
                    className="rounded-lg border border-line bg-subtle/60 px-3 py-1.5 text-left text-xs text-text transition-colors hover:border-accent/60 hover:bg-subtle"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message) => (
            <ChatMessage
              key={message.id}
              item={message}
              activeRank={activeCitation?.messageId === message.id ? activeCitation.rank : undefined}
              onCite={(messageId, rank) => setActiveCitation({ messageId, rank })}
            />
          ))}

          {submitting && (
            <div className="surface max-w-[68ch] p-4">
              <Spinner label="Searching passages and drafting a cited answer…" />
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form onSubmit={handleSubmit} className="sticky bottom-0 mt-5 bg-bg pb-2 pt-3">
          <div className="surface flex items-end gap-2 p-2">
            <label htmlFor="question-input" className="sr-only">
              Ask a question about your documents
            </label>
            <textarea
              ref={inputRef}
              id="question-input"
              rows={2}
              className="max-h-36 min-h-[44px] flex-1 resize-y bg-transparent px-2.5 py-2 text-sm text-text placeholder:text-muted focus:outline-none"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a question about your PDFs… (Enter to send, Shift+Enter for new line)"
              maxLength={2000}
              disabled={submitting}
            />
            <button
              type="submit"
              className="btn btn-primary shrink-0 self-end px-4 py-2.5"
              disabled={submitting || !question.trim()}
            >
              <SendIcon className="h-4 w-4" />
              <span>Ask</span>
            </button>
          </div>
        </form>
      </section>

      <EvidencePanel
        retrieved={evidenceMessage?.response?.retrieved}
        activeRank={evidenceMessage?.id === activeCitation?.messageId ? activeCitation?.rank : undefined}
      />
    </div>
  );
}
