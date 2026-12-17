"""Audiodateien laden (ARCH-001): über ffmpeg als float32, mono, 16 kHz (PyAV passte nicht, SPIKE-003)."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from jarvis.sec.umgebung import starte
from jarvis.voice.stt import RATE


def lade_audio(pfad: Path, rate: int = RATE) -> np.ndarray:
    roh = starte(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(pfad), "-f", "s16le",
                 "-ac", "1", "-ar", str(rate), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(roh, "<i2").astype(np.float32) / 32768.0
