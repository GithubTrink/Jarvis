"""Synthetisches Audio für die Tests des Audioeingangs (TASK-020): Stille, Rauschen, Sprachersatz.

Kein Mikrofon, keine echten Aufnahmen: Sprachersatz sind Silben aus einem modulierten Ton mit kurzen Lücken.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

RATE = 16000


def stille(dauer_s: float) -> np.ndarray:
    return np.zeros(int(dauer_s * RATE), dtype=np.float32)


def rauschen(dauer_s: float, dbfs: float = -60.0, saat: int = 0) -> np.ndarray:
    amplitude = 10 ** (dbfs / 20)
    return (np.random.default_rng(saat).standard_normal(int(dauer_s * RATE)) * amplitude).astype(np.float32)


def silbe(dauer_s: float = 0.2, frequenz: float = 180.0, amplitude: float = 0.3) -> np.ndarray:
    t = np.arange(int(dauer_s * RATE)) / RATE
    ton = np.sin(2 * np.pi * frequenz * t) + 0.4 * np.sin(2 * np.pi * 2.5 * frequenz * t)
    return (amplitude * ton / 1.4).astype(np.float32)


def sprachersatz(silben: int = 6, luecke_s: float = 0.1, frequenz: float = 180.0) -> np.ndarray:
    teile = []
    for i in range(silben):
        teile.append(silbe(0.15 + 0.05 * (i % 3), frequenz + 15 * (i % 4)))
        if i < silben - 1:
            teile.append(stille(luecke_s))
    return np.concatenate(teile)


def schreibe_wav(pfad: Path, audio: np.ndarray, rate: int = RATE, kanaele: int = 1) -> Path:
    daten = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    if kanaele > 1:
        daten = np.repeat(daten[:, None], kanaele, axis=1)
    with wave.open(str(pfad), "wb") as w:
        w.setnchannels(kanaele)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(daten.tobytes())
    return pfad
