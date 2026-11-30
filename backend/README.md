# Face-only live replacement backend (foundation)

This folder contains the API foundation for Busywallet AI Face Swap. It is **not a working face-swap engine**. The service currently exposes health and capability endpoints plus consent checks. It does not replace faces, process live frames, or return a video track.

## Product scope

The intended feature is face-only identity replacement during a live camera/video call. The source person's body, clothing, pose, and background must remain unchanged. This backend is not intended to perform full-body identity replacement.

## Run locally

Requires Python 3.10+.

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Check:
- `GET http://127.0.0.1:8000/health`
- `GET http://127.0.0.1:8000/api/capabilities`

The API intentionally reports `face_swap_live: false`. Setting `FACE_SWAP_ENGINE_READY=true` does not install an adapter or enable inference.

## Required live pipeline

1. The user starts the camera and receives a clear camera-permission prompt.
2. The source person explicitly consents to live processing.
3. The likeness owner explicitly authorizes use of the selected face.
4. A visible AI-altered-video disclosure remains on throughout the call.
5. An authenticated, encrypted transport sends frames to a licensed inference worker.
6. The worker replaces only the face and preserves the source body, clothing, pose, and scene.
7. The processed video track is returned and attached to the existing WebRTC call.
8. Session state is cleared when the call ends; camera frames are not retained by default.

Consent flags in this prototype are not identity verification or proof of authorization.

## Current limitations and release gates

- No model weights or inference implementation are included.
- No WebSocket/WebRTC frame-processing endpoint exists.
- No processed video track is produced.
- No authentication, session expiry, rate limiting, or production abuse controls are implemented.
- The API must not be exposed publicly as a camera-processing service until those controls and TLS are in place.
- Do not bundle or use InsightFace/InSwapper assets in a paid release without written commercial authorization covering this exact product and distribution method.
- The engine-ready environment flag is informational only; the code keeps adapter availability false.

## Engine adapter contract

`app/engine.py` defines `FaceSwapEngine`. A real adapter must identify the model, version, and device; support face-only replacement and temporal continuity; process timestamped frames with isolated per-session state; and release that state when the session closes.

The contract is not an inference implementation. It must only be connected after the model and all dependencies have appropriate commercial rights, and after physical-device and end-to-end call tests pass.

## Tests

From the `backend` directory:

```bash
pip install -r requirements-dev.txt
pytest -q
```

Tests verify the API foundation and adapter contract. They do not verify model quality, GPU inference, live video transport, or real-time performance.
