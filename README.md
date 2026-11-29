# Reelkeys

Turn piano clips from TikTok, Reels, YouTube, or local files into a Synthesia-style falling-notes tutorial — running entirely on your machine.

Paste a link or upload a short clip, wait for transcription, then play along with the original audio, download the MIDI, and adjust sync if the notes drift slightly.

# Demo Video

https://github.com/user-attachments/assets/00a31163-f7db-41d5-8dcb-80e077446e8a

## What you need

- **Python 3.11+**
- **Node.js 20+**
- **Redis** — job queue and status storage
- **ffmpeg** — audio extraction

On macOS with Homebrew:

```bash
brew install redis ffmpeg
brew services start redis
```

## Quick start

```bash
chmod +x scripts/setup.sh scripts/dev.sh
./scripts/setup.sh
./scripts/dev.sh
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173).
The API will be available at [http://127.0.0.1:8000/api/v1/health](http://127.0.0.1:8000/api/v1/health).

The first transcription run downloads the Basic Pitch model weights (~50 MB). CPU inference on a 30–60 second solo piano clip typically takes 1–2 minutes.

## Manual start

If you prefer separate terminals:

```bash
# Terminal 1 — API
cd backend
source .venv/bin/activate
uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2 — Worker
cd backend
source .venv/bin/activate
celery -A worker worker --loglevel=info

# Terminal 3 — Frontend
cd frontend
npm run dev
```

Copy `.env.example` to `.env` and adjust if needed.

## Usage

1. **Paste a link** from TikTok, Instagram, or YouTube — or **upload** MP4, MOV, MP3, or WAV.
2. Wait for the job to finish (progress bar in the sidebar).
3. **Play** the tutorial synced to the **original extracted audio**.
4. Use the **Sync** slider (±500 ms) if notes and audio are slightly off.
5. **Download MIDI** to edit in MuseScore, GarageBand, or similar.

## Limits (by design)

Reelkeys is built for **short local jobs**:

- Clips up to **3 minutes** (`MAX_DURATION_SECONDS=180`)
- Uploads up to **100 MB**
- Job results expire after **1 hour** (`JOB_TTL_SECONDS=3600`)

Best results come from **solo piano** recordings without heavy backing tracks or voiceover.

## Basic Pitch tuning

Transcription accuracy is controlled by Basic Pitch inference settings in `backend/pipeline/basic_pitch_settings.py`.

**Presets** (set `BASIC_PITCH_PRESET` in `.env`):

| Preset | Use case |
|--------|----------|
| `balanced` | **Default.** Higher thresholds and longer minimum note length to cut false positives |
| `sensitive` | Previous Reelkeys defaults — detects more notes, including spurious ones |
| `strict` | Noisy clips — most conservative thresholds |

**Parameter sweep** — override any single knob without changing the preset base:

```bash
BASIC_PITCH_PRESET=balanced
BASIC_PITCH_ONSET_THRESHOLD=0.62
BASIC_PITCH_FRAME_THRESHOLD=0.42
BASIC_PITCH_MINIMUM_NOTE_LENGTH=100
```

| Variable | Effect when increased |
|----------|------------------------|
| `BASIC_PITCH_ONSET_THRESHOLD` | Fewer note onsets (less ghost notes) |
| `BASIC_PITCH_FRAME_THRESHOLD` | Fewer sustained false notes |
| `BASIC_PITCH_MINIMUM_NOTE_LENGTH` | Drops very short detections (ms) |
| `BASIC_PITCH_MELODIA_TRICK` | Helps monophonic melody (`true`/`false`) |
| `BASIC_PITCH_MULTIPLE_PITCH_BENDS` | Usually `false` for piano |

Restart the Celery worker after changing `.env` values.

**Sustain merge:** repeated presses on held notes are merged in post-processing when the same pitch re-triggers within 120 ms (see `NOTE_MERGE_GAP_SECONDS` in `postprocessor.py`).

## API

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/health` | Health check (Redis + ffmpeg) |
| `POST /api/v1/jobs/link` | Submit a social URL |
| `POST /api/v1/jobs/upload` | Upload a media file |
| `GET /api/v1/jobs/{id}/status` | Poll job progress |
| `GET /api/v1/jobs/{id}/notes` | Get transcribed notes JSON |
| `GET /api/v1/jobs/{id}/audio` | Stream extracted WAV |
| `GET /api/v1/jobs/{id}/midi` | Download MIDI file |

## Project layout

```
backend/          FastAPI API + Celery worker + ML pipeline
frontend/         React/Vite UI with canvas piano roll
scripts/          setup.sh and dev.sh for local development
data/             Optional local workspace (gitignored uploads)
```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Redis is unavailable` | Run `redis-cli ping` — start Redis if it fails |
| `ffmpeg: missing` | Install ffmpeg and restart the API |
| `No piano notes detected` | Try a cleaner solo piano clip |
| `Clip is too long` | Trim to under 3 minutes |
| TikTok/Instagram URL fails | Download the clip manually and upload instead |
| First run is slow | Basic Pitch is downloading model weights |

## How it works

1. **Download / ingest** media via yt-dlp or direct upload
2. **Extract** mono 22.05 kHz WAV with ffmpeg
3. **Transcribe** with [Spotify Basic Pitch](https://github.com/spotify/basic-pitch)
4. **Post-process** notes (confidence filter and sustained-note cleanup)
5. **Render** falling notes in the browser, synced to the saved audio
