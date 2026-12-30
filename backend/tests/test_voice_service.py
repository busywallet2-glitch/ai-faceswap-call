from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from voice_service import app, SpeechRequest
import voice_service as voice

client = TestClient(app)
ACCESS = {"X-App-Access-Code": "voice-test-code"}


def test_voice_health_is_public_and_identifies_service():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "busywallet-voice"


def test_voice_endpoints_require_private_access(monkeypatch):
    monkeypatch.setattr(voice, "BUSYWALLET_APP_ACCESS_CODE", "voice-test-code")
    response = client.post("/api/voices/clone", content=b"fake-audio")
    assert response.status_code == 403


def test_clone_requires_explicit_owner_consent(monkeypatch):
    monkeypatch.setattr(voice, "BUSYWALLET_APP_ACCESS_CODE", "voice-test-code")
    response = client.post(
        "/api/voices/clone",
        headers={**ACCESS, "X-Voice-Name": "Authorized sample", "Content-Type": "audio/wav"},
        content=b"sample",
    )
    assert response.status_code == 403
    assert "permission" in response.json()["detail"].lower()


@pytest.mark.parametrize("name", ["", " " * 4, "bad\nname", "x" * 81])
def test_clone_rejects_invalid_voice_names(monkeypatch, name):
    monkeypatch.setattr(voice, "BUSYWALLET_APP_ACCESS_CODE", "voice-test-code")
    response = client.post(
        "/api/voices/clone",
        headers={
            **ACCESS,
            "X-Voice-Owner-Consent": "true",
            "X-Voice-Name": name,
            "Content-Type": "audio/wav",
        },
        content=b"sample",
    )
    assert response.status_code == 422


def test_clone_rejects_unsupported_audio_type(monkeypatch):
    monkeypatch.setattr(voice, "BUSYWALLET_APP_ACCESS_CODE", "voice-test-code")
    response = client.post(
        "/api/voices/clone",
        headers={
            **ACCESS,
            "X-Voice-Owner-Consent": "true",
            "X-Voice-Name": "Authorized sample",
            "Content-Type": "application/octet-stream",
        },
        content=b"sample",
    )
    assert response.status_code == 415


def test_clone_fails_closed_when_provider_key_is_missing(monkeypatch):
    monkeypatch.setattr(voice, "BUSYWALLET_APP_ACCESS_CODE", "voice-test-code")
    monkeypatch.setattr(voice, "ELEVENLABS_API_KEY", "")
    response = client.post(
        "/api/voices/clone",
        headers={
            **ACCESS,
            "X-Voice-Owner-Consent": "true",
            "X-Voice-Name": "Authorized sample",
            "Content-Type": "audio/wav",
        },
        content=b"sample",
    )
    assert response.status_code == 503


def test_speech_text_is_trimmed_and_blank_text_is_rejected():
    request = SpeechRequest(voice_id="voice_12345", text="  Hello there  ")
    assert request.text == "Hello there"
    with pytest.raises(ValueError):
        SpeechRequest(voice_id="voice_12345", text="   ")


def test_speech_requires_private_access(monkeypatch):
    monkeypatch.setattr(voice, "BUSYWALLET_APP_ACCESS_CODE", "voice-test-code")
    response = client.post(
        "/api/speech",
        headers=ACCESS,
        json={"voice_id": "voice_12345", "text": "Hello"},
    )
    assert response.status_code == 503
    assert "ELEVENLABS_API_KEY" in response.text


def test_speech_rejects_invalid_voice_id_and_model():
    with pytest.raises(ValueError):
        SpeechRequest(voice_id="invalid voice id", text="Hello")
    with pytest.raises(ValueError):
        SpeechRequest(voice_id="voice_12345", text="Hello", model_id="unapproved-model")

def test_clone_rejects_declared_upload_over_limit_before_reading(monkeypatch):
    monkeypatch.setattr(voice, "BUSYWALLET_APP_ACCESS_CODE", "voice-test-code")
    monkeypatch.setattr(voice, "MAX_AUDIO_BYTES", 4)
    response = client.post(
        "/api/voices/clone",
        headers={
            **ACCESS,
            "X-Voice-Owner-Consent": "true",
            "X-Voice-Name": "Authorized sample",
            "Content-Type": "audio/wav",
            "Content-Length": "5",
        },
        content=b"12345",
    )
    assert response.status_code == 413
    assert "25 MB" in response.json()["detail"]


def test_clone_rejects_streamed_upload_over_limit(monkeypatch):
    monkeypatch.setattr(voice, "BUSYWALLET_APP_ACCESS_CODE", "voice-test-code")
    monkeypatch.setattr(voice, "MAX_AUDIO_BYTES", 4)
    response = client.post(
        "/api/voices/clone",
        headers={
            **ACCESS,
            "X-Voice-Owner-Consent": "true",
            "X-Voice-Name": "Authorized sample",
            "Content-Type": "audio/wav",
        },
        content=b"12345",
    )
    assert response.status_code == 413
