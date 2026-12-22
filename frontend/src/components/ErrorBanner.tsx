import { AlertIcon } from "./Icons";

export default function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-err/35 bg-err/10 px-4 py-3 text-sm"
    >
      <div className="flex items-start gap-2.5 text-err">
        <AlertIcon className="mt-0.5 h-4 w-4 shrink-0" />
        <p className="leading-snug">{message}</p>
      </div>
      {onRetry && (
        <button type="button" className="btn btn-quiet shrink-0 py-1.5 text-xs" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}
