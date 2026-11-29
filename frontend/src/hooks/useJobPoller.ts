import { useEffect, useRef, useState } from "react";

import { fetchJobStatus, fetchNotes, getApiErrorMessage } from "../api";
import type { JobStatusResponse, NotesResponse } from "../types";

type UseJobPollerResult = {
  status: JobStatusResponse | null;
  error: string | null;
};

export function useJobPoller(
  jobId: string | null,
  onComplete: (notes: NotesResponse) => void,
): UseJobPollerResult {
  const [status, setStatus] = useState<JobStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const terminalHandled = useRef(false);

  useEffect(() => {
    if (!jobId) {
      setStatus(null);
      setError(null);
      terminalHandled.current = false;
      return undefined;
    }

    let cancelled = false;
    let intervalId: number | undefined;

    const poll = async () => {
      try {
        const nextStatus = await fetchJobStatus(jobId);
        if (cancelled) {
          return;
        }

        setStatus(nextStatus);
        setError(null);

        if (nextStatus.status === "done" && !terminalHandled.current) {
          terminalHandled.current = true;
          window.clearInterval(intervalId);
          const notes = await fetchNotes(jobId);
          if (!cancelled) {
            onComplete(notes);
          }
        }

        if (nextStatus.status === "failed") {
          terminalHandled.current = true;
          window.clearInterval(intervalId);
          setError(nextStatus.error ?? nextStatus.stage_message);
        }
      } catch (pollError) {
        if (!cancelled) {
          setError(getApiErrorMessage(pollError));
        }
      }
    };

    terminalHandled.current = false;
    poll();
    intervalId = window.setInterval(poll, 2000);

    return () => {
      cancelled = true;
      window.clearInterval(intervalId);
    };
  }, [jobId, onComplete]);

  return { status, error };
}
