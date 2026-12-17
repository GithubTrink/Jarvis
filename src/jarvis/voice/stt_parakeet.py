"""Adapter Parakeet TDT 0.6B v3 (ARCH-001 Nachtrag 2026-12-17): ONNX über ``onnx-asr``, int8 U8U8, 4 Threads.

Jedes Stück bekommt 0,3 s Stille an beiden Rändern. Das Modell wird nur aus dem lokalen Ordner geladen
(``HF_HUB_OFFLINE=1``), vorher werden die Prüfsummen der Einrichtung geprüft.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import numpy as np

from jarvis.voice.einrichtung import pruefe_modell
from jarvis.voice.stt import RATE

MODELL = "nemo-parakeet-tdt-0.6b-v3"
RAND_S = 0.3
THREADS = 4                  # SPIKE-041: 8 Threads sind auf 4 Kernen langsamer


class ParakeetErkenner:
    def __init__(self, ordner: Path, threads: int = THREADS, *, pruefen: bool = True, aufwaermen: bool = True,
                 lader: Callable[..., object] | None = None) -> None:
        import onnxruntime as rt

        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        if pruefen:
            pruefe_modell(Path(ordner))
        if lader is None:
            import onnx_asr
            lader = onnx_asr.load_model
        so = rt.SessionOptions()
        so.intra_op_num_threads = threads
        so.inter_op_num_threads = 1
        self._modell = lader(MODELL, str(ordner), quantization="int8", sess_options=so)
        self._rand = np.zeros(int(RAND_S * RATE), dtype=np.float32)
        if aufwaermen:
            self.erkenne(np.zeros(RATE, dtype=np.float32))

    def erkenne(self, audio: np.ndarray) -> str:
        if not len(audio):
            return ""
        stueck = np.concatenate([self._rand, np.asarray(audio, dtype=np.float32), self._rand])
        return str(self._modell.recognize(stueck, sample_rate=RATE)).strip()
