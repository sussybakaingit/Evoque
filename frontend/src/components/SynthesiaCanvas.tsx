import { Download, Pause, Play, RotateCcw } from "lucide-react";
import { ChangeEvent, useEffect, useMemo, useRef, useState } from "react";

import { getJobMidiUrl } from "../api";
import { useAudioPlayer } from "../hooks/useAudioPlayer";
import {
  getKeyboardLayout,
  getNoteColor,
  PIANO_HIGH,
  PIANO_LOW,
  WHITE_KEY_COUNT,
} from "../keyboard";
import type { NoteEvent, NotesResponse } from "../types";
import { PianoKeyboard } from "./PianoKeyboard";

const PIXELS_PER_SECOND = 120;
const KEYBOARD_HEIGHT = 80;
const NOTE_ZONE_HEIGHT = 460;
const MIN_WHITE_KEY_WIDTH = 15;

type SynthesiaCanvasProps = {
  result: NotesResponse;
};

function formatTime(seconds: number): string {
  const safeSeconds = Math.max(0, Math.floor(seconds));
  const minutes = Math.floor(safeSeconds / 60)
    .toString()
    .padStart(2, "0");
  const remainder = (safeSeconds % 60).toString().padStart(2, "0");
  return `${minutes}:${remainder}`;
}

function getActivePitches(notes: NoteEvent[], noteTime: number): number[] {
  return notes
    .filter((note) => noteTime >= note.start_time && noteTime <= note.start_time + note.duration)
    .map((note) => note.pitch);
}

