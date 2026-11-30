from pathlib import Path
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import main
from app.engine import EngineInfo, validate_engine


client = TestClient(main.app)


def valid_payload(**overrides):
    payload = {
        "source_person_consent": True,
        "likeness_owner_consent": True,
        "disclosure_enabled": True,
        "mode": "face_swap_live",
    }
    payload.update(overrides)
    return payload


def test_health_reports_service_version():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["version"] == main.APP_VERSION


def test_capabilities_never_claim_engine_without_adapter(monkeypatch):
    monkeypatch.setattr(main, "ENGINE_CONFIGURED", True)
    response = client.get("/api/capabilities")
    assert response.status_code == 200
    assert response.json()["face_swap_live"] is False
    assert response.json()["engine_status"] == "configured_without_adapter"
    assert response.json()["transport"] == "not_implemented"

    session = client.post("/api/sessions", json=valid_payload())
    assert session.status_code == 200
    body = session.json()
    assert body["status"] == "engine_unavailable"
    assert body["processed_video_available"] is False
    assert body["session_token"] is None


def test_session_rejects_missing_source_person_consent():
    response = client.post("/api/sessions", json=valid_payload(source_person_consent=False))
    assert response.status_code == 403


def test_session_rejects_missing_likeness_owner_consent():
    response = client.post("/api/sessions", json=valid_payload(likeness_owner_consent=False))
    assert response.status_code == 403


def test_session_rejects_missing_visible_disclosure():
    response = client.post("/api/sessions", json=valid_payload(disclosure_enabled=False))
    assert response.status_code == 403


def test_valid_consent_does_not_fake_engine_availability(monkeypatch):
    monkeypatch.setattr(main, "ENGINE_CONFIGURED", False)
    response = client.post("/api/sessions", json=valid_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "engine_unavailable"
    assert body["processed_video_available"] is False
    assert body["session_token"] is None


class FakeTemporalFaceSwapEngine:
    info = EngineInfo(
        name="test-face-swap-engine",
        version="0.0-test",
        device="cpu",
        supports_temporal_video=True,
        supports_face_swap=True,
    )

    async def initialize(self):
        pass

    async def process_frame(self, *, session_id, frame_jpeg, timestamp_ms):
        return frame_jpeg

    async def close_session(self, session_id):
        pass

    async def shutdown(self):
        pass


def test_adapter_contract_accepts_temporal_face_swap_engine():
    info = validate_engine(FakeTemporalFaceSwapEngine())
    assert info.supports_face_swap is True
    assert info.supports_temporal_video is True


def test_adapter_contract_rejects_non_face_swap_engine():
    engine = FakeTemporalFaceSwapEngine()
    engine.info = EngineInfo(
        name="not-a-face-swap-engine",
        version="1",
        device="cpu",
        supports_temporal_video=True,
        supports_face_swap=False,
    )
    import pytest

    with pytest.raises(ValueError, match="face-only"):
        validate_engine(engine)


def test_adapter_contract_rejects_non_temporal_engine():
    engine = FakeTemporalFaceSwapEngine()
    engine.info = EngineInfo(
        name="single-frame",
        version="1",
        device="cpu",
        supports_temporal_video=False,
        supports_face_swap=True,
    )
    import pytest

    with pytest.raises(ValueError, match="temporal"):
        validate_engine(engine)
