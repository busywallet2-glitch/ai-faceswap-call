"""Adapter contract for a future consent-gated, face-only live swap engine.

This module defines an interface only. It does not load model weights or perform
inference. A production adapter must use commercially authorized model assets,
preserve the source person's body and scene, and maintain temporal continuity.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class EngineInfo:
    name: str
    version: str
    device: str
    supports_temporal_video: bool
    supports_face_swap: bool


class FaceSwapEngine(Protocol):
    """Contract for face-only replacement in a live video stream."""

    @property
    def info(self) -> EngineInfo:
        ...

    async def initialize(self) -> None:
        """Load authorized model assets and allocate the inference device."""
        ...

    async def process_frame(
        self,
        *,
        session_id: str,
        frame_jpeg: bytes,
        timestamp_ms: int,
    ) -> bytes:
        """Return a processed JPEG frame; do not alter body or background."""
        ...

    async def close_session(self, session_id: str) -> None:
        """Release all per-session identity and temporal state."""
        ...

    async def shutdown(self) -> None:
        """Release model and accelerator resources."""
        ...


def validate_engine(engine: object) -> EngineInfo:
    """Reject incomplete adapters; readiness must never come from config alone."""
    required_methods = ("initialize", "process_frame", "close_session", "shutdown")
    if any(not callable(getattr(engine, name, None)) for name in required_methods):
        raise TypeError("Engine does not implement the face-swap adapter contract.")

    info = getattr(engine, "info", None)
    if not isinstance(info, EngineInfo):
        raise TypeError("Engine must expose valid EngineInfo metadata.")
    if not info.supports_face_swap:
        raise ValueError("Adapter does not support face-only replacement.")
    if not info.supports_temporal_video:
        raise ValueError("Adapter does not preserve temporal video continuity.")
    if not all(value.strip() for value in (info.name, info.version, info.device)):
        raise ValueError("Engine metadata must identify model, version, and device.")
    return info


@dataclass(frozen=True)
class FullPersonEngineInfo:
    """Capabilities required for identity-conditioned full-person video synthesis."""

    name: str
    version: str
    device: str
    supports_full_person_identity: bool
    supports_temporal_video: bool
    supports_segmentation: bool
    supports_occlusion_handling: bool


class FullPersonEngine(Protocol):
    """Contract for replacing a consenting subject's complete visible appearance."""

    @property
    def info(self) -> FullPersonEngineInfo:
        ...

    async def initialize(self) -> None:
        """Load fully authorized model assets and allocate inference resources."""
        ...

    async def process_frame(
        self,
        *,
        session_id: str,
        frame_jpeg: bytes,
        timestamp_ms: int,
    ) -> bytes:
        """Return a temporally coherent, full-person transformed frame."""
        ...

    async def close_session(self, session_id: str) -> None:
        """Release identity and temporal state for one session."""
        ...

    async def shutdown(self) -> None:
        """Release model and accelerator resources."""
        ...


def validate_full_person_engine(engine: object) -> FullPersonEngineInfo:
    """Reject adapters that only swap faces or lack full-body temporal handling."""
    required_methods = ("initialize", "process_frame", "close_session", "shutdown")
    if any(not callable(getattr(engine, name, None)) for name in required_methods):
        raise TypeError("Engine does not implement the full-person adapter contract.")

    info = getattr(engine, "info", None)
    if not isinstance(info, FullPersonEngineInfo):
        raise TypeError("Engine must expose valid FullPersonEngineInfo metadata.")
    if not info.supports_full_person_identity:
        raise ValueError("Adapter does not support full-person identity replacement.")
    if not info.supports_temporal_video:
        raise ValueError("Adapter does not preserve temporal video continuity.")
    if not info.supports_segmentation:
        raise ValueError("Adapter does not segment the complete visible person.")
    if not info.supports_occlusion_handling:
        raise ValueError("Adapter does not handle hands, objects and scene occlusion.")
    if not all(value.strip() for value in (info.name, info.version, info.device)):
        raise ValueError("Engine metadata must identify model, version and device.")
    return info
