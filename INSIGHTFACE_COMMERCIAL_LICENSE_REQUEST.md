# InsightFace commercial licensing request — Busywallet AI Face Swap

**Status: NOT APPROVED — do not ship restricted weights in a paid build until written authorization is received.**

## Product and intended deployment

- Product: Busywallet AI Face Swap
- Repository: https://github.com/busywallet2-glitch/ai-faceswap-call
- Platforms: Android (Google Play), Windows desktop installer, and browser version.
- Commercial model: paid consumer app; current proposed price is USD 4.99. Please confirm whether the licence must also cover in-app purchases, subscriptions, free trials, promotional builds, and future price changes.
- Function: user-selected face replacement in a live camera/video-call preview. The app is intended for users to process their own likeness or a likeness for which they have explicit, verifiable permission.
- Safety controls: explicit likeness-owner consent, visible AI-altered-video disclosure, and prohibition on identity verification bypass, fraud, non-consensual intimate imagery, harassment, and deceptive impersonation.
- Distribution: end-user installs of the Android and Windows applications; clarify whether model weights may be embedded in installers, downloaded after installation, or must remain server-side.

## Rights and technical details to request

Please confirm in writing:

1. Whether commercial rights are available for inswapper_128.onnx and the associated required InsightFace recognition/detection model weights used by the current integration, or whether a newer supported live face-swap model is recommended.
2. Whether the licence explicitly permits paid consumer applications, including Google Play distribution, Windows desktop distribution, and browser delivery.
3. Whether redistribution/embedding of model weights in APK/EXE packages is permitted, or whether weights must be delivered through an authenticated download or hosted API.
4. Whether offline/on-device inference is permitted on Android and Windows, and whether a server-hosted inference deployment is also covered.
5. Whether the licence is per app, developer/company, install, active user, device, request, or revenue tier; minimum fees, royalties, renewals, and support charges.
6. Any limits on territories, users, concurrent sessions, usage volume, and sublicensing to end users.
7. The exact model versions, model files, runtime requirements, SDK/API documentation, and supported Android/Windows hardware.
8. Whether evaluation weights or a time-limited evaluation licence can be provided before purchase.
9. Required attribution, end-user notices, watermarking, recordkeeping, consent evidence, and data-retention requirements.
10. The licence agreement and written confirmation of the permitted use before production release.

## Release gate

Do not include or enable non-commercial InsightFace model weights in any paid or public production release until all of the following are complete:

- InsightFace has approved this exact product and use case in writing.
- A signed commercial agreement covers all intended platforms, distribution methods, and model files.
- The exact approved weights and checksums are recorded.
- The application and privacy disclosures match the approved deployment.
- The inference adapter is implemented and tested on physical Android hardware and supported Windows hardware.
- Security, consent, disclosure, session cleanup, latency, frame stability, and release tests pass.

A successful APK/EXE build or automated CI run is not proof of a working face-swap engine or a commercial licence.
