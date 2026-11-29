from pathlib import Path


def extract_audio(input_path: str, output_path: str) -> str:
    """Extract and normalize media audio to 22050Hz mono WAV."""
    try:
        import ffmpeg
    except ImportError as exc:
        raise RuntimeError("ffmpeg-python is not installed. Run pip install -r requirements.txt.") from exc

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    try:
        (
            ffmpeg.input(input_path)
            .output(
                str(output),
                ar=22050,
                ac=1,
                acodec="pcm_s16le",
                loglevel="error",
            )
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
    except ffmpeg.Error as exc:
        stderr = exc.stderr.decode("utf-8", errors="replace") if exc.stderr else str(exc)
        raise RuntimeError(f"Audio extraction failed: {stderr.strip()}") from exc

    return str(output)
