"""Sprachaktivitätserkennung (ARCH-010, ARCH-009): Port ``Sprachwahrscheinlichkeit`` und Segmentierer.

- ``SileroVad``: Silero-VAD als ONNX-Modell über onnxruntime, ohne PyTorch (ARCH-009). Blockweise mit
  mitgeführtem Zustand und 64 Samples Kontext aus dem Vorblock – wie ``faster_whisper.vad`` in SPIKE-014,
  nur als Strom.
- ``EnergieVad``: Pegelschwelle; Ersatz für Tests mit synthetischem Audio und für Geräte ohne Modell.
- ``Segmentierer``: schneidet Äußerungen mit Vorlauf und Nachlauf aus (Werte aus SPIKE-014/041) und meldet
  Sprachbeginn, Pausenbeginn (Start des Schlussdurchlaufs, SPIKE-041) und Sprachende.
"""

from __future__ import annotations

import os
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import numpy as np

RATE = 16000
SILERO_BLOCK = 512  # 32 ms bei 16 kHz
SILERO_KONTEXT = 64
SILERO_DATEI = "silero_vad_v6.onnx"


class Sprachwahrscheinlichkeit(Protocol):
    def __call__(self, block: np.ndarray) -> float: ...

    def zuruecksetzen(self) -> None: ...


def silero_modellpfad() -> Path:
    """Ablage des Silero-Modells im Datenverzeichnis (``$XDG_DATA_HOME/jarvis/modelle``)."""
    basis = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(basis) / "jarvis" / "modelle" / SILERO_DATEI


class SileroVad:
    """Silero-VAD (MIT) über onnxruntime. ``sitzung`` ersetzt in Tests die ONNX-Sitzung."""

    def __init__(self, modell: Path | None = None, *, sitzung=None) -> None:
        if sitzung is None:
            import onnxruntime

            optionen = onnxruntime.SessionOptions()
            optionen.inter_op_num_threads = 1
            optionen.intra_op_num_threads = 1
            optionen.log_severity_level = 4
            pfad = modell or silero_modellpfad()
            if not pfad.is_file():
                raise FileNotFoundError(f"Silero-VAD-Modell fehlt: {pfad}")
            sitzung = onnxruntime.InferenceSession(str(pfad), providers=["CPUExecutionProvider"], sess_options=optionen)
        self._sitzung = sitzung
        holen = getattr(sitzung, "get_inputs", None)
        self._neues_format = holen is not None and "state" in {e.name for e in holen()}  # Silero ab v5: state + sr
        self.zuruecksetzen()

    def zuruecksetzen(self) -> None:
        self._zustand = np.zeros((2, 1, 128), dtype=np.float32)
        self._h = np.zeros((1, 1, 128), dtype=np.float32)
        self._c = np.zeros((1, 1, 128), dtype=np.float32)
        self._kontext = np.zeros(SILERO_KONTEXT, dtype=np.float32)

    def __call__(self, block: np.ndarray) -> float:
        if len(block) != SILERO_BLOCK:
            raise ValueError(f"Silero erwartet Blöcke zu {SILERO_BLOCK} Samples, nicht {len(block)}")
        block = np.asarray(block, dtype=np.float32)
        eingabe = np.concatenate([self._kontext, block])[None, :]
        if self._neues_format:
            p, self._zustand = self._sitzung.run(
                None, {"input": eingabe, "state": self._zustand, "sr": np.array(RATE, dtype=np.int64)})
        else:
            p, self._h, self._c = self._sitzung.run(None, {"input": eingabe, "h": self._h, "c": self._c})
        self._kontext = block[-SILERO_KONTEXT:].copy()
        return float(np.ravel(p)[0])


def pegel_dbfs(block: np.ndarray) -> float:
    effektiv = float(np.sqrt(np.mean(np.square(block, dtype=np.float64)))) if len(block) else 0.0
    return 20.0 * np.log10(effektiv + 1e-9)


class EnergieVad:
    """Pegelschwelle in dBFS: 1.0 über der Schwelle, sonst 0.0."""

    def __init__(self, schwelle_dbfs: float = -40.0) -> None:
        self._schwelle = schwelle_dbfs

    def zuruecksetzen(self) -> None:
        pass

    def __call__(self, block: np.ndarray) -> float:
        return 1.0 if pegel_dbfs(block) > self._schwelle else 0.0


@dataclass(frozen=True)
class Segment:
    beginn_s: float
    ende_s: float
    audio: np.ndarray = field(repr=False)


@dataclass
class Segmentierer:
    """Strom-Segmentierung nach Sprachwahrscheinlichkeit je Block.

    Schwellen wie ``get_speech_timestamps`` (Silero/faster-whisper): Beginn ab ``schwelle``, Pause unter
    ``schwelle - 0.15``. Eine Äußerung endet nach ``nachlauf_s`` Pause; kürzer als ``min_sprache_s`` wird
    verworfen. ``vorlauf_s`` Audio vor dem Sprachbeginn wird mit ausgeschnitten.
    """

    nachlauf_s: float
    block_s: float
    bei_ereignis: Callable[[str, float], None]
    bei_segment: Callable[[Segment], None]
    schwelle: float = 0.5
    min_sprache_s: float = 0.25
    vorlauf_s: float = 0.1
    rate: int = RATE

    def __post_init__(self) -> None:
        self._vorpuffer: deque[np.ndarray] = deque(maxlen=max(1, round(self.vorlauf_s / self.block_s)))
        self._puffer: list[np.ndarray] = []
        self._in_sprache = False
        self._beginn = 0.0
        self._sprachstart = 0.0
        self._letzte_sprache = 0.0
        self._pause_gemeldet = False

    def block(self, block: np.ndarray, p: float, zeit_s: float) -> None:
        """``zeit_s`` = Beginn des Blocks im Strom."""
        ende = zeit_s + len(block) / self.rate
        if not self._in_sprache:
            if p >= self.schwelle:
                self._in_sprache = True
                self._pause_gemeldet = False
                self._sprachstart = zeit_s
                self._beginn = zeit_s - len(self._vorpuffer) * self.block_s
                self._letzte_sprache = ende
                self._puffer = [*self._vorpuffer, block]
                self._vorpuffer.clear()
                self.bei_ereignis("sprachbeginn", zeit_s)
            else:
                self._vorpuffer.append(block)
            return
        self._puffer.append(block)
        if p >= self.schwelle - 0.15:
            self._letzte_sprache = ende
            self._pause_gemeldet = False
            return
        if not self._pause_gemeldet:
            self._pause_gemeldet = True
            self.bei_ereignis("pausenbeginn", zeit_s)
        if ende - self._letzte_sprache >= self.nachlauf_s - 1e-9:
            self._abschliessen(ende)

    def ende(self, zeit_s: float) -> None:
        """Strom zu Ende: eine offene Äußerung abschließen."""
        if self._in_sprache:
            self._abschliessen(zeit_s)

    def _abschliessen(self, ende: float) -> None:
        self._in_sprache = False
        audio = np.concatenate(self._puffer) if self._puffer else np.zeros(0, dtype=np.float32)
        self._puffer = []
        self.bei_ereignis("sprachende", ende)
        if self._letzte_sprache - self._sprachstart >= self.min_sprache_s - 1e-9:
            self.bei_segment(Segment(self._beginn, ende, audio))
