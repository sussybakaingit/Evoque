from __future__ import annotations

from pathlib import Path
import os
import sys

import pytest


MINIMAL_MIDI = (
    b"MThd\x00\x00\x00\x06\x00\x00\x00\x01\x00\x60"
    b"MTrk\x00\x00\x00\x04\x00\xff\x2f\x00"
)


@pytest.fixture
def fake_success_worker(tmp_path: Path) -> Path:
    script = tmp_path / "fake_success_worker.py"
    script.write_text(
        """
from pathlib import Path
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--work-dir", required=True)
parser.add_argument("--model", required=True)
args = parser.parse_args()

Path(args.work_dir).mkdir(parents=True, exist_ok=True)
Path(args.output).parent.mkdir(parents=True, exist_ok=True)
Path(args.output).write_bytes(
    b"MThd\\x00\\x00\\x00\\x06\\x00\\x00\\x00\\x01\\x00\\x60"
    b"MTrk\\x00\\x00\\x00\\x04\\x00\\xff\\x2f\\x00"
)
""".lstrip(),
        encoding="utf-8",
    )
    return script


@pytest.fixture
def fake_fail_worker(tmp_path: Path) -> Path:
    script = tmp_path / "fake_fail_worker.py"
    script.write_text(
        """
import sys
print("worker boom", file=sys.stderr)
raise SystemExit(42)
""".lstrip(),
        encoding="utf-8",
    )
    return script


@pytest.fixture
def fake_no_output_worker(tmp_path: Path) -> Path:
    script = tmp_path / "fake_no_output_worker.py"
    script.write_text(
        """
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--work-dir", required=True)
parser.add_argument("--model", required=True)
parser.parse_args()
""".lstrip(),
        encoding="utf-8",
    )
    return script


def worker_command(script: Path) -> list[str]:
    return [
        sys.executable,
        str(script),
        "--input",
        "{input_video}",
        "--output",
        "{output_midi}",
        "--work-dir",
        "{work_dir}",
        "--model",
        "{model}",
    ]


def write_config(tmp_path: Path, command: list[str]) -> Path:
    config_path = tmp_path / "transcriber.toml"
    command_items = ",\n  ".join(_toml_string(item) for item in command)
    config_path.write_text(
        f"""
[paths]
exports = "exports"
work = ".work"

[queue]
inbox = "queue/inbox"
processing = "queue/processing"
done = "queue/done"
failed = "queue/failed"

[worker]
model = "Piano"
command = [
  {command_items},
]
""".lstrip(),
        encoding="utf-8",
    )
    return config_path


def write_video(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"not a real video; fake worker does not decode it")
    return path


def _toml_string(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
