"""Standalone BUSYWALLET AI voice-cloning API.

Deploy as a separate Render web service. Keep ELEVENLABS_API_KEY server-side.
Only clone voices when the voice owner has explicitly authorized the recording.
"""
from __future__ import annotations

import os
import secrets

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "").strip()
BUSYWALLET_APP_ACCESS_CODE = os.getenv("BUSYWALLET_APP_ACCESS_CODE", "").strip()
ALLOWED_ORIGINS = [x.strip() for x in os.getenv(
    "ALLOWED_ORIGINS", "https://busywallet2-glitch.github.io"
).split(",") if x.strip()]
MAX_AUDIO_BYTES = 25 * 1024 * 1024

app = FastAPI(title="BUSYWALLET AI Voice API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-App-Access-Code", "X-Voice-Owner-Consent", "X-Voice-Name"],
)


def require_access(code: str | None) -> None:
    if not BUSYWALLET_APP_ACCESS_CODE:
        raise HTTPException(503, "Set BUSYWALLET_APP_ACCESS_CODE in the service environment.")
    if not code or not secrets.compare_digest(code, BUSYWALLET_APP_ACCESS_CODE):
        raise HTTPException(403, "Invalid app access code.")


def require_elevenlabs() -> str:
    if not ELEVENLABS_API_KEY:
        raise HTTPException(503, "ElevenLabs is not connected. Add ELEVENLABS_API_KEY to Render secrets.")
    return ELEVENLABS_API_KEY


class SpeechRequest(BaseModel):
    voice_id: str = Field(min_length=5, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    text: str = Field(min_length=1, max_length=5000)
    model_id: str = Field(default="eleven_multilingual_v2", pattern=r"^(eleven_multilingual_v2|eleven_turbo_v2_5)$")

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Speech text cannot be blank.")
        return value

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Speech text cannot be blank.")
        return value


@app.get("/health")
async def health():
    return {"status": "ok", "service": "busywallet-voice", "version": "1.0.0"}


@app.post("/api/voices/clone")
async def clone_voice(
    request: Request,
    x_app_access_code: str | None = Header(default=None),
    x_voice_owner_consent: str | None = Header(default=None),
    x_voice_name: str | None = Header(default=None),
):
    require_access(x_app_access_code)
    if x_voice_owner_consent != "true":
        raise HTTPException(403, "Explicit permission from the voice owner is required.")
    name = (x_voice_name or "").strip()
    if not name or len(name) > 80 or any(ord(char) < 32 for char in name):
        raise HTTPException(422, "Provide a voice name of 1–80 printable characters.")
    content_type = request.headers.get("content-type", "audio/wav").split(";")[0].lower()
    allowed = {"audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/mp4",
               "audio/m4a", "audio/webm", "audio/ogg", "audio/flac"}
    if content_type not in allowed:
        raise HTTPException(415, "Use MP3, WAV, M4A, WebM, OGG or FLAC audio.")
    declared_length = request.headers.get("content-length")
    if declared_length:
        try:
            if int(declared_length) > MAX_AUDIO_BYTES:
                raise HTTPException(413, "Upload a supported audio recording up to 25 MB.")
        except ValueError:
            raise HTTPException(400, "Invalid content length.")
    chunks: list[bytes] = []
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Upload a supported audio recording up to 25 MB.")
        chunks.append(chunk)
    audio = b"".join(chunks)
    if not audio:
        raise HTTPException(400, "The audio recording is empty.")
    key = require_elevenlabs()
    filename = "voice-sample" + {
        "audio/mpeg": ".mp3", "audio/mp3": ".mp3", "audio/wav": ".wav",
        "audio/x-wav": ".wav", "audio/mp4": ".m4a", "audio/m4a": ".m4a",
        "audio/webm": ".webm", "audio/ogg": ".ogg", "audio/flac": ".flac"
    }.get(content_type, ".audio")
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            upstream = await client.post(
                "https://api.elevenlabs.io/v1/voices/add",
                headers={"xi-api-key": key},
                data={"name": name, "description": "User-authorized BUSYWALLET AI voice clone"},
                files={"files": (filename, audio, content_type)},
            )
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Could not reach the voice provider.") from exc
    if not upstream.is_success:
        raise HTTPException(502, "The voice provider rejected the sample. Check its supported formats and account permissions.")
    try:
        data = upstream.json()
    except ValueError as exc:
        raise HTTPException(502, "The voice provider returned an invalid response.") from exc
    if not isinstance(data, dict) or not data.get("voice_id"):
        raise HTTPException(502, "Provider did not return a voice ID.")
    return {"voice_id": data["voice_id"], "name": name, "provider": "ElevenLabs"}


@app.post("/api/speech")
async def generate_speech(
    body: SpeechRequest,
    x_app_access_code: str | None = Header(default=None),
):
    require_access(x_app_access_code)
    key = require_elevenlabs()
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            upstream = await client.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{body.voice_id}",
                headers={"xi-api-key": key, "Accept": "audio/mpeg", "Content-Type": "application/json"},
                json={"text": body.text, "model_id": body.model_id,
                      "voice_settings": {"stability": 0.5, "similarity_boost": 0.8}},
            )
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Could not reach the voice provider.") from exc
    if not upstream.is_success:
        raise HTTPException(502, "Speech generation failed at the voice provider. Check the voice ID, account access and usage limits.")
    response_type = upstream.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if response_type not in {"audio/mpeg", "audio/mp3"} or not upstream.content:
        raise HTTPException(502, "The voice provider returned an invalid audio response.")
    return Response(content=upstream.content, media_type="audio/mpeg",
                    headers={"Content-Disposition": 'attachment; filename="busywallet-voice.mp3"',
                             "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
