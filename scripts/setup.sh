#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "==> Reelkeys setup"

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1"
    exit 1
  fi
}

PYTHON_BIN=""
for candidate in python3.11 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PYTHON_BIN="$candidate"
    break
  fi
done

if [ -z "$PYTHON_BIN" ]; then
  echo "Python 3.11+ is required."
  exit 1
fi

"$PYTHON_BIN" - <<'PY' >/dev/null 2>&1
import sys
raise SystemExit(0 if sys.version_info >= (3, 11) else 1)
PY
if [ $? -ne 0 ]; then
  echo "Python 3.11+ is required."
  exit 1
fi

require_cmd node
require_cmd npm
require_cmd ffmpeg
require_cmd redis-cli

if ! redis-cli ping >/dev/null 2>&1; then
  echo "Redis is not running. Start it first, for example:"
  echo "  brew services start redis"
  exit 1
fi

if [ ! -d backend/.venv ]; then
  echo "==> Creating Python virtual environment"
  "$PYTHON_BIN" -m venv backend/.venv
fi

echo "==> Installing backend dependencies"
# shellcheck disable=SC1091
source backend/.venv/bin/activate
pip install --upgrade pip
pip install -r backend/requirements.txt

if [ ! -d frontend/node_modules ]; then
  echo "==> Installing frontend dependencies"
  npm install --prefix frontend
fi

if [ ! -f .env ]; then
  cp .env.example .env
  echo "==> Created .env from .env.example"
fi

mkdir -p data
mkdir -p /tmp/reelkeys/jobs

echo
echo "Setup complete. Run ./scripts/dev.sh to start the app."
