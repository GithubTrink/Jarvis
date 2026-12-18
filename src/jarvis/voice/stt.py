"""Spracherkennung: Port ``Erkenner`` (Audio herein, Text heraus)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np

RATE = 16000  # Abtastrate aller Erkenner (mono, float32 in [-1, 1])


@runtime_checkable
class Erkenner(Protocol):
    def erkenne(self, audio: np.ndarray) -> str: ...
