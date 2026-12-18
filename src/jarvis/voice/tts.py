"""Sprachausgabe (ARCH-012): Port ``Sprecher`` – satzweise Synthese, Wiedergabe in kleinen Blöcken, Abbruch.

``sprich`` blockiert bis zum Ende der Ausgabe und läuft im Thread-Pool (ARCH-009); ``stopp`` darf aus jedem
Thread kommen und wirkt nach höchstens einem Block (50 ms): der Ausgabepuffer wird sofort geleert.
Die Synthese (Piper oder Fake) liefert je Satz ein Mono-Array (float32); die Anfangsstille des ersten Satzes
wird abgeschnitten (SPIKE-041). Mit ``vorsynthese`` (im Betrieb) läuft die Synthese in einem Hilfsthread einen
Satz voraus: der erste Block geht gleich nach dem ersten fertigen Satz an die Senke, der nächste entsteht währenddessen
(TASK-065). Je Block wird ein Pegel (RMS, 0–1) für den Puls der Anzeige gemeldet.
"""

from __future__ import annotations

import queue
import re
import threading
from collections.abc import Callable, Iterator
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

import numpy as np

from jarvis.voice.audio_aus import AudioSenke, LautsprecherSenke

BLOCK_S = 0.05  # Ausgabeblock; ARCH-009: Puffer ≤ 100 ms
STILLE_SCHWELLE = 0.02  # ab diesem Betrag gilt Audio als hörbar (SPIKE-014/041)
SCHRITT = 0.1  # lauter/leiser
_ENDE = object()  # Ende der Synthese in der Warteschlange


@dataclass(frozen=True)
class Ausgabe:
    saetze: int
    samples: int
    abgebrochen: bool


class Synthese(Protocol):
    stimme: str
    rate: int

    def saetze(self, text: str) -> Iterator[np.ndarray]: ...


@runtime_checkable
class Sprecher(Protocol):
    def sprich(self, text: str) -> Ausgabe: ...

    def stopp(self) -> None: ...

    def lauter(self) -> float: ...

    def leiser(self) -> float: ...

    def wiederholen(self) -> Ausgabe | None: ...


class Sprachausgabe:
    def __init__(self, synthese: Synthese, senke: AudioSenke, *, lautstaerke: float = 0.8,
                 bei_pegel: Callable[[float], None] | None = None, vorsynthese: bool = False) -> None:
        if not 0.0 <= lautstaerke <= 1.0:
            raise ValueError(f"Lautstärke {lautstaerke} liegt nicht zwischen 0 und 1")
        self.synthese, self.senke, self.lautstaerke = synthese, senke, lautstaerke
        self.pegel = 0.0
        self.vorsynthese = vorsynthese
        self._bei_pegel = bei_pegel
        self._stopp = threading.Event()
        self._letzter: str | None = None

    def sprich(self, text: str) -> Ausgabe:
        self._stopp.clear()
        if not text.strip():
            return Ausgabe(0, 0, False)
        self._letzter = text
        block = max(1, int(self.synthese.rate * BLOCK_S))
        saetze = samples = 0
        abgebrochen = False
        self.senke.starte(self.synthese.rate)
        try:
            with closing(self._stuecke(text)) as stuecke:
                for audio in stuecke:
                    if self._stopp.is_set():
                        break
                    if saetze == 0:
                        audio = _ohne_anfangsstille(audio)
                    saetze += 1
                    for start in range(0, len(audio), block):
                        if self._stopp.is_set():
                            break
                        stueck = audio[start:start + block] * self.lautstaerke
                        self.senke.schreibe(stueck)
                        samples += len(stueck)
                        self._melde_pegel(stueck)
            abgebrochen = self._stopp.is_set()
        except BaseException:
            abgebrochen = True   # Fehler: Puffer verwerfen, Ausnahme geht an den Aufrufer (TASK-056 F-02)
            raise
        finally:
            self._melde_pegel(None)   # Puls der Anzeige endet immer bei 0 (F-03)
            if abgebrochen:
                self.senke.leere()
            else:
                self.senke.ende()
        return Ausgabe(saetze, samples, abgebrochen)

    def _stuecke(self, text: str) -> Iterator[np.ndarray]:
        """Die Sätze der Synthese; mit ``vorsynthese`` rechnet der Hilfsthread voraus.

        Ein fertiger Satz wartet, ein weiterer wird gerechnet.
        Nach ``stopp`` rechnet er den laufenden Satz zu Ende, ohne ihn auszugeben (Rest: TASK-056).
        """
        if not self.vorsynthese:
            yield from self.synthese.saetze(text)
            return
        fertig: queue.Queue = queue.Queue(maxsize=1)
        ende = threading.Event()   # gesetzt, sobald niemand mehr zuhört (Ende, Abbruch, Fehler)

        def gib(eintrag) -> bool:
            while not ende.is_set():
                try:
                    fertig.put(eintrag, timeout=0.05)
                    return True
                except queue.Full:
                    pass
            return False

        def lauf() -> None:
            try:
                for audio in self.synthese.saetze(text):
                    if not gib(audio):
                        return
            except BaseException as fehler:  # noqa: BLE001 – wird im Sprechthread erneut ausgelöst
                gib(fehler)
                return
            gib(_ENDE)

        threading.Thread(target=lauf, name="jarvis-synthese", daemon=True).start()
        try:
            while not self._stopp.is_set():
                try:
                    eintrag = fertig.get(timeout=0.02)   # kurz warten: ``stopp`` wirkt auch während der Synthese
                except queue.Empty:
                    continue
                if eintrag is _ENDE:
                    return
                if isinstance(eintrag, BaseException):
                    raise eintrag
                yield eintrag
        finally:
            ende.set()

    def stopp(self) -> None:
        self._stopp.set()

    def lauter(self) -> float:
        self.lautstaerke = round(min(1.0, self.lautstaerke + SCHRITT), 2)
        return self.lautstaerke

    def leiser(self) -> float:
        self.lautstaerke = round(max(0.0, self.lautstaerke - SCHRITT), 2)
        return self.lautstaerke

    def wiederholen(self) -> Ausgabe | None:
        return None if self._letzter is None else self.sprich(self._letzter)

    def _melde_pegel(self, stueck: np.ndarray | None) -> None:
        self.pegel = 0.0 if stueck is None else min(1.0, float(np.sqrt(np.mean(np.square(stueck)))))
        if self._bei_pegel is not None:
            self._bei_pegel(self.pegel)


