# Busywallet backend — BodySwapr full-body realtime bridge

This service is a small authenticated proxy between the static Busywallet web app and BodySwapr's **Realtime Video Model 4 - Full Body API**. BodySwapr's browser SDK performs the realtime transformation; this backend keeps the permanent BodySwapr API key private and controls session creation, heartbeat/output proof, status, stop, and recovery.

## Required account setup

1. Create a BodySwapr account and request/obtain API access approval.
2. Create an API key in the BodySwapr app and add credits. The API key is shown only once.
3. Check that **Realtime Video Model 4 - Full Body** is available to the account. The backend's contract endpoint performs this check without starting a paid session.
4. Deploy this backend over HTTPS and set these environment variables in the hosting provider's private secrets panel:
   - `BODYSWAPR_API_KEY`: permanent BodySwapr key. Server only; never put it in GitHub Pages or browser code.
   - `BUSYWALLET_APP_ACCESS_CODE`: a separate private access code for this private beta. Enter it in the Busywallet studio's access-code field.
   - `ALLOWED_ORIGINS`: `https://busywallet2-glitch.github.io,https://localhost` (include `https://localhost` for the Capacitor Android app) (add any other exact trusted origins if needed).
5. Enter the deployed backend URL and private app access code in the Full-person replacement panel.

## One-click Render deployment

1. Push this repository branch to GitHub and open the repository in Render's Blueprint deployment flow: https://render.com/deploy
2. Select this repository and the `render.yaml` Blueprint.
3. In Render's environment setup, enter `BODYSWAPR_API_KEY` and create a separate strong `BUSYWALLET_APP_ACCESS_CODE`. Keep both as secret environment variables.
4. Deploy the service. Render will build `backend/Dockerfile` and check `/health`.
5. Copy the deployed HTTPS service URL into the Busywallet full-person panel, along with the app access code.

Do not put the BodySwapr key into GitHub, the frontend, a public issue, or a chat message. The BodySwapr API key is shown only once when created; if it is lost, create a replacement key and revoke the old one.

## Run locally

Requires Python 3.11+.

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
BODYSWAPR_API_KEY=your-server-key BUSYWALLET_APP_ACCESS_CODE=your-private-code ALLOWED_ORIGINS=http://localhost:8000 uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Docker deployment

From the repository root:

```bash
docker build -f backend/Dockerfile -t busywallet-api .
docker run --rm -p 8000:8000 -e BODYSWAPR_API_KEY -e BUSYWALLET_APP_ACCESS_CODE -e ALLOWED_ORIGINS busywallet-api
```

Configure the three environment variables in the host's secret/configuration panel. Do not add real keys to Dockerfiles, workflow files, or repository variables that are exposed to client builds.

## API routes

- `GET /health`: liveness check.
- `GET /api/capabilities`: authenticated BodySwapr contract check; free and does not create a session.
- `POST /api/sessions`: consent-gated BodySwapr session creation. Only the temporary session key and session token are returned to the browser.
- `POST /api/full-person/sessions/{session_id}/heartbeat`: validates output sample and proxies the required 3-second heartbeat.
- `GET /api/full-person/sessions/{session_id}`: session status.
- `POST /api/full-person/sessions/{session_id}/stop`: stops and settles the session.
- `POST /api/full-person/sessions/{session_id}/recover`: recovers an orphaned session.

Every route except health requires `X-App-Access-Code`; lifecycle routes additionally require the session-bound `X-Session-Token`. The token is HMAC-signed using the server-side BodySwapr key and is bound to one session. The permanent key is never returned to the client.

## Billing and privacy

BodySwapr documents verified-output-only billing. Session creation alone does not charge; the provider reserves credits after it confirms a minimum span of valid transformed output. The browser sends a 32×18 RGBA sample every 3 seconds. BodySwapr determines billable time, credits used, and refunds; Busywallet does not estimate or override billing. See the official [BodySwapr developer documentation](https://bodyswapr.com/developers).

The reference image is uploaded from the browser through the official SDK storage service. The Busywallet backend does not receive camera frames or reference-image bytes. Do not use a reference image or camera feed without informed permission. The outgoing call video includes a persistent AI-altered disclosure.

## Deployment and release limitations

- This backend must be deployed separately; GitHub Pages serves only the frontend.
- The account's API access and model availability must be approved by BodySwapr. A valid key alone does not guarantee the full-body model is enabled.
- The client SDK is loaded as the documented version `@xmaxai/web-sdk@1.1.5`; verify the SDK package/CDN distribution and browser support during staging.
- The private access code is a private-beta gate, not a complete multi-user identity or billing system. Do not expose a public commercial service until user authentication, per-user quotas, abuse controls, privacy disclosures, and support procedures are added.
- End-to-end testing on Android Chrome with two actual call participants is still required. Automated tests validate API contracts, not visual quality, latency, or model output quality.


## Automated backend tests

Install the development dependencies and run the API tests from the backend directory:

```bash
pip install -r requirements-dev.txt
pytest -q
```

The suite covers the BodySwapr session and consent contract plus Voice Studio access-code enforcement, explicit voice-owner consent, input validation, provider-key fail-closed behavior, and voice model allowlisting. Tests use mocked provider behavior and do not require live provider credentials or create billable sessions.
