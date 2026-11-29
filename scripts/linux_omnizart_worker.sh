#!/usr/bin/env bash
set -euo pipefail

input_video=""
output_midi=""
work_dir=""
model="Piano"

usage() {
  cat <<'EOF'
Usage:
  linux_omnizart_worker.sh --input VIDEO --output MIDI --work-dir DIR [--model Piano]

Runs on a compatible Linux Omnizart environment. The caller is responsible for
making VIDEO visible at the provided path.
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --input)
      input_video="${2:-}"
      shift 2
      ;;
    --output)
      output_midi="${2:-}"
      shift 2
      ;;
    --work-dir)
      work_dir="${2:-}"
      shift 2
      ;;
    --model)
      model="${2:-}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [ -z "$input_video" ] || [ -z "$output_midi" ] || [ -z "$work_dir" ]; then
  echo "Missing required --input, --output, or --work-dir argument." >&2
  usage >&2
  exit 2
fi

if [ ! -f "$input_video" ]; then
  echo "Input video does not exist: $input_video" >&2
  exit 2
fi

command -v ffmpeg >/dev/null 2>&1 || {
  echo "ffmpeg is required on the worker runtime." >&2
  exit 127
}

command -v omnizart >/dev/null 2>&1 || {
  echo "omnizart is required on the worker runtime." >&2
  exit 127
}

mkdir -p "$work_dir"
mkdir -p "$(dirname "$output_midi")"

audio_dir="$(mktemp -d "$work_dir/audio.XXXXXX")"
audio_wav="$audio_dir/input.wav"

cleanup() {
  rm -rf "$audio_dir"
}
trap cleanup EXIT

ffmpeg -y -i "$input_video" -vn -acodec pcm_s16le -ar 16000 -ac 1 "$audio_wav"
omnizart music transcribe -m "$model" "$audio_wav" -o "$output_midi"

if [ ! -s "$output_midi" ]; then
  echo "Omnizart did not create a non-empty MIDI file: $output_midi" >&2
  exit 1
fi

header="$(dd if="$output_midi" bs=1 count=4 2>/dev/null)"
if [ "$header" != "MThd" ]; then
  echo "Output is not a standard MIDI file: $output_midi" >&2
  exit 1
fi
