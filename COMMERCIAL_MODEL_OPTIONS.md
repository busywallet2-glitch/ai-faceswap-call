# No-cost commercial model review

Status: reviewed on 2026-11-30. No model weights are approved for this product yet.

## Decision

Do not pay for InsightFace at this stage, and do not use its non-commercial weights in the paid app. Keep the existing inference adapter disabled. A zero-licence-fee replacement must have commercial rights for every required component: face detector, identity embedding model, embedding converter, face-swap generator, face parser/occlusion model, and runtime.

A model's source-code licence does not automatically cover pretrained weights or the other models in its pipeline.

## Candidates reviewed

### GHOST (Apache-2.0 face-swapper weights)

FaceFusion's model catalogue identifies GHOST 1/2/3 as Apache-2.0. This is a promising candidate for the generator stage. However, FaceFusion's current GHOST pipeline also loads a CrossFace embedding converter and starts from a 512-dimensional face identity embedding. The standard FaceFusion pipeline uses ArcFace/InsightFace recognition assets, which are listed as non-commercial. Therefore GHOST alone is not a complete, verified commercial-clean stack for this app.

Before adopting GHOST, verify the precise licence and redistribution terms for the exact CrossFace converter file, identify a commercially permitted compatible identity-embedding model, and test whether the replacement embedding is technically compatible. Do not assume a detector/landmarker such as MediaPipe supplies identity embeddings; it does not.

References:
- FaceFusion model licence catalogue: https://docs.facefusion.io/introduction/licenses
- FaceFusion GHOST model configuration: https://github.com/facefusion/facefusion/blob/master/facefusion/processors/modules/face_swapper/core.py
- FaceFusion recognition pipeline and model choices must be checked against the exact pinned release.

### AlphaFace

The upstream repository code is MIT, but that does not settle the model-weight licence. The FaceFusion asset catalogue marks AlphaFace as non-commercial, and its upstream demo also requires an ArcFace model. Do not use it in the paid app without written confirmation covering both weights and dependencies.

References:
- https://github.com/andrewyu90/Alphaface_Official
- https://docs.facefusion.io/introduction/licenses

### SimSwap, InSwapper, HyperSwap, BlendSwap

These are not acceptable no-payment substitutes for the paid app based on their published model terms: SimSwap and InSwapper are non-commercial, HyperSwap is ResearchRAIL, and BlendSwap is non-commercial.

References:
- https://docs.facefusion.io/introduction/licenses
- https://github.com/robert-schmidt/browser-inswapper

## What can be used now

The app can continue using permissively licensed camera, UI, calling, and face-tracking components, subject to their exact dependency versions and notices. MediaPipe face landmarks can track geometry, but landmark tracking alone cannot perform realistic identity replacement. The old triangle-warp preview is not an acceptable substitute and remains disabled as a realistic face-swap claim.

## Engineering release gate

1. Keep restricted InsightFace, InSwapper, SimSwap, HyperSwap, and AlphaFace model weights out of the paid build.
2. Do not mark live face replacement as ready unless a complete compatible model stack has been licence-checked.
3. Prefer a stack whose model weights and code explicitly allow commercial use and redistribution, or a model trained in-house from properly licensed/consented data.
4. Add visible synthetic-media disclosure and require informed permission from the person whose likeness is used.
5. Validate on real Android hardware and supported Windows GPUs before claiming real-time performance.

This review does not provide legal advice. The exact upstream licence texts and model asset terms control.
