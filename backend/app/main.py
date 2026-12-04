"""Busywallet API: consent-gated proxy for BodySwapr's realtime full-body model.

The BodySwapr permanent API key stays server-side. Only a session-scoped
temporary client key is returned to the browser. Billing is controlled by
BodySwapr and begins only after it verifies transformed output.
"""
from __future__ import annotations

import base64
import os
import re
import secrets
import uuid
from typing import Literal

import httpx
from fastapi import FastAPI, Header, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

APP_VERSION = "0.4.0"
BODYSWAPR_BASE = "https://api.bodyswapr.com"
BODYSWAPR_API_KEY = os.getenv("BODYSWAPR_API_KEY", "").strip()
BUSYWALLET_APP_ACCESS_CODE = os.getenv("BUSYWALLET_APP_ACCESS_CODE", "").strip()
ENGINE_CONFIGURED = os.getenv("FACE_SWAP_ENGINE_READY", "false").lower() == "true"
INFERENCE_ADAPTER_AVAILABLE = False
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:8000").split(",")
    if origin.strip()
]

app = FastAPI(
    title="Busywallet AI Face Swap API",
    version=APP_VERSION,
    description="Consent-gated Busywallet API proxy for BodySwapr realtime full-body sessions.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Session-Token", "X-App-Access-Code"],
)


class SessionRequest(BaseModel):
    source_person_consent: bool
    likeness_owner_consent: bool
    disclosure_enabled: bool
    mode: Literal["face_swap_live", "full_person_live"] = "face_swap_live"


class OutputSample(BaseModel):
    rgba: str = Field(min_length=3072, max_length=3072)
    view_width: int = Field(ge=64, le=10000)
    view_height: int = Field(ge=64, le=10000)
    video_width: int = Field(ge=1, le=8192)
    video_height: int = Field(ge=1, le=8192)
    playing: bool
    frames_since_last_sample: int = Field(ge=0, le=10000)

    @field_validator("rgba")
    @classmethod
    def validate_rgba(cls, value: str) -> str:
        try:
            decoded = base64.b64decode(value, validate=True)
        except Exception as exc:
            raise ValueError("RGBA sample must be valid base64.") from exc
        if len(decoded) != 32 * 18 * 4:
            raise ValueError("RGBA sample must decode to exactly 2304 bytes.")
        return value


class HeartbeatRequest(BaseModel):
    sdk_state: str = Field(min_length=1, max_length=80)
    realtime_session_id: str | None = Field(default=None, max_length=160)
    output_sample: OutputSample


def _require_app_access(access_code: str | None) -> None:
    import hmac
    if not BUSYWALLET_APP_ACCESS_CODE:
        raise HTTPException(status_code=503, detail="Set BUSYWALLET_APP_ACCESS_CODE in the backend environment before enabling the private beta.")
    if not access_code or not hmac.compare_digest(access_code, BUSYWALLET_APP_ACCESS_CODE):
        raise HTTPException(status_code=403, detail="The private app access code is incorrect.")


def _require_api_key() -> str:
    if not BODYSWAPR_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="BodySwapr is not connected yet. Add BODYSWAPR_API_KEY to the backend environment.",
        )
    return BODYSWAPR_API_KEY


async def _provider_request(method: str, path: str, *, json_body: dict | None = None,
                            idempotency_key: str | None = None) -> dict:
    key = _require_api_key()
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    if json_body is not None:
        headers["Content-Type"] = "application/json"
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(25.0, connect=10.0)) as client:
            response = await client.request(
                method, f"{BODYSWAPR_BASE}{path}", headers=headers, json=json_body
            )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Could not reach BodySwapr. No session was confirmed.") from exc
    try:
        payload = response.json()
    except ValueError:
        payload = {"message": "BodySwapr returned an unreadable response."}
    if not response.is_success:
        error = payload.get("error", "BODYSWAPR_ERROR") if isinstance(payload, dict) else "BODYSWAPR_ERROR"
        message = payload.get("message", "BodySwapr rejected the request.") if isinstance(payload, dict) else "BodySwapr rejected the request."
        raise HTTPException(status_code=response.status_code, detail={"code": error, "message": message})
    return payload


def _session_token(session_id: str) -> str:
    # Stateless HMAC token: valid across backend workers/restarts and bound to one session.
    import hashlib
    import hmac
    import time
    expiry = int(time.time()) + 2 * 60 * 60
    message = f"busywallet-full-person:{session_id}:{expiry}".encode()
    signature = hmac.new(_require_api_key().encode(), message, hashlib.sha256).digest()
    return f"{expiry}.{base64.urlsafe_b64encode(signature).decode().rstrip('=')}"