export function SynthesiaCanvas({ result }: SynthesiaCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const shellRef = useRef<HTMLDivElement | null>(null);
  const [containerWidth, setContainerWidth] = useState(0);
  const stageWidth = Math.max(containerWidth, WHITE_KEY_COUNT * MIN_WHITE_KEY_WIDTH);
  const {
    currentTime,
    noteTime,
    isPlaying,
    speed,
    offsetMs,
    play,
    pause,
    stop,
    seek,
    setSpeed,
    setOffsetMs,
  } = useAudioPlayer(result.job_id, result.duration_seconds);
  const activePitches = useMemo(
    () => getActivePitches(result.notes, noteTime),
    [noteTime, result.notes],
  );

  useEffect(() => {
    if (!shellRef.current) {
      return undefined;
    }

    const observer = new ResizeObserver(([entry]) => {
      setContainerWidth(entry.contentRect.width);
    });
    observer.observe(shellRef.current);

    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || stageWidth <= 0) {
      return;
    }

    const dpr = window.devicePixelRatio || 1;
    canvas.width = stageWidth * dpr;
    canvas.height = NOTE_ZONE_HEIGHT * dpr;
    canvas.style.width = `${stageWidth}px`;
    canvas.style.height = `${NOTE_ZONE_HEIGHT}px`;

    const ctx = canvas.getContext("2d");
    if (!ctx) {
      return;
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, stageWidth, NOTE_ZONE_HEIGHT);

    const gradient = ctx.createLinearGradient(0, 0, 0, NOTE_ZONE_HEIGHT);
    gradient.addColorStop(0, "#27272a");
    gradient.addColorStop(0.55, "#18181b");
    gradient.addColorStop(1, "#0f766e");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, stageWidth, NOTE_ZONE_HEIGHT);

    const layout = getKeyboardLayout(stageWidth);
    const keyByPitch = new Map(layout.map((key) => [key.pitch, key]));

    ctx.save();
    ctx.globalAlpha = 0.22;
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 1;
    for (const key of layout) {
      if (!key.isBlack && key.pitch % 12 === 0) {
        ctx.beginPath();
        ctx.moveTo(key.x, 0);
        ctx.lineTo(key.x, NOTE_ZONE_HEIGHT);
        ctx.stroke();
      }
    }
    ctx.restore();

    ctx.save();
    ctx.strokeStyle = "#fef3c7";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, NOTE_ZONE_HEIGHT - 1);
    ctx.lineTo(stageWidth, NOTE_ZONE_HEIGHT - 1);
    ctx.stroke();
    ctx.restore();

    for (const note of result.notes) {
      if (note.pitch < PIANO_LOW || note.pitch > PIANO_HIGH) {
        continue;
      }

      const key = keyByPitch.get(note.pitch);
      if (!key) {
        continue;
      }

      const bottom = NOTE_ZONE_HEIGHT - (note.start_time - noteTime) * PIXELS_PER_SECOND;
      const height = Math.max(6, note.duration * PIXELS_PER_SECOND);
      const top = bottom - height;

      if (bottom < 0 || top > NOTE_ZONE_HEIGHT) {
        continue;
      }

      const isActive =
        noteTime >= note.start_time && noteTime <= note.start_time + note.duration;
      const pad = key.isBlack ? 1 : 2;
      const x = key.x + pad;
      const width = Math.max(4, key.width - pad * 2);
      const color = getNoteColor(note.pitch);

      ctx.save();
      ctx.globalAlpha = isActive ? 0.98 : 0.78;
      ctx.fillStyle = color;
      ctx.shadowColor = isActive ? "#ffffff" : color;
      ctx.shadowBlur = isActive ? 14 : 5;
      ctx.beginPath();
      ctx.roundRect(x, top, width, height, 4);
      ctx.fill();

      if (isActive) {
        ctx.globalAlpha = 1;
        ctx.shadowBlur = 0;
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 2;
        ctx.stroke();
      }

      ctx.restore();
    }
  }, [noteTime, result.notes, stageWidth]);

  const handleScrub = (event: ChangeEvent<HTMLInputElement>) => {
    seek(Number(event.target.value));
  };

  return (
    <section className="rounded-lg border border-zinc-200 bg-white shadow-panel">
      <div className="border-b border-zinc-200 px-4 py-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-zinc-950">Tutorial</h2>
            <p className="text-sm text-zinc-500">
              {result.note_count} notes · {Math.round(result.tempo_bpm)} BPM · original audio
            </p>
          </div>
          <div className="text-sm font-medium tabular-nums text-zinc-700">
            {formatTime(currentTime)} / {formatTime(result.duration_seconds)}
          </div>
        </div>
      </div>

      <div ref={shellRef} className="stage-scrollbar overflow-x-auto bg-zinc-950">
        <div style={{ width: stageWidth }}>
          <canvas ref={canvasRef} className="block" />
          <PianoKeyboard activePitches={activePitches} width={stageWidth} height={KEYBOARD_HEIGHT} />
        </div>
      </div>

      <div className="space-y-3 border-t border-zinc-200 px-4 py-3">
        <label className="flex items-center gap-3 text-sm text-zinc-700">
          <span className="w-12 font-medium">Seek</span>
          <input
            className="w-full accent-emerald-600"
            max={result.duration_seconds}
            min={0}
            step={0.05}
            type="range"
            value={currentTime}
            onChange={handleScrub}
          />
        </label>

        <div className="flex flex-wrap items-center gap-3">
          <button
            className="flex h-10 min-w-24 items-center justify-center gap-2 rounded-md bg-emerald-600 px-4 text-sm font-semibold text-white transition hover:bg-emerald-700"
            type="button"
            onClick={isPlaying ? pause : play}
          >
            {isPlaying ? <Pause size={17} aria-hidden="true" /> : <Play size={17} aria-hidden="true" />}
            {isPlaying ? "Pause" : "Play"}
          </button>
          <button
            className="flex h-10 items-center justify-center rounded-md border border-zinc-300 px-3 text-zinc-700 transition hover:bg-zinc-100"
            type="button"
            aria-label="Restart"
            onClick={stop}
          >
            <RotateCcw size={17} aria-hidden="true" />
          </button>
          <a
            className="flex h-10 items-center justify-center gap-2 rounded-md border border-zinc-300 px-3 text-sm font-medium text-zinc-800 transition hover:bg-zinc-100"
            download={`reelkeys-${result.job_id}.mid`}
            href={getJobMidiUrl(result.job_id)}
          >
            <Download size={17} aria-hidden="true" />
            MIDI
          </a>
          <label className="flex min-w-40 flex-1 items-center gap-3 text-sm text-zinc-700">
            <span className="font-medium">Speed</span>
            <input
              className="w-full accent-emerald-600"
              min={0.5}
              max={2}
              step={0.1}
              type="range"
              value={speed}
              onChange={(event) => setSpeed(Number(event.target.value))}
            />
            <span className="w-10 text-right tabular-nums">{speed.toFixed(1)}x</span>
          </label>
          <label className="flex min-w-52 flex-1 items-center gap-3 text-sm text-zinc-700">
            <span className="font-medium">Sync</span>
            <input
              className="w-full accent-emerald-600"
              min={-500}
              max={500}
              step={10}
              type="range"
              value={offsetMs}
              onChange={(event) => setOffsetMs(Number(event.target.value))}
            />
            <span className="w-14 text-right tabular-nums">{offsetMs}ms</span>
          </label>
        </div>
      </div>
    </section>
  );
}
