from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, HttpUrl


class JobStatus(str, Enum):
    queued = "queued"
    downloading = "downloading"
    extracting = "extracting"
    transcribing = "transcribing"
    postprocessing = "postprocessing"
    done = "done"
    failed = "failed"


class LinkSubmission(BaseModel):
    url: HttpUrl


class JobAcceptedResponse(BaseModel):
    job_id: str
    status: JobStatus
    created_at: datetime


class JobStatusResponse(BaseModel):
    job_id: str
    status: JobStatus
    progress: int
    stage_message: str
    created_at: datetime
    completed_at: Optional[datetime]
    error: Optional[str]


class NoteEvent(BaseModel):
    pitch: int
    pitch_name: str
    start_time: float
    duration: float
    velocity: int
    confidence: float


class NotesResponse(BaseModel):
    job_id: str
    tempo_bpm: float
    duration_seconds: float
    note_count: int
    notes: list[NoteEvent]
