"""Fetch and verify the Piper models used by release builds."""

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

VOICE_SOURCE = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/"
    "b145f2ac26522d6a2ccde0164b7b0e48b1e3199c/en/en_US"
)
VOICE_MODELS = (
    (
        "lessac/medium/en_US-lessac-medium.onnx",
        "5efe09e69902187827af646e1a6e9d269dee769f9877d17b16b1b46eeaaf019f",
    ),
    (
        "ryan/high/en_US-ryan-high.onnx",
        "b3990d7606e183ec8dbfba70a4607074f162de1a0c412e0180d1ff60bb154eca",
    ),
)


def prepare_voice_models(voice_dir: Path) -> None:
    """Populate the build directory with the two verified voice models."""
    voice_dir.mkdir(parents=True, exist_ok=True)
    for model_path, expected_hash in VOICE_MODELS:
        target = voice_dir / Path(model_path).name
        digest = hashlib.sha256()
        if target.is_file():
            with target.open("rb") as existing:
                for chunk in iter(lambda: existing.read(1024 * 1024), b""):
                    digest.update(chunk)
            if digest.hexdigest() != expected_hash:
                raise ValueError(f"{target} does not match the pinned release model. Move it and retry.")
            continue

        print(f"Downloading {target.name}", flush=True)
        with TemporaryDirectory(dir=voice_dir) as directory:
            staged_model = Path(directory) / target.name
            with urlopen(f"{VOICE_SOURCE}/{model_path}", timeout=60) as response, staged_model.open("wb") as download:
                for chunk in iter(lambda: response.read(1024 * 1024), b""):
                    download.write(chunk)
                    digest.update(chunk)
            if digest.hexdigest() != expected_hash:
                raise ValueError(f"Downloaded {target.name} failed SHA-256 verification")
            staged_model.replace(target)


if __name__ == "__main__":
    prepare_voice_models(Path(__file__).resolve().parents[1] / "voices")