def _ohne_anfangsstille(audio: np.ndarray) -> np.ndarray:
    hoerbar = np.flatnonzero(np.abs(audio) > STILLE_SCHWELLE)
    return audio[hoerbar[0]:] if hoerbar.size else audio[:0]


def aus_konfiguration(konf, *, verzeichnis: Path | None = None, senke: AudioSenke | None = None,
                      synthese_fabrik: Callable[[str, Path], Synthese] | None = None,
                      bei_pegel: Callable[[float], None] | None = None) -> Sprachausgabe:
    """Sprachausgabe mit Stimme, Lautstärke und Gerät aus ``audio.yaml`` (Stimme nur per Konfiguration)."""
    from jarvis.voice.tts_piper import PiperSynthese, stimmen_verzeichnis

    fabrik = synthese_fabrik or PiperSynthese
    synthese = fabrik(konf.audio.stimme, verzeichnis or stimmen_verzeichnis())
    return Sprachausgabe(synthese, senke or LautsprecherSenke(konf.audio.senke),
                         lautstaerke=konf.audio.lautstaerke, bei_pegel=bei_pegel, vorsynthese=True)


# ── Fakes für Unit-Tests anderer Bausteine ────────────────────────────────────────────────────────────────────
_SATZ = re.compile(r"[^.!?]+[.!?]*")


class FakeSynthese:
    """Je Satz ``vorlauf_stille`` Nullen und eine Rechteckwelle (±AMPLITUDE) mit ``samples_je_satz`` Samples."""

    AMPLITUDE = 0.5

    def __init__(self, *, rate: int = 22050, samples_je_satz: int = 300, vorlauf_stille: int = 0,
                 stimme: str = "fake") -> None:
        self.rate, self.stimme = rate, stimme
        self.samples_je_satz, self.vorlauf_stille = samples_je_satz, vorlauf_stille
        self.texte: list[str] = []

    def saetze(self, text: str) -> Iterator[np.ndarray]:
        self.texte.append(text)
        welle = np.where(np.arange(self.samples_je_satz) % 2 == 0, self.AMPLITUDE, -self.AMPLITUDE)
        for teil in _SATZ.findall(text):
            if teil.strip():
                yield np.concatenate([np.zeros(self.vorlauf_stille), welle]).astype(np.float32)


class FakeSprecher:
    """Zeichnet Aufrufe auf, ohne Audio (für Dialog-Tests)."""

    def __init__(self) -> None:
        self.aufrufe: list[str] = []
        self._letzter: str | None = None

    def sprich(self, text: str) -> Ausgabe:
        self.aufrufe.append(f"sprich:{text}")
        self._letzter = text
        return Ausgabe(1, 0, False)

    def stopp(self) -> None:
        self.aufrufe.append("stopp")

    def lauter(self) -> float:
        self.aufrufe.append("lauter")
        return 1.0

    def leiser(self) -> float:
        self.aufrufe.append("leiser")
        return 0.0

    def wiederholen(self) -> Ausgabe | None:
        return None if self._letzter is None else self.sprich(self._letzter)