def _authorize_session(session_id: str, token: str | None) -> None:
    import hashlib
    import hmac
    import time
    if not token or "." not in token:
        raise HTTPException(status_code=401, detail="A valid session token is required.")
    try:
        expiry_text, signature = token.split(".", 1)
        expiry = int(expiry_text)
    except (ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid session token.")
    if expiry < int(time.time()) or expiry > int(time.time()) + 2 * 60 * 60 + 60:
        raise HTTPException(status_code=401, detail="Session token has expired.")
    message = f"busywallet-full-person:{session_id}:{expiry}".encode()
    expected = base64.urlsafe_b64encode(
        hmac.new(_require_api_key().encode(), message, hashlib.sha256).digest()
    ).decode().rstrip("=")
    if not hmac.compare_digest(signature, expected):
        raise HTTPException(status_code=403, detail="Session token does not authorize this session.")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": APP_VERSION}


@app.get("/api/capabilities")
async def capabilities(x_app_access_code: str | None = Header(default=None)) -> dict:
    _require_app_access(x_app_access_code)
    if not BODYSWAPR_API_KEY:
        return {
            "face_swap_live": False,
            "engine_status": "not_installed",
            "full_person_live": False,
            "full_person_processing": False,
            "full_person_status": "api_key_not_configured",
            "provider": "BodySwapr",
            "transport": "xmax_web_sdk",
            "stores_camera_frames": False,
            "note": "Add the BodySwapr API key to the backend environment to check account access.",
        }
    try:
        contract = await _provider_request("GET", "/v1/realtime-video-model-4/contract")
    except HTTPException as exc:
        return {
            "face_swap_live": False,
            "full_person_live": False,
            "full_person_processing": False,
            "full_person_status": "provider_check_failed",
            "provider": "BodySwapr",
            "transport": "xmax_web_sdk",
            "note": str(exc.detail),
        }
    sdk = contract.get("sdk") or {}
    features = contract.get("features") or {}
    billing = contract.get("billing") or {}
    available = (
        contract.get("available") is True
        and contract.get("contract") == "realtime-video-model-4"
        and sdk.get("package") == "@xmaxai/web-sdk"
        and str(sdk.get("version")) == "1.1.5"
        and sdk.get("environment") == "global"
        and sdk.get("realtime_model") == "x2_1"
        and features.get("transport") == "xmax_web_sdk"
    )
    status = "ready" if available else (
        "model_unavailable" if contract.get("available") is not True else "sdk_contract_mismatch"
    )
    return {
        "face_swap_live": False,
        "full_person_live": available,
        "full_person_processing": available,
        "full_person_status": status,
        "provider": "BodySwapr",
        "transport": "xmax_web_sdk",
        "sdk_version": sdk.get("version"),
        "realtime_model": sdk.get("realtime_model"),
        "credits_per_second": billing.get("credits_per_second"),
        "billing_mode": billing.get("mode"),
        "stores_camera_frames": False,
        "note": "BodySwapr full-body model and SDK contract are compatible." if available else ("The full-body model is not enabled for this BodySwapr account right now." if contract.get("available") is not True else "BodySwapr returned an unexpected SDK contract. Full-body mode is disabled until the integration is updated."),
    }


@app.post("/api/sessions")
async def create_session(request: SessionRequest, x_app_access_code: str | None = Header(default=None)) -> dict:
    _require_app_access(x_app_access_code)
    if not request.source_person_consent or not request.likeness_owner_consent:
        raise HTTPException(status_code=403, detail="Consent from both people is required.")
    if not request.disclosure_enabled:
        raise HTTPException(status_code=403, detail="Visible AI-altered-video disclosure is required.")
    if request.mode == "full_person_live":
        created = await _provider_request(
            "POST",
            "/v1/realtime-video-model-4/sessions",
            json_body={"client_reference": f"busywallet-{uuid.uuid4()}"},
            idempotency_key=str(uuid.uuid4()),
        )
        if not created.get("success") or not created.get("session_id") or not created.get("transport"):
            raise HTTPException(status_code=502, detail="BodySwapr did not return a complete realtime session.")
        return {
            "session_id": created["session_id"],
            "session_token": _session_token(created["session_id"]),
            "status": created.get("status", "connecting"),
            "model": created.get("model", "realtime-video-model-4"),
            "transport": created["transport"],
            "heartbeat": created.get("heartbeat", {"interval_ms": 3000}),
            "output_sample": created.get("output_sample", {"width": 32, "height": 18}),
            "billing": created.get("billing", {}),
            "processed_video_available": False,
            "message": "Session created. Start the client SDK and wait for verified transformed frames.",
        }
    return {
        "session_token": None,
        "status": "engine_unavailable",
        "message": "The existing face-only inference backend is not configured.",
        "processed_video_available": False,
    }


@app.post("/api/full-person/sessions/{session_id}/heartbeat")
async def heartbeat(
    body: HeartbeatRequest,
    session_id: str = Path(pattern=r"^[A-Za-z0-9_-]{10,128}$"),
    x_session_token: str | None = Header(default=None),
    x_app_access_code: str | None = Header(default=None),
) -> dict:
    _require_app_access(x_app_access_code)
    _authorize_session(session_id, x_session_token)
    payload = body.model_dump(exclude_none=True)
    return await _provider_request(
        "POST", f"/v1/realtime-video-model-4/sessions/{session_id}/heartbeat",
        json_body=payload,
    )


@app.get("/api/full-person/sessions/{session_id}")
async def session_status(
    session_id: str = Path(pattern=r"^[A-Za-z0-9_-]{10,128}$"),
    x_session_token: str | None = Header(default=None),
    x_app_access_code: str | None = Header(default=None),
) -> dict:
    _require_app_access(x_app_access_code)
    _authorize_session(session_id, x_session_token)
    return await _provider_request("GET", f"/v1/realtime-video-model-4/sessions/{session_id}")


@app.post("/api/full-person/sessions/{session_id}/stop")
async def stop_session(
    session_id: str = Path(pattern=r"^[A-Za-z0-9_-]{10,128}$"),
    x_session_token: str | None = Header(default=None),
    x_app_access_code: str | None = Header(default=None),
) -> dict:
    _require_app_access(x_app_access_code)
    _authorize_session(session_id, x_session_token)
    return await _provider_request("POST", f"/v1/realtime-video-model-4/sessions/{session_id}/stop")


@app.post("/api/full-person/sessions/{session_id}/recover")
async def recover_session(
    session_id: str = Path(pattern=r"^[A-Za-z0-9_-]{10,128}$"),
    x_session_token: str | None = Header(default=None),
    x_app_access_code: str | None = Header(default=None),
) -> dict:
    _require_app_access(x_app_access_code)
    _authorize_session(session_id, x_session_token)
    return await _provider_request("POST", f"/v1/realtime-video-model-4/sessions/{session_id}/recover")
