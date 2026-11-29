from pathlib import Path


def transcribe(wav_path: str) -> dict:
    """Run Spotify Basic Pitch on a WAV file."""
    try:
        import pkg_resources  # noqa: F401
    except ModuleNotFoundError:
        import setuptools
        import sys

        if not hasattr(setuptools, "_vendor"):
            import importlib.util

            pkg_resources_path = importlib.util.find_spec("pkg_resources")
            if pkg_resources_path is None:
                setuptools_path = Path(setuptools.__file__).resolve().parent
                pkg_resources_path = setuptools_path / "_vendor" / "packaging" / "__init__.py"
                if pkg_resources_path.exists():
                    sys.modules.setdefault("pkg_resources", type("PkgResourcesStub", (), {}))

    try:
        from basic_pitch import ICASSP_2022_MODEL_PATH
        from basic_pitch.inference import predict
    except ImportError as exc:
        raise RuntimeError("basic-pitch is not installed. Run pip install -r requirements.txt.") from exc

    from pipeline.basic_pitch_settings import get_basic_pitch_settings

    inference = get_basic_pitch_settings()
    model_output, midi_data, note_events = predict(
        wav_path,
        ICASSP_2022_MODEL_PATH,
        **inference.as_predict_kwargs(),
    )

    return {
        "model_output": model_output,
        "midi_data": midi_data,
        "note_events": note_events,
        "inference_settings": inference.as_predict_kwargs(),
    }
