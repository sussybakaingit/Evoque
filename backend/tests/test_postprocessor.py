from pipeline.postprocessor import _merge_sustained_notes


def test_merge_overlapping_retriggers_on_same_pitch():
    notes = [
        {
            "pitch": 60,
            "pitch_name": "C4",
            "start_time": 0.0,
            "duration": 0.35,
            "velocity": 80,
            "confidence": 0.9,
        },
        {
            "pitch": 60,
            "pitch_name": "C4",
            "start_time": 0.30,
            "duration": 0.40,
            "velocity": 75,
            "confidence": 0.85,
        },
        {
            "pitch": 60,
            "pitch_name": "C4",
            "start_time": 0.68,
            "duration": 0.32,
            "velocity": 70,
            "confidence": 0.8,
        },
    ]

    merged = _merge_sustained_notes(notes)

    assert len(merged) == 1
    assert merged[0]["start_time"] == 0.0
    assert merged[0]["duration"] == 1.0
    assert merged[0]["velocity"] == 80


def test_keeps_genuine_repeated_notes_when_gap_is_large():
    notes = [
        {
            "pitch": 60,
            "pitch_name": "C4",
            "start_time": 0.0,
            "duration": 0.20,
            "velocity": 80,
            "confidence": 0.9,
        },
        {
            "pitch": 60,
            "pitch_name": "C4",
            "start_time": 0.50,
            "duration": 0.20,
            "velocity": 78,
            "confidence": 0.88,
        },
    ]

    merged = _merge_sustained_notes(notes)

    assert len(merged) == 2


def test_merges_chords_without_cross_pitch_bleed():
    notes = [
        {
            "pitch": 48,
            "pitch_name": "C3",
            "start_time": 0.0,
            "duration": 0.30,
            "velocity": 70,
            "confidence": 0.8,
        },
        {
            "pitch": 60,
            "pitch_name": "C4",
            "start_time": 0.0,
            "duration": 0.28,
            "velocity": 75,
            "confidence": 0.85,
        },
        {
            "pitch": 48,
            "pitch_name": "C3",
            "start_time": 0.26,
            "duration": 0.30,
            "velocity": 72,
            "confidence": 0.82,
        },
        {
            "pitch": 60,
            "pitch_name": "C4",
            "start_time": 0.24,
            "duration": 0.32,
            "velocity": 76,
            "confidence": 0.86,
        },
    ]

    merged = _merge_sustained_notes(notes)

    assert len(merged) == 2
    by_pitch = {note["pitch"]: note for note in merged}
    assert by_pitch[48]["duration"] == 0.56
    assert by_pitch[60]["duration"] == 0.56
