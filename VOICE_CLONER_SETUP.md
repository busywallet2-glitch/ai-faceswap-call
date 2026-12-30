# BUSYWALLET AI Voice Cloner

The voice studio is available at `/voice-studio.html` after the static site deploys.

## Deploy the voice API on Render

Create a separate **Web Service** from this repository:
- Runtime: Docker
- Dockerfile Path: `./backend/Dockerfile.voice`
- Docker Context: `.`
- Health Check Path: `/health`

Set these private environment variables in Render:
- `ELEVENLABS_API_KEY`: an API key from the ElevenLabs account, with voice-cloning and text-to-speech permissions.
- `BUSYWALLET_APP_ACCESS_CODE`: the same private app access code used by the web studio.
- `ALLOWED_ORIGINS`: `https://busywallet2-glitch.github.io,https://localhost` (include `https://localhost` for the Capacitor Android app) (add the exact production site origin if it differs).

Then open `voice-studio.html`, enter the new Render service's HTTPS URL and app access code, upload an authorized voice sample, and create a clone. The returned voice ID is used for speech generation.

## Important

- The ElevenLabs key is read only by the server and is never sent to the browser.
- The API requires an explicit voice-owner consent confirmation for each clone request.
- Use only your own voice or a voice for which you have explicit authorization. Do not impersonate people or mislead listeners.
- The service does not persist uploaded recordings. Audio is forwarded to ElevenLabs for processing; review ElevenLabs' retention and account terms before production use.
- Provider usage may incur charges. Check the account's plan and usage limits before testing.
- The studio and API are separate from the face-swap inference engine. This adds voice cloning and speech generation; it does not yet provide real-time voice conversion during a live call.
