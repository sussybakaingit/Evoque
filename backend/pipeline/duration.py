import wave


def wav_duration_seconds(wav_path: str) -> float:
    with wave.open(wav_path, "rb") as handle:
        return handle.getnframes() / float(handle.getframerate())


def assert_within_duration(wav_path: str, max_seconds: float) -> None:
    duration = wav_duration_seconds(wav_path)
    if duration > max_seconds:
        minutes = int(max_seconds // 60)
        raise ValueError(
            f"Clip is too long ({duration:.0f}s). Reelkeys supports clips up to {minutes} minutes for local jobs."
        )
