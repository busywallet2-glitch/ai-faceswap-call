# Android preview APK

The GitHub Actions workflow builds an **unsigned debug APK for preview and sideload testing**. It is not a Play Store release, is not signed with a production release key, and should not be distributed as a production application.

## Download

1. Open the [Build Android preview APK workflow runs](https://github.com/busywallet2-glitch/ai-faceswap-call/actions/workflows/android-preview.yml).
2. Open the latest successful run on the `main` branch.
3. In the run's **Artifacts** section, download `Busywallet-AI-Face-Swap-Android-Preview`.
4. Extract the downloaded ZIP. The APK inside is named `app-debug.apk`.

The artifact is temporary and expires according to the retention period configured in the workflow. Re-run the workflow to create a fresh artifact.

## Install on an Android device

1. Transfer `app-debug.apk` to the Android device.
2. Open the APK using the device's file manager.
3. If Android blocks the install, allow the file manager or browser you used to install unknown apps, then retry. Disable that permission again after installation if you do not need it.
4. Open **Busywallet AI Studio** and grant camera and microphone access only when you intend to use those features.

Only install APKs built from source you trust. Android may show a warning because this preview is not distributed through Play Protect-certified Play Store release channels.

## What this build includes

- Capacitor Android wrapper around the web studio.
- Android manifest declarations for internet, camera, microphone, and audio settings.
- HTTPS WebView scheme and mixed-content restrictions.
- The current browser studio and its local web assets.

## Known limitations

- This is a debug build, not a signed production release.
- Camera, microphone, neural inference, WebRTC calls, and Android WebView behavior still require physical-device testing.
- The browser face-swap model stack has non-commercial licensing restrictions; this preview does not grant commercial usage rights.
- Full-person processing requires a separately deployed and configured backend with approved provider access.
- Voice Studio requires its separately deployed backend and server-side provider configuration.
- A successful CI build proves packaging completed; it does not prove live camera processing, calls, or provider integrations work on a particular phone.

## Before a production Android release

A release pipeline still needs a protected Android signing key, release signing configuration, a versioning policy, Play Console setup, privacy/data-safety declarations, a reviewed permission and SDK inventory, and physical-device QA. Never commit a keystore or signing passwords to the repository.
