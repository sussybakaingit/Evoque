from collections import defaultdict
from math import isfinite
from typing import Any, Iterable


PIANO_LOW = 21
PIANO_HIGH = 108
MIN_CONFIDENCE = 0.25
# Retriggers on held notes often arrive within ~120 ms of the prior segment ending.
NOTE_MERGE_GAP_SECONDS = 0.12


def _pretty_midi():
    try:
        import pretty_midi
    except ImportError as exc:
        raise RuntimeError("pretty-midi is not installed. Run pip install -r requirements.txt.") from exc
    return pretty_midi


def _estimate_tempo(midi_data: Any) -> float:
    try:
        tempo = float(midi_data.estimate_tempo())
        return tempo if isfinite(tempo) and tempo > 0 else 120.0
    except Exception:
        return 120.0


def _event_to_note(event: Any) -> dict | None:
    pretty_midi = _pretty_midi()

    if isinstance(event, dict):
        start = event.get("start_time_s", event.get("start_time", event.get("start")))
        end = event.get("end_time_s", event.get("end_time", event.get("end")))
        pitch = event.get("pitch_midi", event.get("pitch"))
        amplitude = event.get("amplitude", event.get("confidence", 1.0))
    else:
        if len(event) < 4:
            return None
        start, end, pitch, amplitude = event[:4]

    try:
        start_time = float(start)
        end_time = float(end)
        pitch_number = int(round(float(pitch)))
        confidence = float(amplitude)
    except (TypeError, ValueError):
        return None

    if pitch_number < PIANO_LOW or pitch_number > PIANO_HIGH:
        return None
    if confidence < MIN_CONFIDENCE:
        return None
    if end_time <= start_time:
        return None

    velocity = max(1, min(127, round(30 + confidence * 97)))

    return {
        "pitch": pitch_number,
        "pitch_name": pretty_midi.note_number_to_name(pitch_number),
        "start_time": round(start_time, 4),
        "duration": round(end_time - start_time, 4),
        "velocity": velocity,
        "confidence": round(max(0.0, min(1.0, confidence)), 4),
    }


def _notes_from_raw_events(note_events: Iterable[Any] | None) -> list[dict]:
    if note_events is None:
        return []
    notes: list[dict] = []
    for event in note_events:
        note = _event_to_note(event)
        if note is not None:
            notes.append(note)
    return notes


def _notes_from_midi(midi_data: Any) -> list[dict]:
    pretty_midi = _pretty_midi()
    notes: list[dict] = []
    for instrument in getattr(midi_data, "instruments", []):
        for note in instrument.notes:
            if not PIANO_LOW <= note.pitch <= PIANO_HIGH:
                continue
            if note.end <= note.start:
                continue
            notes.append(
                {
                    "pitch": int(note.pitch),
                    "pitch_name": pretty_midi.note_number_to_name(note.pitch),
                    "start_time": round(float(note.start), 4),
                    "duration": round(float(note.end - note.start), 4),
                    "velocity": int(note.velocity),
                    "confidence": 1.0,
                }
            )
    return notes


def _note_end(note: dict) -> float:
    return float(note["start_time"]) + float(note["duration"])


def _merge_notes(current: dict, incoming: dict) -> dict:
    end_time = max(_note_end(current), _note_end(incoming))
    start_time = min(float(current["start_time"]), float(incoming["start_time"]))
    return {
        **current,
        "start_time": round(start_time, 4),
        "duration": round(end_time - start_time, 4),
        "velocity": max(int(current["velocity"]), int(incoming["velocity"])),
        "confidence": round(max(float(current["confidence"]), float(incoming["confidence"])), 4),
    }


def _merge_sustained_notes(notes: list[dict], merge_gap_seconds: float = NOTE_MERGE_GAP_SECONDS) -> list[dict]:
    """
    Collapse repeated same-pitch detections into one held note.

    Basic Pitch often re-fires onsets while a key is still held; merging segments
    that overlap or sit within a short gap fixes the "same note pressed many times" artifact.
    """
    if not notes:
        return notes

    by_pitch: dict[int, list[dict]] = defaultdict(list)
    for note in notes:
        by_pitch[int(note["pitch"])].append(note)

    merged: list[dict] = []
    for pitch_group in by_pitch.values():
        pitch_group.sort(key=lambda item: (float(item["start_time"]), -float(item["duration"])))
        current = pitch_group[0]

        for candidate in pitch_group[1:]:
            gap = float(candidate["start_time"]) - _note_end(current)
            if gap <= merge_gap_seconds:
                current = _merge_notes(current, candidate)
            else:
                merged.append(current)
                current = candidate

        merged.append(current)

    return merged


def build_note_events(
    midi_data: Any,
    raw_note_events: Iterable[Any] | None = None,
) -> list[dict]:
    """Build frontend note events, applying confidence filters and sustained-note cleanup."""
    notes = _notes_from_raw_events(raw_note_events) or _notes_from_midi(midi_data)
    notes = _merge_sustained_notes(notes)

    return sorted(notes, key=lambda item: (item["start_time"], item["pitch"]))


def get_tempo_bpm(midi_data: Any) -> float:
    return round(_estimate_tempo(midi_data), 1)


def get_duration_seconds(midi_data: Any, notes: list[dict]) -> float:
    try:
        duration = float(midi_data.get_end_time())
    except Exception:
        duration = 0.0

    if notes:
        duration = max(duration, max(note["start_time"] + note["duration"] for note in notes))

    return round(duration, 2)
