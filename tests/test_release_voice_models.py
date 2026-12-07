"""Verify that CI only stores voice downloads matching their release checksum."""

import hashlib
import io

import pytest

from tools import prepare_voice_models


def test_prepare_voice_models_reuses_a_verified_download(tmp_path, monkeypatch):
    model = b"model fixture"
    downloads = []
    digest = hashlib.sha256(model).hexdigest()
    monkeypatch.setattr(prepare_voice_models, "VOICE_MODELS", (("model/model.onnx", digest),))

    def open_model(url, *, timeout):
        downloads.append(url)
        return io.BytesIO(model)

    monkeypatch.setattr(prepare_voice_models, "urlopen", open_model)
    prepare_voice_models.prepare_voice_models(tmp_path)
    prepare_voice_models.prepare_voice_models(tmp_path)

    assert downloads == [f"{prepare_voice_models.VOICE_SOURCE}/model/model.onnx"]
    assert (tmp_path / "model.onnx").read_bytes() == model


def test_prepare_voice_models_discards_a_failed_download(tmp_path, monkeypatch):
    digest = hashlib.sha256(b"expected content").hexdigest()
    monkeypatch.setattr(prepare_voice_models, "VOICE_MODELS", (("model/model.onnx", digest),))
    monkeypatch.setattr(prepare_voice_models, "urlopen", lambda *args, **kwargs: io.BytesIO(b"other content"))

    with pytest.raises(ValueError, match="failed SHA-256 verification"):
        prepare_voice_models.prepare_voice_models(tmp_path)

    assert not list(tmp_path.iterdir())
