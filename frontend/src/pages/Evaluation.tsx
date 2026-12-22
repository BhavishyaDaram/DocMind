import { useEffect, useState } from "react";
import ErrorBanner from "../components/ErrorBanner";
import Spinner from "../components/Spinner";
import { api, messageOf } from "../lib/api";
import { fixed, formatDate, formatMode, pct } from "../lib/format";
import type { EvalRun, Mode } from "../lib/types";
import { useAsync } from "../lib/useAsync";

const EVAL_MODES: { id: Mode; label: string; needsModels: boolean }[] = [
  { id: "bm25", label: "Keyword (BM25)", needsModels: false },
  { id: "vector", label: "Vector search", needsModels: true },
  { id: "hybrid", label: "Hybrid (RRF)", needsModels: true },
  { id: "hybrid_rerank", label: "Hybrid + Reranker", needsModels: true },
];

function ResultTable({ run }: { run: EvalRun }) {
  if (run.status === "running") {
    return (
      <div className="surface p-5">
        <Spinner label="Benchmark in progress… results will appear automatically once complete." />
      </div>
    );
  }

  if (run.status === "failed") {
    return <ErrorBanner message={run.error_message ?? "The benchmark run could not be completed."} />;
  }

  const rows = run.results?.summary ?? [];
  const skipped = run.results?.skipped ?? [];
  const showRefusal = rows.some((row) => row.refusal_accuracy != null);

  return (
    <div className="space-y-3">
      {rows.length > 0 && (
        <div className="surface overflow-x-auto">
          <table className="w-full min-w-[660px] text-left text-sm">
            <thead className="border-b border-line bg-subtle/40 text-xs uppercase tracking-wider text-muted">
              <tr>
                <th className="px-4 py-3 font-semibold">Retrieval mode</th>
                <th className="px-4 py-3 font-semibold">Chunk size</th>
                <th className="px-4 py-3 font-semibold">Hit@1</th>
                <th className="px-4 py-3 font-semibold">Hit@k</th>
                <th className="px-4 py-3 font-semibold">MRR</th>
                <th className="px-4 py-3 font-semibold">Passage recall</th>
                <th className="px-4 py-3 font-semibold">Median latency</th>
                {showRefusal && <th className="px-4 py-3 font-semibold">Refusal acc.</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-line tabular-nums">
              {rows.map((row) => (
                <tr key={row.config} className="hover:bg-subtle/30">
                  <td className="px-4 py-3 font-medium">{formatMode(row.mode)}</td>
                  <td className="px-4 py-3">{row.chunk_size}</td>
                  <td className="px-4 py-3">{pct(row.hit_at_1)}</td>
                  <td className="px-4 py-3">{pct(row.hit_at_k)}</td>
                  <td className="px-4 py-3">{fixed(row.mrr)}</td>
                  <td className="px-4 py-3">{pct(row.passage_recall)}</td>
                  <td className="px-4 py-3">{fixed(row.latency_ms_p50, 1)} ms</td>
                  {showRefusal && <td className="px-4 py-3">{pct(row.refusal_accuracy)}</td>}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {skipped.map((entry) => (
        <p key={entry.config} className="rounded-lg border border-warn/30 bg-warn/10 px-3.5 py-2 text-xs text-warn">
          Skipped {entry.config}: {entry.reason}.
        </p>
      ))}

      {rows.length > 0 && run.results && (
        <p className="text-xs leading-relaxed text-muted">
          Scored across {run.results.meta.n_answerable} answerable questions. With this sample size, each single question
          shifts a rate by roughly {(100 / Math.max(run.results.meta.n_answerable, 1)).toFixed(1)} percentage points.
        </p>
      )}
    </div>
  );
}

export default function Evaluation() {
  const dataset = useAsync(() => api.evalDataset());
  const runs = useAsync(() => api.evalRuns());

  const [modes, setModes] = useState<Mode[]>(["bm25"]);
  const [chunkSizesInput, setChunkSizesInput] = useState("800");
  const [topK, setTopK] = useState(4);
  const [includeAnswers, setIncludeAnswers] = useState(false);
  const [starting, setStarting] = useState(false);
  const [formError, setFormError] = useState<string>();
  const [selectedRunId, setSelectedRunId] = useState<string>();

  const hasRunning = runs.data?.some((run) => run.status === "running") ?? false;
  const { reload: reloadRuns } = runs;

  useEffect(() => {
    if (!hasRunning) return;
    const timer = setInterval(reloadRuns, 3000);
    return () => clearInterval(timer);
  }, [hasRunning, reloadRuns]);

  const activeRun = runs.data?.find((run) => run.id === selectedRunId) ?? runs.data?.[0];

  async function startBenchmark() {
    const parsedSizes = chunkSizesInput
      .split(",")
      .map((item) => Number(item.trim()))
      .filter((num) => Number.isInteger(num) && num >= 100 && num <= 4000);

    if (!modes.length) {
      setFormError("Select at least one retrieval mode to benchmark.");
      return;
    }
    if (!parsedSizes.length) {
      setFormError("Enter one or more chunk sizes between 100 and 4000 characters, separated by commas.");
      return;
    }

    setFormError(undefined);
    setStarting(true);
    try {
      const created = await api.startEval({
        modes,
        chunk_sizes: parsedSizes,
        top_k: topK,
        include_answers: includeAnswers,
      });
      setSelectedRunId(created.id);
      reloadRuns();
    } catch (err) {
      setFormError(messageOf(err));
    } finally {
      setStarting(false);
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      <header className="space-y-1.5">
        <h1 className="text-2xl font-bold tracking-tight">Retrieval evaluation</h1>
        <p className="max-w-[65ch] text-sm leading-relaxed text-muted">
          Compare retrieval modes and chunk sizes against the isolated benchmark dataset. Your uploaded library is never modified.
        </p>
      </header>

      <section aria-labelledby="ds-title" className="surface p-5">
        <h2 id="ds-title" className="text-base font-semibold">
          Benchmark dataset
        </h2>
        {dataset.error && (
          <div className="mt-3">
            <ErrorBanner message={dataset.error} onRetry={dataset.reload} />
          </div>
        )}
        {dataset.loading && !dataset.data && (
          <div className="mt-3">
            <Spinner label="Inspecting benchmark dataset…" />
          </div>
        )}
        {dataset.data && (
          <div className="mt-3 space-y-3">
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="rounded-full bg-subtle px-3 py-1 font-medium">
                {dataset.data.n_questions} total questions
              </span>
              <span className="rounded-full bg-ok/15 px-3 py-1 font-medium text-ok">
                {dataset.data.n_answerable} answerable
              </span>
              <span className="rounded-full bg-subtle px-3 py-1 font-medium text-muted">
                {dataset.data.n_unanswerable} unanswerable (refusal checks)
              </span>
            </div>
            <p className="text-xs text-muted">
              Source documents: {dataset.data.documents.join(", ") || "None found"}
            </p>
            {dataset.data.problems.map((problem) => (
              <p key={problem} className="text-xs text-err">
                {problem}
              </p>
            ))}
          </div>
        )}
      </section>

      <section aria-labelledby="run-title" className="surface space-y-5 p-5">
        <div>
          <h2 id="run-title" className="text-base font-semibold">
            Configure a benchmark run
          </h2>
          <p className="mt-0.5 text-xs text-muted">
            BM25 runs instantly with no model downloads; semantic modes load the configured embedding and reranker models.
          </p>
        </div>

        <fieldset className="flex flex-wrap gap-x-5 gap-y-2.5">
          <legend className="mb-2 text-xs font-medium text-muted">Retrieval modes</legend>
          {EVAL_MODES.map((item) => (
            <label key={item.id} className="flex cursor-pointer items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={modes.includes(item.id)}
                onChange={(event) =>
                  setModes((current) =>
                    event.target.checked ? [...current, item.id] : current.filter((modeId) => modeId !== item.id),
                  )
                }
              />
              <span>{item.label}</span>
              {item.needsModels && <span className="text-xs text-muted">(loads models)</span>}
            </label>
          ))}
        </fieldset>

        <div className="grid gap-4 sm:grid-cols-3">
          <label className="text-sm">
            <span className="mb-1.5 block text-xs font-medium text-muted">Chunk sizes (characters)</span>
            <input
              className="field"
              value={chunkSizesInput}
              onChange={(event) => setChunkSizesInput(event.target.value)}
              placeholder="500, 800, 1000"
            />
          </label>
          <label className="text-sm">
            <span className="mb-1.5 block text-xs font-medium text-muted">Top passages kept (k)</span>
            <select
              className="field"
              value={topK}
              onChange={(event) => setTopK(Number(event.target.value))}
            >
              {[1, 2, 3, 4, 5, 6, 8, 10].map((val) => (
                <option key={val} value={val}>
                  {val}
                </option>
              ))}
            </select>
          </label>
          <label className="flex cursor-pointer items-end gap-2 pb-2 text-sm">
            <input
              type="checkbox"
              checked={includeAnswers}
              onChange={(event) => setIncludeAnswers(event.target.checked)}
            />
            <span className="text-xs leading-snug text-muted">
              Generate answers with Gemini to score refusal accuracy
            </span>
          </label>
        </div>

        {formError && <ErrorBanner message={formError} />}

        <button
          type="button"
          className="btn btn-primary"
          disabled={starting || hasRunning}
          onClick={() => void startBenchmark()}
        >
          {starting ? "Starting benchmark…" : hasRunning ? "Benchmark running…" : "Run benchmark"}
        </button>
      </section>

      <section aria-labelledby="res-title" className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="res-title" className="text-base font-semibold">
            Benchmark results
          </h2>
          {runs.data && runs.data.length > 0 && (
            <label className="flex items-center gap-2 text-xs text-muted">
              <span>Run</span>
              <select
                className="field w-auto py-1.5 text-xs"
                value={activeRun?.id}
                onChange={(event) => setSelectedRunId(event.target.value)}
              >
                {runs.data.map((run) => (
                  <option key={run.id} value={run.id}>
                    {formatDate(run.created_at)} · {run.config.modes.join(", ")} ({run.status})
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>

        {runs.error && <ErrorBanner message={runs.error} onRetry={runs.reload} />}
        {runs.loading && !runs.data && (
          <div className="surface p-5">
            <Spinner label="Loading previous runs…" />
          </div>
        )}
        {runs.data && runs.data.length === 0 && (
          <p className="surface px-4 py-8 text-center text-sm text-muted">
            No benchmark runs yet. Configure a run above to compare retrieval quality.
          </p>
        )}
        {activeRun && <ResultTable run={activeRun} />}
      </section>
    </div>
  );
}
