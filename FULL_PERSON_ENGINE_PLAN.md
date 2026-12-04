# Full-person live replacement: implementation boundary

## Current state

The browser app currently has an experimental face-only inference path, pose landmarks and person-segmentation diagnostics, plus browser-to-browser WebRTC calling. Pose tracking and a segmentation mask do not create a new person's appearance. The full-person panel therefore reports engine availability from the backend and does not pretend that the existing face model can replace a body.

## Required inference adapter

A production full-person adapter must provide all of the following:

- Full-person identity-conditioned synthesis for the visible head, hair, torso, clothing, arms, hands and legs—not face-only replacement, pose skeletons, or wardrobe recoloring.
- Person segmentation and temporal tracking with stable identity through turns, movement and partial occlusion.
- Occlusion ordering for hands, hair, objects and scene background; stable edges and color/lighting adaptation.
- A streaming frame interface with timestamps, bounded latency, frame dropping/back-pressure, GPU memory management and deterministic cleanup.
- Explicitly licensed model code, weights, identity encoders, segmentation models and all transitive dependencies for the intended distribution and commercial use.
- A safety policy requiring consent from the camera subject and likeness owner, with a persistent visible AI-altered-video disclosure.

The Python FullPersonEngine protocol is a contract only. No inference model is bundled or activated by this change. The API reports full_person_live=false until an adapter is actually registered and integration-tested.

## Live call integration

After a licensed adapter exists, the backend needs an authenticated, encrypted low-latency media transport (normally WebRTC with TURN where needed). The transformed video must replace the outgoing camera video while retaining one stable sender track; audio remains separate and is never cloned by this body pipeline. The client should negotiate a processed video stream only after a successful engine handshake and should fall back to the normal camera on engine failure.

## Device and deployment expectations

GitHub Pages is static hosting and cannot run Python inference. A full-body generative model is unlikely to run smoothly on a typical Android browser without a compatible accelerator and carefully optimized model. The realistic first deployment is a GPU-backed service paired with the Android client. Measure end-to-end latency, dropped frames, GPU memory, thermal throttling and call stability on the actual target devices before enabling the feature.

## Release gates

Do not mark the mode as ready until:
1. Every model and weight licence is verified for the planned use.
2. Adapter conformance tests pass.
3. A consenting reference and source subject pass full-body movement/occlusion test footage.
4. Sustained live inference meets the product's latency and frame-rate target.
5. Two-party WebRTC tests pass on mobile networks, Wi-Fi and restrictive NATs.
6. The UI disclosure remains visible in local preview and remote call output.
