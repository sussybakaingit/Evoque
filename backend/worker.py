from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import tempfile
from typing import Any

from celery import Celery
import redis

from config import get_settings
from job_outputs import remove_job_outputs, save_job_outputs
from pipeline.downloader import download_video
from pipeline.duration import assert_within_duration
from pipeline.extractor import extract_audio
from pipeline.postprocessor import build_note_events, get_duration_seconds, get_tempo_bpm
from pipeline.transcriber import transcribe


settings = get_settings()

app = Celery("reelkeys", broker=settings.redis_url, backend=settings.redis_url)
app.conf.update(
    task_track_started=True,
    result_expires=settings.job_ttl_seconds,
    worker_concurrency=settings.celery_concurrency,
)

r = redis.Redis.from_url(settings.redis_url, decode_responses=True)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _job_key(job_id: str) -> str:
    return f"job:{job_id}"


def get_job_data(job_id: str) -> dict[str, Any] | None:
    raw = r.get(_job_key(job_id))
    if raw is None:
        return None
    return json.loads(raw)


def set_status(
    job_id: str,
    status: str,
    progress: int,
    message: str,
    extra: dict[str, Any] | None = None,
    error: str | None = None,
) -> dict[str, Any]:
    existing = get_job_data(job_id) or {}
    terminal = status in {"done", "failed"}
    data = {
        **existing,
        "job_id": job_id,
        "status": status,
        "progress": progress,
        "stage_message": message,
        "created_at": existing.get("created_at") or _utc_now(),
        "completed_at": _utc_now() if terminal else None,
        "error": error,
    }

    if extra:
        data.update(extra)

    r.set(_job_key(job_id), json.dumps(data), ex=settings.job_ttl_seconds)
    return data


def delete_upload_source(source: str) -> None:
    source_path = Path(source)
    try:
        source_path.relative_to(settings.temp_dir)
    except ValueError:
        return
    try:
        source_path.unlink(missing_ok=True)
    except OSError:
        pass


@app.task(bind=True, max_retries=2)
def run_pipeline(self, job_id: str, source: str, source_type: str) -> None:
    """
    source is a URL for source_type=="link", or an absolute upload file path for source_type=="upload".
    """
    tmp_dir = tempfile.mkdtemp(prefix=f"{job_id}-", dir=settings.temp_dir)

    try:
        if source_type == "link":
            set_status(job_id, "downloading", 10, "Downloading video...")
            media_path = download_video(source, tmp_dir)
        else:
            media_path = source

        set_status(job_id, "extracting", 30, "Extracting audio...")
        wav_path = os.path.join(tmp_dir, f"{job_id}_audio.wav")
        extract_audio(media_path, wav_path)
        assert_within_duration(wav_path, settings.max_duration_seconds)

        set_status(job_id, "transcribing", 55, "Running ML transcription...")
        result = transcribe(wav_path)

        set_status(job_id, "postprocessing", 85, "Cleaning up notes...")
        midi_data = result["midi_data"]
        notes = build_note_events(midi_data, result.get("note_events"))

        if not notes:
            raise ValueError("No piano notes detected. Try a cleaner audio source.")

        save_job_outputs(job_id, wav_path, midi_data)

        set_status(
            job_id,
            "done",
            100,
            "Complete",
            extra={
                "notes": notes,
                "tempo_bpm": get_tempo_bpm(midi_data),
                "duration_seconds": get_duration_seconds(midi_data, notes),
                "note_count": len(notes),
                "has_audio": True,
                "has_midi": True,
            },
        )
    except ValueError as exc:
        remove_job_outputs(job_id)
        set_status(job_id, "failed", 0, str(exc), error=str(exc))
        raise
    except Exception as exc:
        if self.request.retries < self.max_retries:
            set_status(
                job_id,
                "queued",
                0,
                f"Retrying after error: {exc}",
                error=str(exc),
            )
            raise self.retry(exc=exc, countdown=5)

        remove_job_outputs(job_id)
        set_status(job_id, "failed", 0, str(exc), error=str(exc))
        raise
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        if source_type == "upload" and self.request.retries >= self.max_retries:
            delete_upload_source(source)
