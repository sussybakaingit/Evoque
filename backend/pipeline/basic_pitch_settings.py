from dataclasses import dataclass
import os
from typing import Literal

BasicPitchPreset = Literal["balanced", "sensitive", "strict"]


@dataclass(frozen=True)
class BasicPitchSettings:
    """Inference knobs passed to basic_pitch.inference.predict."""

    onset_threshold: float
    frame_threshold: float
    minimum_note_length: float
    minimum_frequency: float
    maximum_frequency: float
    melodia_trick: bool
    multiple_pitch_bends: bool

    def as_predict_kwargs(self) -> dict:
        return {
            "onset_threshold": self.onset_threshold,
            "frame_threshold": self.frame_threshold,
            "minimum_note_length": self.minimum_note_length,
            "minimum_frequency": self.minimum_frequency,
            "maximum_frequency": self.maximum_frequency,
            "melodia_trick": self.melodia_trick,
            "multiple_pitch_bends": self.multiple_pitch_bends,
        }


# balanced: fewer false positives than the original aggressive defaults
# sensitive: previous Reelkeys defaults (kept for comparison / sweeps)
# strict: conservative thresholds for noisy clips
PRESETS: dict[BasicPitchPreset, BasicPitchSettings] = {
    "balanced": BasicPitchSettings(
        onset_threshold=0.60,
        frame_threshold=0.40,
        minimum_note_length=90.0,
        minimum_frequency=27.5,
        maximum_frequency=4186.0,
        melodia_trick=True,
        multiple_pitch_bends=False,
    ),
    "sensitive": BasicPitchSettings(
        onset_threshold=0.50,
        frame_threshold=0.30,
        minimum_note_length=58.0,
        minimum_frequency=27.5,
        maximum_frequency=4186.0,
        melodia_trick=True,
        multiple_pitch_bends=False,
    ),
    "strict": BasicPitchSettings(
        onset_threshold=0.65,
        frame_threshold=0.45,
        minimum_note_length=110.0,
        minimum_frequency=27.5,
        maximum_frequency=4186.0,
        melodia_trick=True,
        multiple_pitch_bends=False,
    ),
}


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_float(name: str, value: str) -> float:
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {value!r}") from exc


def _env_override(name: str) -> str | None:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return None
    return raw.strip()


def get_basic_pitch_settings() -> BasicPitchSettings:
    preset_name = _env_override("BASIC_PITCH_PRESET") or "balanced"
    if preset_name not in PRESETS:
        allowed = ", ".join(PRESETS)
        raise ValueError(f"BASIC_PITCH_PRESET must be one of: {allowed}")

    settings = PRESETS[preset_name]  # type: ignore[index]

    onset = _env_override("BASIC_PITCH_ONSET_THRESHOLD")
    frame = _env_override("BASIC_PITCH_FRAME_THRESHOLD")
    min_len = _env_override("BASIC_PITCH_MINIMUM_NOTE_LENGTH")
    min_freq = _env_override("BASIC_PITCH_MINIMUM_FREQUENCY")
    max_freq = _env_override("BASIC_PITCH_MAXIMUM_FREQUENCY")
    melodia = _env_override("BASIC_PITCH_MELODIA_TRICK")
    pitch_bends = _env_override("BASIC_PITCH_MULTIPLE_PITCH_BENDS")

    if not any([onset, frame, min_len, min_freq, max_freq, melodia, pitch_bends]):
        return settings

    return BasicPitchSettings(
        onset_threshold=_parse_float("BASIC_PITCH_ONSET_THRESHOLD", onset)
        if onset
        else settings.onset_threshold,
        frame_threshold=_parse_float("BASIC_PITCH_FRAME_THRESHOLD", frame)
        if frame
        else settings.frame_threshold,
        minimum_note_length=_parse_float("BASIC_PITCH_MINIMUM_NOTE_LENGTH", min_len)
        if min_len
        else settings.minimum_note_length,
        minimum_frequency=_parse_float("BASIC_PITCH_MINIMUM_FREQUENCY", min_freq)
        if min_freq
        else settings.minimum_frequency,
        maximum_frequency=_parse_float("BASIC_PITCH_MAXIMUM_FREQUENCY", max_freq)
        if max_freq
        else settings.maximum_frequency,
        melodia_trick=_parse_bool(melodia) if melodia else settings.melodia_trick,
        multiple_pitch_bends=_parse_bool(pitch_bends)
        if pitch_bends
        else settings.multiple_pitch_bends,
    )
