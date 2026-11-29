import { ChangeEvent, DragEvent, FormEvent, useMemo, useState } from "react";
import { Link2, Loader2, Upload } from "lucide-react";

import { getApiErrorMessage, submitLink, submitUpload } from "../api";
import type { JobAcceptedResponse } from "../types";

type InputPanelProps = {
  onJobCreated: (job: JobAcceptedResponse) => void;
};

type InputMode = "link" | "upload";

const MAX_UPLOAD_BYTES = 100 * 1024 * 1024;
const MAX_DURATION_SECONDS = 180;
const SUPPORTED_DOMAINS = ["tiktok.com", "instagram.com", "youtube.com", "youtu.be"];
const ACCEPTED_TYPES = "video/mp4,video/quicktime,audio/mpeg,audio/wav,audio/x-wav";

function isSupportedUrl(value: string): boolean {
  try {
    const url = new URL(value);
    const host = url.hostname.toLowerCase().replace(/^www\./, "");
    return SUPPORTED_DOMAINS.some((domain) => host === domain || host.endsWith(`.${domain}`));
  } catch {
    return false;
  }
}

function formatFileSize(bytes: number): string {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  }
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export function InputPanel({ onJobCreated }: InputPanelProps) {
  const [mode, setMode] = useState<InputMode>("link");
  const [url, setUrl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const urlError = useMemo(() => {
    if (mode !== "link" || url.trim().length === 0) {
      return null;
    }
    if (!url.trim().startsWith("http")) {
      return "Enter a full URL.";
    }
    if (!isSupportedUrl(url.trim())) {
      return "Supported: TikTok, Instagram, YouTube.";
    }
    return null;
  }, [mode, url]);

  const chooseFile = (nextFile: File | null) => {
    setError(null);
    if (!nextFile) {
      setFile(null);
      return;
    }
    if (nextFile.size > MAX_UPLOAD_BYTES) {
      setFile(null);
      setError("File too large. Max size is 100MB.");
      return;
    }
    setFile(nextFile);
  };

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    chooseFile(event.target.files?.[0] ?? null);
  };

  const handleDrop = (event: DragEvent<HTMLLabelElement>) => {
    event.preventDefault();
    chooseFile(event.dataTransfer.files?.[0] ?? null);
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    if (mode === "link" && (urlError || !url.trim())) {
      setError(urlError ?? "Enter a link.");
      return;
    }
    if (mode === "upload" && !file) {
      setError("Choose a file.");
      return;
    }

    setIsSubmitting(true);
    try {
      const job =
        mode === "link"
          ? await submitLink(url.trim())
          : await submitUpload(file as File);
      onJobCreated(job);
    } catch (submitError) {
      setError(getApiErrorMessage(submitError));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <section className="rounded-lg border border-zinc-200 bg-white p-4 shadow-panel">
      <form className="space-y-4" onSubmit={handleSubmit}>
        <div className="grid grid-cols-2 gap-1 rounded-lg bg-zinc-100 p-1">
          <button
            aria-pressed={mode === "link"}
            className={`flex h-10 items-center justify-center gap-2 rounded-md text-sm font-medium transition ${
              mode === "link" ? "bg-white text-zinc-950 shadow-sm" : "text-zinc-600 hover:text-zinc-950"
            }`}
            type="button"
            onClick={() => setMode("link")}
          >
            <Link2 size={16} aria-hidden="true" />
            Paste link
          </button>
          <button
            aria-pressed={mode === "upload"}
            className={`flex h-10 items-center justify-center gap-2 rounded-md text-sm font-medium transition ${
              mode === "upload" ? "bg-white text-zinc-950 shadow-sm" : "text-zinc-600 hover:text-zinc-950"
            }`}
            type="button"
            onClick={() => setMode("upload")}
          >
            <Upload size={16} aria-hidden="true" />
            Upload file
          </button>
        </div>

        {mode === "link" ? (
          <label className="block space-y-2">
            <span className="text-sm font-medium text-zinc-700">Link</span>
            <input
              className="h-11 w-full rounded-md border border-zinc-300 bg-white px-3 text-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
              placeholder="https://..."
              value={url}
              onChange={(event) => {
                setUrl(event.target.value);
                setError(null);
              }}
            />
            {urlError ? <span className="block text-sm text-rose-600">{urlError}</span> : null}
          </label>
        ) : (
          <label
            className="flex min-h-36 cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed border-zinc-300 bg-zinc-50 px-4 py-6 text-center transition hover:border-emerald-500 hover:bg-emerald-50"
            onDragOver={(event) => event.preventDefault()}
            onDrop={handleDrop}
          >
            <Upload className="mb-3 text-emerald-600" size={28} aria-hidden="true" />
            <span className="text-sm font-medium text-zinc-800">
              {file ? file.name : "Drop or browse"}
            </span>
            <span className="mt-1 text-xs text-zinc-500">
              {file ? formatFileSize(file.size) : "MP4, MOV, MP3, WAV · up to 3 min"}
            </span>
            <input className="sr-only" type="file" accept={ACCEPTED_TYPES} onChange={handleFileChange} />
          </label>
        )}

        {error ? <div className="rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</div> : null}

        <p className="text-xs text-zinc-500">
          Solo piano clips up to {Math.floor(MAX_DURATION_SECONDS / 60)} minutes work best.
        </p>

        <button
          className="flex h-11 w-full items-center justify-center gap-2 rounded-md bg-zinc-950 px-4 text-sm font-semibold text-white transition hover:bg-zinc-800 disabled:cursor-not-allowed disabled:bg-zinc-400"
          disabled={isSubmitting}
          type="submit"
        >
          {isSubmitting ? <Loader2 className="animate-spin" size={17} aria-hidden="true" /> : null}
          Generate tutorial
        </button>
      </form>
    </section>
  );
}
