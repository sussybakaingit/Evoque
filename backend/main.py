from datetime import datetime
from pathlib import Path
import shutil
import uuid

from fastapi import APIRouter, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from redis.exceptions import RedisError

from config import get_settings
from job_outputs import job_audio_path, job_midi_path, validate_job_id
from models import (
    JobAcceptedResponse,
    JobStatusResponse,
    LinkSubmission,
    NotesResponse,
)
from pipeline.downloader import is_supported_url
from worker import get_job_data, r, run_pipeline, set_status


settings = get_settings()

ALLOWED_UPLOAD_TYPES = {
    "video/mp4",
    "video/quicktime",
    "audio/mpeg",
    "audio/wav",
    "audio/x-wav",
}

app = FastAPI(title="Reelkeys API", version="0.1.0")
api = APIRouter(prefix="/api/v1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _redis_unavailable(exc: Exception) -> HTTPException:
    return HTTPException(status_code=503, detail=f"Redis is unavailable: {exc}")


def _accepted_response(data: dict) -> JobAcceptedResponse:
    return JobAcceptedResponse(
        job_id=data["job_id"],
        status=data["status"],
        created_at=datetime.fromisoformat(data["created_at"]),
    )


def _safe_upload_path(job_id: str, filename: str | None) -> Path:
    suffix = Path(filename or "").suffix.lower()
    if suffix not in {".mp4", ".mov", ".mp3", ".mpeg", ".wav"}:
        suffix = ".media"

    upload_dir = settings.temp_dir / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir / f"{job_id}{suffix}"


async def _save_upload(job_id: str, upload: UploadFile) -> Path:
    output_path = _safe_upload_path(job_id, upload.filename)
    total = 0

    try:
        with output_path.open("wb") as handle:
            while chunk := await upload.read(1024 * 1024):
                total += len(chunk)
                if total > settings.max_file_size_bytes:
                    raise HTTPException(status_code=413, detail="File too large. Max size is 100MB.")
                handle.write(chunk)
    except HTTPException:
        output_path.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()

    return output_path


def _require_done_job(job_id: str) -> dict:
    try:
        validate_job_id(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid job id") from exc

    try:
        data = get_job_data(job_id)
    except RedisError as exc:
        raise _redis_unavailable(exc) from exc

    if data is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if data.get("status") != "done":
        raise HTTPException(status_code=409, detail="Job not complete yet")
    return data


@api.get("/health")
def health() -> dict[str, str]:
    try:
        r.ping()
        redis_status = "ok"
    except RedisError:
        redis_status = "unavailable"

    ffmpeg_status = "ok" if shutil.which("ffmpeg") else "missing"

    return {
        "status": "ok" if redis_status == "ok" else "degraded",
        "redis": redis_status,
        "ffmpeg": ffmpeg_status,
    }


@api.post("/jobs/link", response_model=JobAcceptedResponse, status_code=202)
def submit_link(payload: LinkSubmission) -> JobAcceptedResponse:
    url = str(payload.url)

    if not is_supported_url(url):
        raise HTTPException(
            status_code=422,
            detail="Unsupported platform. Supported: TikTok, Instagram, YouTube",
        )

    job_id = str(uuid.uuid4())
    try:
        data = set_status(job_id, "queued", 0, "Waiting in queue...")
        run_pipeline.delay(job_id, url, "link")
    except RedisError as exc:
        raise _redis_unavailable(exc) from exc

    return _accepted_response(data)


@api.post("/jobs/upload", response_model=JobAcceptedResponse, status_code=202)
async def submit_upload(
    file: UploadFile = File(...),
) -> JobAcceptedResponse:
    if file.content_type not in ALLOWED_UPLOAD_TYPES:
        raise HTTPException(
            status_code=422,
            detail="Unsupported file type. Use MP4, MOV, MP3, or WAV.",
        )

    job_id = str(uuid.uuid4())
    upload_path = await _save_upload(job_id, file)

    try:
        data = set_status(job_id, "queued", 0, "Waiting in queue...")
        run_pipeline.delay(job_id, str(upload_path), "upload")
    except RedisError as exc:
        upload_path.unlink(missing_ok=True)
        raise _redis_unavailable(exc) from exc

    return _accepted_response(data)


@api.get("/jobs/{job_id}/status", response_model=JobStatusResponse)
def job_status(job_id: str) -> JobStatusResponse:
    try:
        data = get_job_data(job_id)
    except RedisError as exc:
        raise _redis_unavailable(exc) from exc

    if data is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobStatusResponse.model_validate(data)


@api.get("/jobs/{job_id}/notes", response_model=NotesResponse)
def job_notes(job_id: str) -> NotesResponse:
    data = _require_done_job(job_id)

    return NotesResponse(
        job_id=job_id,
        tempo_bpm=data["tempo_bpm"],
        duration_seconds=data["duration_seconds"],
        note_count=data["note_count"],
        notes=data["notes"],
    )


@api.get("/jobs/{job_id}/audio")
def job_audio(job_id: str) -> FileResponse:
    _require_done_job(job_id)
    audio_path = job_audio_path(job_id)
    if not audio_path.is_file():
        raise HTTPException(status_code=404, detail="Audio not found")

    return FileResponse(
        audio_path,
        media_type="audio/wav",
        filename=f"reelkeys-{job_id}.wav",
    )


@api.get("/jobs/{job_id}/midi")
def job_midi(job_id: str) -> FileResponse:
    _require_done_job(job_id)
    midi_path = job_midi_path(job_id)
    if not midi_path.is_file():
        raise HTTPException(status_code=404, detail="MIDI not found")

    return FileResponse(
        midi_path,
        media_type="audio/midi",
        filename=f"reelkeys-{job_id}.mid",
    )


app.include_router(api)
