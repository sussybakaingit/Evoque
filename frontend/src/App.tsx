import { useCallback, useState } from "react";

import { InputPanel } from "./components/InputPanel";
import { PianoKeyboard } from "./components/PianoKeyboard";
import { StatusPoller } from "./components/StatusPoller";
import { SynthesiaCanvas } from "./components/SynthesiaCanvas";
import { WHITE_KEY_COUNT } from "./keyboard";
import type { JobAcceptedResponse, NotesResponse } from "./types";

function EmptyStage() {
  const width = WHITE_KEY_COUNT * 16;

  return (
    <section className="rounded-lg border border-zinc-200 bg-white shadow-panel">
      <div className="border-b border-zinc-200 px-4 py-3">
        <h2 className="text-base font-semibold text-zinc-950">Tutorial</h2>
        <p className="text-sm text-zinc-500">Ready</p>
      </div>
      <div className="stage-scrollbar overflow-x-auto bg-zinc-950">
        <div style={{ width }}>
          <div className="flex h-[460px] items-center justify-center bg-zinc-950">
            <div className="h-3 w-24 rounded-md bg-emerald-400" />
          </div>
          <PianoKeyboard activePitches={[]} width={width} />
        </div>
      </div>
      <div className="h-[65px] border-t border-zinc-200" />
    </section>
  );
}

export default function App() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [result, setResult] = useState<NotesResponse | null>(null);

  const handleJobCreated = useCallback((job: JobAcceptedResponse) => {
    setJobId(job.job_id);
    setResult(null);
  }, []);

  const handleComplete = useCallback((notes: NotesResponse) => {
    setResult(notes);
  }, []);

  const handleRetry = useCallback(() => {
    setJobId(null);
    setResult(null);
  }, []);

  return (
    <div className="min-h-screen bg-zinc-100 text-zinc-950">
      <header className="border-b border-zinc-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
          <div>
            <h1 className="text-xl font-bold">Reelkeys</h1>
            <p className="text-sm text-zinc-500">Local piano transcription</p>
          </div>
          <span className="rounded-md bg-emerald-100 px-2 py-1 text-xs font-semibold text-emerald-800">
            localhost
          </span>
        </div>
      </header>

      <main className="mx-auto grid max-w-7xl gap-5 px-4 py-5 sm:px-6 lg:grid-cols-[360px_minmax(0,1fr)] lg:px-8">
        <aside className="space-y-4">
          <InputPanel onJobCreated={handleJobCreated} />
          <StatusPoller jobId={jobId} onComplete={handleComplete} onRetry={handleRetry} />
        </aside>
        <div>{result ? <SynthesiaCanvas result={result} /> : <EmptyStage />}</div>
      </main>
    </div>
  );
}
