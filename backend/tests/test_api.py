from pathlib import Path
import base64
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import main

client = TestClient(main.app)
ACCESS = {"X-App-Access-Code": "test-private-code"}


def payload(**overrides):
    data = {
        "source_person_consent": True,
        "likeness_owner_consent": True,
        "disclosure_enabled": True,
        "mode": "full_person_live",
    }
    data.update(overrides)
    return data


def test_health_reports_version():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["version"] == main.APP_VERSION


def test_private_access_code_is_required(monkeypatch):
    monkeypatch.setattr(main, "BUSYWALLET_APP_ACCESS_CODE", "test-private-code")
    assert client.get("/api/capabilities").status_code == 403
    assert client.get("/api/capabilities", headers=ACCESS).status_code == 200


def test_capabilities_fail_closed_without_provider_key(monkeypatch):
    monkeypatch.setattr(main, "BUSYWALLET_APP_ACCESS_CODE", "test-private-code")
    monkeypatch.setattr(main, "BODYSWAPR_API_KEY", "")
    response = client.get("/api/capabilities", headers=ACCESS)
    assert response.status_code == 200
    assert response.json()["full_person_live"] is False
    assert response.json()["full_person_status"] == "api_key_not_configured"


@pytest.mark.parametrize("changes", [
    {"source_person_consent": False},
    {"likeness_owner_consent": False},
    {"disclosure_enabled": False},
])
def test_session_rejects_missing_consent_or_disclosure(monkeypatch, changes):
    monkeypatch.setattr(main, "BUSYWALLET_APP_ACCESS_CODE", "test-private-code")
    response = client.post("/api/sessions", json=payload(**changes), headers=ACCESS)
    assert response.status_code == 403


def test_capabilities_rejects_unexpected_sdk_contract(monkeypatch):
    monkeypatch.setattr(main, "BUSYWALLET_APP_ACCESS_CODE", "test-private-code")
    monkeypatch.setattr(main, "BODYSWAPR_API_KEY", "server-only-test-key")

    async def fake_provider_request(method, path, **kwargs):
        return {
            "success": True,
            "contract": "realtime-video-model-4",
            "available": True,
            "features": {"transport": "xmax_web_sdk"},
            "sdk": {
                "package": "@xmaxai/web-sdk",
                "version": "2.0.0",
                "environment": "global",
                "realtime_model": "x2_1",
            },
            "billing": {"credits_per_second": 10, "mode": "verified_output_only"},
        }

    monkeypatch.setattr(main, "_provider_request", fake_provider_request)
    response = client.get("/api/capabilities", headers=ACCESS)
    assert response.status_code == 200
    assert response.json()["full_person_live"] is False
    assert response.json()["full_person_status"] == "sdk_contract_mismatch"


def test_session_requires_body_swapr_api_key(monkeypatch):
    monkeypatch.setattr(main, "BUSYWALLET_APP_ACCESS_CODE", "test-private-code")
    monkeypatch.setattr(main, "BODYSWAPR_API_KEY", "")
    response = client.post("/api/sessions", json=payload(), headers=ACCESS)
    assert response.status_code == 503
    assert "BODYSWAPR_API_KEY" in response.text


def test_create_session_returns_only_scoped_client_credentials(monkeypatch):
    monkeypatch.setattr(main, "BUSYWALLET_APP_ACCESS_CODE", "test-private-code")
    monkeypatch.setattr(main, "BODYSWAPR_API_KEY", "server-only-test-key")

    async def fake_provider_request(method, path, **kwargs):
        assert method == "POST"
        assert path == "/v1/realtime-video-model-4/sessions"
        assert kwargs["json_body"]["client_reference"].startswith("busywallet-")
        assert kwargs["idempotency_key"]
        return {
            "success": True,
            "session_id": "cm4x9k2a10000abcd1234efgh",
            "status": "connecting",
            "model": "realtime-video-model-4",
            "transport": {
                "type": "xmax_web_sdk",
                "temporary_api_key": "temporary-client-token",
                "instruction": "provider prompt",
            },
            "heartbeat": {"interval_ms": 3000},
            "output_sample": {"width": 32, "height": 18},
        }

    monkeypatch.setattr(main, "_provider_request", fake_provider_request)
    response = client.post("/api/sessions", json=payload(), headers=ACCESS)
    assert response.status_code == 200
    body = response.json()
    assert body["session_id"] == "cm4x9k2a10000abcd1234efgh"
    assert body["transport"]["temporary_api_key"] == "temporary-client-token"
    assert body["session_token"] != "server-only-test-key"
    assert "server-only-test-key" not in response.text


def test_session_token_is_bound_to_one_session(monkeypatch):
    monkeypatch.setattr(main, "BUSYWALLET_APP_ACCESS_CODE", "test-private-code")
    monkeypatch.setattr(main, "BODYSWAPR_API_KEY", "server-only-test-key")
    token = main._session_token("cm4x9k2a10000abcd1234efgh")
    main._authorize_session("cm4x9k2a10000abcd1234efgh", token)
    with pytest.raises(Exception):
        main._authorize_session("different-session-id-12345", token)


def test_output_sample_requires_exact_rgba_size(monkeypatch):
    monkeypatch.setattr(main, "BUSYWALLET_APP_ACCESS_CODE", "test-private-code")
    valid = base64.b64encode(bytes(32 * 18 * 4)).decode()
    response = client.post(
        "/api/full-person/sessions/cm4x9k2a10000abcd1234efgh/heartbeat",
        headers={**ACCESS, "X-Session-Token": "invalid"},
        json={
            "sdk_state": "Generating",
            "realtime_session_id": "sdk-session",
            "output_sample": {
                "rgba": valid,
                "view_width": 640,
                "view_height": 360,
                "video_width": 1280,
                "video_height": 720,
                "playing": True,
                "frames_since_last_sample": 50,
            },
        },
    )
    assert response.status_code == 401


def test_heartbeat_requires_private_access_and_session_token(monkeypatch):
    monkeypatch.setattr(main, "BUSYWALLET_APP_ACCESS_CODE", "test-private-code")
    valid = {
        "sdk_state": "Generating",
        "output_sample": {
            "rgba": base64.b64encode(bytes(32 * 18 * 4)).decode(),
            "view_width": 640, "view_height": 360,
            "video_width": 1280, "video_height": 720,
            "playing": True, "frames_since_last_sample": 20,
        },
    }
    response = client.post(
        "/api/full-person/sessions/cm4x9k2a10000abcd1234efgh/heartbeat",
        json=valid,
    )
    assert response.status_code == 403
