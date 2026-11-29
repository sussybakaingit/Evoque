from __future__ import annotations

from pathlib import Path
import sys
from types import SimpleNamespace

import pytest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import worker  # noqa: E402


def test_upload_source_is_not_deleted_during_retry(monkeypatch, tmp_path: Path) -> None:
    source = tmp_path / "upload.mp4"
    source.write_bytes(b"fake video")

    deleted_paths: list[str] = []

    monkeypatch.setattr(worker, "set_status", lambda *args, **kwargs: {"status": "queued"})
    monkeypatch.setattr(worker, "remove_job_outputs", lambda *args, **kwargs: None)
    monkeypatch.setattr(worker, "save_job_outputs", lambda *args, **kwargs: None)
    monkeypatch.setattr(worker, "assert_within_duration", lambda *args, **kwargs: None)

    def fail_extract(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(worker, "extract_audio", fail_extract)
    monkeypatch.setattr(worker, "delete_upload_source", lambda path: deleted_paths.append(path))

    class FakeTask:
        request = SimpleNamespace(retries=0)
        max_retries = 2

        def retry(self, exc=None, countdown=None):
            raise RuntimeError("retrying")

    with pytest.raises(RuntimeError, match="retrying"):
        worker.run_pipeline.__wrapped__.__func__(
            FakeTask(), "job-123", str(source), "upload"
        )

    assert deleted_paths == []
