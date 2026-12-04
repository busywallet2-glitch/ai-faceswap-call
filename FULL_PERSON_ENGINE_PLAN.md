# Full-person realtime integration plan — BodySwapr

## Selected provider

Busywallet's full-person live mode is wired to BodySwapr's documented **Realtime Video Model 4 - Full Body API** and browser transport `@xmaxai/web-sdk@1.1.5`. This is distinct from BodySwapr's Real-Time Lucy 3 API; Lucy 3 and its rtc3/LiveKit transports are not compatible with the full-body model.

Official developer documentation: https://bodyswapr.com/developers

## Implemented integration

- Backend contract check: `GET /v1/realtime-video-model-4/contract`.
- Backend session creation with idempotency key and opaque per-session client reference.
- Permanent BodySwapr key stays in the backend environment. Browser receives only the session-scoped temporary key and a session-bound HMAC token.
- Browser uploads the authorized full-body reference image through the SDK's storage service.
- Camera video track is cloned and passed to `createExternalVideoStream`; the SDK creates the realtime output.
- SDK output is rendered in a visible on-screen view and copied to a disclosed canvas-capture track.
- The disclosed track is bridged into the existing PeerJS video sender with `RTCRtpSender.replaceTrack`; the normal camera track is restored when full-body mode stops.
- Backend proxies 3-second output-proof heartbeats, status, stop and recovery.
- Session creation is gated by camera-subject consent, likeness-owner permission and persistent AI-altered disclosure.
- Dockerfile and backend deployment instructions are included.

## Account and deployment requirements

1. BodySwapr API access must be approved for the account.
2. Realtime Video Model 4 must be enabled for the account.
3. Add credits; the contract endpoint reports the current rate. BodySwapr documents that credits are charged only after verified transformed output and that unused reservation is refunded.
4. Deploy `backend/` over HTTPS.
5. Set `BODYSWAPR_API_KEY`, `BUSYWALLET_APP_ACCESS_CODE`, and `ALLOWED_ORIGINS` in the backend host's private environment configuration.
6. Enter the deployed backend URL and private app access code in the Busywallet full-person panel.

## Verification still required

The source integration is implemented, but a live account key and deployed backend are not available in this repository session. Therefore these items remain unverified:

- BodySwapr contract reports `available: true` for the user's account.
- SDK CDN module resolves correctly in Android Chrome and the intended desktop WebView.
- Full-body reference upload passes provider validation.
- SDK produces stable transformed frames with acceptable latency and quality.
- 3-second heartbeats are accepted and billing/stop settlement are reflected correctly.
- The disclosed output canvas track replaces the active PeerJS sender and restores the original processed camera track after stop.
- Two-device Android call test, network interruption and low-credit handling.

Do not advertise the full-person mode as production-ready until those checks pass. The private access code is only a private-beta gate, not a complete customer authentication, quota, or anti-abuse system.
