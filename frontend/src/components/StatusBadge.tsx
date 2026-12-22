import type { DocStatus } from "../lib/types";

const STATUS_STYLE: Record<DocStatus, { badge: string; dot: string; label: string }> = {
  ready: {
    badge: "bg-ok/15 text-ok",
    dot: "bg-ok",
    label: "Ready",
  },
  processing: {
    badge: "bg-warn/15 text-warn",
    dot: "bg-warn",
    label: "Indexing",
  },
  failed: {
    badge: "bg-err/15 text-err",
    dot: "bg-err",
    label: "Failed",
  },
};

export default function StatusBadge({ status }: { status: DocStatus }) {
  const style = STATUS_STYLE[status];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${style.badge}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} aria-hidden="true" />
      {style.label}
    </span>
  );
}
