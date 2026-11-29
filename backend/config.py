from functools import lru_cache
from pathlib import Path
import os

from dotenv import load_dotenv


load_dotenv()


class Settings:
    redis_url: str
    temp_dir: Path
    max_file_size_mb: int
    max_duration_seconds: int
    celery_concurrency: int
    job_ttl_seconds: int

    def __init__(self) -> None:
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.temp_dir = Path(os.getenv("TEMP_DIR", "/tmp/reelkeys"))
        self.max_file_size_mb = int(os.getenv("MAX_FILE_SIZE_MB", "100"))
        self.max_duration_seconds = int(os.getenv("MAX_DURATION_SECONDS", "180"))
        self.celery_concurrency = int(os.getenv("CELERY_CONCURRENCY", "2"))
        self.job_ttl_seconds = int(os.getenv("JOB_TTL_SECONDS", "3600"))
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        (self.temp_dir / "jobs").mkdir(parents=True, exist_ok=True)

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
