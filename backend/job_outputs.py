import re
import shutil
from pathlib import Path
from typing import Any

from config import get_settings

UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


def validate_job_id(job_id: str) -> None:
    if not UUID_PATTERN.match(job_id):
        raise ValueError("Invalid job id")


def job_output_dir(job_id: str) -> Path:
    validate_job_id(job_id)
    return get_settings().temp_dir / "jobs" / job_id


def job_audio_path(job_id: str) -> Path:
    return job_output_dir(job_id) / "audio.wav"


def job_midi_path(job_id: str) -> Path:
    return job_output_dir(job_id) / "score.mid"


def save_job_outputs(job_id: str, wav_path: str, midi_data: Any) -> None:
    output_dir = job_output_dir(job_id)
    output_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(wav_path, job_audio_path(job_id))
    midi_data.write(str(job_midi_path(job_id)))


def remove_job_outputs(job_id: str) -> None:
    try:
        output_dir = job_output_dir(job_id)
    except ValueError:
        return
    shutil.rmtree(output_dir, ignore_errors=True)
