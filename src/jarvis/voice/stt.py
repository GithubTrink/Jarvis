"""Spracherkennung (ARCH-001, ARCH-011): Port ``Erkenner`` und Vorab-Erkennung an Sprechpausen.

Die Vorab-Erkennung bekommt das Audio einer Äußerung blockweise. Sobald eine Sprechpause ≥ ``pause_ms`` erreicht
ist und das Stück seit dem letzten Schnitt (Schnitt in der Mitte der Pause) ≥ ``stueck_s`` lang ist, geht dieses
Stück schon während der Äußerung an den Erkenner. Nach Sprechende (``abschliessen``) wird nur der Rest erkannt.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Protocol, runtime_checkable

import numpy as np

from jarvis.config.schema import Stt
from jarvis.voice.steuerwort import steuerwort_abgleich

RATE = 16000                 # Abtastrate aller Erkenner (mono, float32 in [-1, 1])
RAHMEN_MS = 20               # Raster der Pausenerkennung
SPRACHPEGEL = 0.01           # RMS ab dem ein Rahmen ohne VAD als Sprache gilt (≈ −40 dBFS)


@runtime_checkable
class Erkenner(Protocol):
    def erkenne(self, audio: np.ndarray) -> str: ...


def ist_sprache_nach_pegel(rahmen: np.ndarray, schwelle: float = SPRACHPEGEL) -> bool:
    """Einfacher Ersatz ohne VAD: Pegel (RMS) über ``SPRACHPEGEL``. Im Betrieb meldet die VAD die Pausen."""
    return bool(rahmen.size) and float(np.sqrt(np.mean(np.square(rahmen)))) > schwelle


class VorabErkennung:
    """Erkennt fertige Stücke einer Äußerung schon während des Sprechens (ARCH-001 Nachtrag 2026-12-17)."""

    def __init__(self, erkenner: Erkenner, *, pause_ms: int = 200, stueck_s: float = 2.0, rate: int = RATE,
                 ist_sprache: Callable[[np.ndarray], bool] = ist_sprache_nach_pegel, rahmen: int | None = None,
                 steuerworte: Sequence[str] | None = None) -> None:
        """``ist_sprache`` entscheidet je Rahmen (``rahmen`` Abtastwerte, Standard 20 ms) – im Betrieb die VAD,
        z. B. Silero mit 512 Werten je Rahmen."""
        if pause_ms <= 0 or stueck_s < 0 or (rahmen is not None and rahmen <= 0):
            raise ValueError("pause_ms und rahmen müssen > 0, stueck_s ≥ 0 sein")
        self._erkenner = erkenner
        self._pause = int(pause_ms * rate / 1000)
        self._stueck = int(stueck_s * rate)
        self._rahmen = rahmen or int(RAHMEN_MS * rate / 1000)
        self._ist_sprache = ist_sprache
        self._steuerworte = tuple(steuerworte) if steuerworte else None
        self._zuruecksetzen()

    @classmethod
    def aus_konfiguration(cls, erkenner: Erkenner, stt: Stt, **kwargs) -> VorabErkennung:
        return cls(erkenner, pause_ms=stt.pause_ms, stueck_s=stt.stueck_s, **kwargs)

    def _zuruecksetzen(self) -> None:
        self._audio = np.zeros(0, dtype=np.float32)
        self._geprueft = 0              # bis hier in Rahmen geprüft
        self._letzter = 0               # letzter Schnitt
        self._sprache = False           # Sprache seit dem letzten Schnitt
        self._pause_start: int | None = None
        self._texte: list[str] = []
        self.stuecke = 0

    @property
    def zugefuehrt(self) -> int:
        """Bisher zugeführte Abtastwerte der laufenden Äußerung."""
        return len(self._audio)

    def zufuehren(self, block: np.ndarray) -> None:
        block = np.asarray(block)
        if block.ndim != 1:
            raise ValueError("nur Mono-Audio (1 Kanal)")
        if block.dtype.kind in "iu":
            block = block.astype(np.float32) / 32768.0
        self._audio = np.concatenate([self._audio, block.astype(np.float32, copy=False)])
        while self._geprueft + self._rahmen <= len(self._audio):
            anfang = self._geprueft
            self._geprueft += self._rahmen
            self._rahmen_pruefen(anfang)

    def _rahmen_pruefen(self, anfang: int) -> None:
        if self._ist_sprache(self._audio[anfang:self._geprueft]):
            self._sprache, self._pause_start = True, None
            return
        if not self._sprache:
            return                      # Stille vor der ersten Sprache zählt nicht als Pause
        if self._pause_start is None:
            self._pause_start = anfang
        if self._geprueft - self._pause_start >= self._pause:
            schnitt = self._pause_start + self._pause // 2
            if schnitt - self._letzter >= self._stueck:
                self._erkenne(self._letzter, schnitt)
                self._letzter, self._sprache, self._pause_start = schnitt, False, None

    def _erkenne(self, von: int, bis: int) -> None:
        self._texte.append(self._erkenner.erkenne(self._audio[von:bis]).strip())
        self.stuecke += 1

    def abschliessen(self) -> str:
        """Sprechende: Rest erkennen, Text zusammensetzen, Steuerwort-Abgleich; danach bereit für die nächste."""
        rest = self._audio[self._geprueft:]
        if self._sprache or (rest.size and self._ist_sprache(rest)):
            self._erkenne(self._letzter, len(self._audio))
        text = " ".join(t for t in self._texte if t)
        self._zuruecksetzen()
        if self._steuerworte:
            text = steuerwort_abgleich(text, self._steuerworte)
        return text
