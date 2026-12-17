"""Audioausgabe als Port (ARCH-009, ARCH-012): Lautsprecher über sounddevice, Fake-Senke für Tests.

Die Senke bekommt Mono-Blöcke (float32, ≤ 100 ms). ``leere`` verwirft sofort alles Gepufferte (Unterbrechen),
``ende`` spielt den Rest aus und schließt.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np


@runtime_checkable
class AudioSenke(Protocol):
    def starte(self, rate: int) -> None: ...

    def schreibe(self, block: np.ndarray) -> None: ...

    def leere(self) -> None: ...

    def ende(self) -> None: ...


class FakeSenke:
    """Sammelt alle Samples; öffnet nie ein Gerät."""

    def __init__(self) -> None:
        self.rate: int | None = None
        self.bloecke: list[np.ndarray] = []
        self.geleert = False
        self.beendet = False

    def starte(self, rate: int) -> None:
        self.rate, self.geleert, self.beendet = rate, False, False

    def schreibe(self, block: np.ndarray) -> None:
        self.bloecke.append(np.array(block, dtype=np.float32))

    def leere(self) -> None:
        self.geleert = True

    def ende(self) -> None:
        self.beendet = True

    @property
    def samples(self) -> np.ndarray:
        return np.concatenate(self.bloecke) if self.bloecke else np.zeros(0, dtype=np.float32)


class LautsprecherSenke:
    """Wiedergabe über sounddevice (PipeWire); ``geraet`` None = Standardgerät (audio.yaml ``senke``)."""

    def __init__(self, geraet: str | None, *, modul=None) -> None:
        self.geraet = geraet
        self._modul = modul
        self._strom = None

    def starte(self, rate: int) -> None:
        if self._modul is None:
            import sounddevice

            self._modul = sounddevice
        self._strom = self._modul.OutputStream(samplerate=rate, channels=1, dtype="float32",
                                               device=self.geraet, latency="low")
        self._strom.start()

    def schreibe(self, block: np.ndarray) -> None:
        self._strom.write(np.ascontiguousarray(block, dtype=np.float32).reshape(-1, 1))

    def leere(self) -> None:
        if self._strom is not None:
            self._strom.abort()
            self._strom.close()
            self._strom = None

    def ende(self) -> None:
        if self._strom is not None:
            self._strom.stop()
            self._strom.close()
            self._strom = None
