#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -d backend/.venv ]; then
  echo "Run ./scripts/setup.sh first."
  exit 1
fi

if ! redis-cli ping >/dev/null 2>&1; then
  echo "Redis is not running. Start it first, for example:"
  echo "  brew services start redis"
  exit 1
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg is not installed. Install it first, for example:"
  echo "  brew install ffmpeg"
  exit 1
fi

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

PIDS=()

cleanup() {
  for pid in "${PIDS[@]}"; do
    if kill -0 "$pid" >/dev/null 2>&1; then
      kill "$pid" >/dev/null 2>&1 || true
    fi
  done
}

trap cleanup EXIT INT TERM

# shellcheck disable=SC1091
source backend/.venv/bin/activate

echo "==> Starting API on http://127.0.0.1:8000"
(
  cd backend
  uvicorn main:app --host 127.0.0.1 --port 8000 --reload
) &
PIDS+=($!)

echo "==> Starting Celery worker"
(
  cd backend
  celery -A worker worker --loglevel=info
) &
PIDS+=($!)

echo "==> Starting frontend on http://127.0.0.1:5173"
(
  cd frontend
  npm run dev
) &
PIDS+=($!)

echo
echo "Reelkeys is running."
echo "  UI:  http://127.0.0.1:5173"
echo "  API: http://127.0.0.1:8000/api/v1/health"
echo
echo "Press Ctrl+C to stop all services."

wait -n
