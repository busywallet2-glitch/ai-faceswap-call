# Busywallet Windows desktop build

The Windows target packages the existing camera studio in an Electron desktop window. It serves the app from a loopback-only local HTTP origin so browser camera and microphone APIs have a secure context; it does not open the Chrome browser as the app UI.

## Build on GitHub

The **Build Windows Desktop Installer** workflow runs on pushes affecting the app or can be started manually from GitHub Actions. Download the `Busywallet-AI-Face-Swap-Windows` artifact from a successful run. It contains a Windows x64 NSIS installer.

## Build locally on Windows

Install Node.js 22 or newer, then run:

```powershell
npm install
npm run smoke
npm run desktop:start
npm run desktop:build:win
```

The installer is written to `dist-desktop`.

## Camera, microphone and GPU notes

The desktop wrapper grants camera/microphone permission only to the app's own loopback origin. External HTTPS links open in the system browser. The app's neural face-swap code still depends on the existing browser model downloads, GPU/WebGPU support, and third-party model licences. Packaging the desktop installer does not certify real-time face replacement, WhatsApp/Signal virtual-camera integration, or compatibility with every Windows GPU. Those require tests on the actual laptop and a separately licensed inference model for commercial use.
