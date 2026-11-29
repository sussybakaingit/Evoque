import { RotateCcw } from "lucide-react";

import { useJobPoller } from "../hooks/useJobPoller";
import type { NotesResponse } from "../types";

type StatusPollerProps = {
  jobId: string | null;
  onComplete: (notes: NotesResponse) => void;
  onRetry: () => void;
};

export function StatusPoller({ jobId, onComplete, onRetry }: StatusPollerProps) {
  const { status, error } = useJobPoller(jobId, onComplete);

  if (!jobId) {
    return null;
  }

  const progress = status?.progress ?? 0;
  const label = error ?? status?.stage_message ?? "Waiting in queue...";

  return (
    <section className="rounded-lg border border-zinc-200 bg-white p-4 shadow-panel">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="text-sm font-semibold text-zinc-900">Job status</h2>
        <span className="rounded-md bg-amber-100 px-2 py-1 text-xs font-medium text-amber-900">
          {status?.status ?? "queued"}
        </span>
      </div>
      <div className="h-2 overflow-hidden rounded-md bg-zinc-100">
        <div
          className="h-full rounded-md bg-emerald-500 transition-all duration-500"
          style={{ width: `${Math.max(0, Math.min(100, progress))}%` }}
        />
      </div>
      <p className={`mt-3 text-sm ${error ? "text-rose-700" : "text-zinc-600"}`}>{label}</p>
      {status?.status === "failed" ? (
        <button
          className="mt-4 flex h-9 items-center justify-center gap-2 rounded-md border border-zinc-300 px-3 text-sm font-medium text-zinc-800 transition hover:bg-zinc-100"
          type="button"
          onClick={onRetry}
        >
          <RotateCcw size={15} aria-hidden="true" />
          Retry
        </button>
      ) : null}
    </section>
  );
}
