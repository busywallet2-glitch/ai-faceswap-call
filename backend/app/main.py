"""API foundation for the future face-only live replacement engine.

The service currently performs consent checks and reports capabilities only.
It does not synthesize, replace, stream, or record video.
"""
from __future__ import annotations

import os
from typing import Literal

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

APP_VERSION = "0.3.0"
ENGINE_CONFIGURED = os.getenv("FACE_SWAP_ENGINE_READY", "false").lower() == "true"
# This remains false until a real, licensed adapter is installed and tested.
INFERENCE_ADAPTER_AVAILABLE = False
FULL_PERSON_ENGINE_CONFIGURED = os.getenv("FULL_PERSON_ENGINE_READY", "false").lower() == "true"
# Remains false until a licensed full-person adapter passes conformance and integration tests.
FULL_PERSON_INFERENCE_ADAPTER_AVAILABLE = False
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:8000").split(",")
    if origin.strip()
]

app = FastAPI(
    title="Busywallet AI Face Swap API",
    version=APP_VERSION,
    description="Consent-gated live replacement API foundation. Full-person inference is not installed.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Session-Token"],
)


class SessionRequest(BaseModel):
    source_person_consent: bool = Field(
        ..., description="The person on camera consents to processing."
    )
    likeness_owner_consent: bool = Field(
        ..., description="The owner of the selected likeness authorizes its use."
    )
    disclosure_enabled: bool = Field(
        ..., description="A visible AI-altered-video disclosure is enabled."
    )
    mode: Literal["face_swap_live", "full_person_live"] = "face_swap_live"


class SessionResponse(BaseModel):
    session_token: str | None
    status: Literal["ready", "engine_unavailable"]
    message: str
    processed_video_available: bool


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "version": APP_VERSION}


@app.get("/api/capabilities")
async def capabilities() -> dict:
    live_ready = ENGINE_CONFIGURED and INFERENCE_ADAPTER_AVAILABLE
    if live_ready:
        engine_status = "ready"
    elif ENGINE_CONFIGURED:
        engine_status = "configured_without_adapter"
    else:
        engine_status = "not_installed"

    full_person_ready = (
        FULL_PERSON_ENGINE_CONFIGURED and FULL_PERSON_INFERENCE_ADAPTER_AVAILABLE
    )
    if full_person_ready:
        full_person_status = "ready"
    elif FULL_PERSON_ENGINE_CONFIGURED:
        full_person_status = "configured_without_adapter"
    else:
        full_person_status = "not_installed"

    return {
        "face_swap_live": live_ready,
        "engine_status": engine_status,
        "full_person_live": full_person_ready,
        "full_person_processing": full_person_ready,
        "full_person_status": full_person_status,
        "recorded_video": False,
        "transport": "not_implemented",
        "stores_camera_frames": False,
        "note": (
            "No full-person inference adapter or live video transport is installed."
            if not full_person_ready
            else "A full-person adapter is configured; transport still requires validation."
        ),
    }


@app.post("/api/sessions", response_model=SessionResponse)
async def create_session(
    request: SessionRequest,
    x_session_token: str | None = Header(default=None),
) -> SessionResponse:
    # Consent flags are a prototype gate, not proof of identity or authorization.
    if not request.source_person_consent or not request.likeness_owner_consent:
        raise HTTPException(status_code=403, detail="Consent from both people is required.")
    if not request.disclosure_enabled:
        raise HTTPException(status_code=403, detail="Visible AI-altered-video disclosure is required.")

    if request.mode == "full_person_live":
        # A configuration flag alone must never advertise full-person inference.
        if not (FULL_PERSON_ENGINE_CONFIGURED and FULL_PERSON_INFERENCE_ADAPTER_AVAILABLE):
            return SessionResponse(
                session_token=None,
                status="engine_unavailable",
                message=(
                    "Consent checks passed, but a licensed, tested full-person "
                    "inference adapter is not installed. No transformed stream was started."
                ),
                processed_video_available=False,
            )
        return SessionResponse(
            session_token=None,
            status="engine_unavailable",
            message="The full-person adapter is not connected to the live video transport yet.",
            processed_video_available=False,
        )

    # Do not issue a session token while there is no working face inference service.
    if not (ENGINE_CONFIGURED and INFERENCE_ADAPTER_AVAILABLE):
        return SessionResponse(
            session_token=None,
            status="engine_unavailable",
            message="Consent checks passed, but the face-swap inference engine is not installed.",
            processed_video_available=False,
        )

    # Readiness remains false until an adapter is actually registered and tested.
    return SessionResponse(
        session_token=None,
        status="engine_unavailable",
        message="No inference adapter is connected; live processing is unavailable.",
        processed_video_available=False,
    )
