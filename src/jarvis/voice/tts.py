"""Sprachausgabe: Port ``Sprecher`` – satzweise Synthese, Wiedergabe in kleinen Blöcken, Abbruch.

``sprich`` blockiert bis zum Ende der Ausgabe und läuft im Thread-Pool; ``stopp`` darf aus jedem
Thread kommen und wirkt nach höchstens einem Block (50 ms): der Ausgabepuffer wird sofort geleert.
Die Synthese (Piper oder Fake) liefert je Satz ein Mono-Array (float32); die Anfangsstille des ersten Satzes
wird abgeschnitten. Mit ``vorsynthese`` (im Betrieb) läuft die Synthese in einem Hilfsthread einen
Satz voraus: der erste Block geht gleich nach dem ersten fertigen Satz an die Senke, der nächste entsteht
währenddessen. Je Block wird ein Pegel (RMS, 0–1) für den Puls der Anzeige gemeldet.
"""

from __future__ import annotations

import logging
import queue
import threading
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing
from pathlib import Path
from typing import Protocol

import numpy as np

from jarvis.core.ports import Ausgabe
from jarvis.voice.audio_aus import AudioSenke, LautsprecherSenke
from jarvis.voice.sprache import erkenne_sprache

log = logging.getLogger(__name__)

BLOCK_S = 0.05  # Ausgabeblock: Puffer ≤ 100 ms
STILLE_SCHWELLE = 0.02  # ab diesem Betrag gilt Audio als hörbar (041)
SCHRITT = 0.1  # lauter/leiser
_ENDE = object()  # Ende der Synthese in der Warteschlange


class Synthese(Protocol):
    stimme: str
    rate: int

    def saetze(self, text: str) -> Iterator[np.ndarray]: ...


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
        synthese = self.synthese.fuer(text) if hasattr(self.synthese, "fuer") else self.synthese  # Stimme je Sprache
        block = max(1, int(synthese.rate * BLOCK_S))
        saetze = samples = 0
        abgebrochen = False
        self.senke.starte(synthese.rate)
        try:
            with closing(self._stuecke(text, synthese)) as stuecke:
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
            abgebrochen = True   # Fehler: Puffer verwerfen, Ausnahme geht an den Aufrufer
            raise
        finally:
            self._melde_pegel(None)   # Puls der Anzeige endet immer bei 0 (F-03)
            if abgebrochen:
                self.senke.leere()
            else:
                self.senke.ende()
        return Ausgabe(saetze, samples, abgebrochen)

    def _stuecke(self, text: str, synthese: Synthese | None = None) -> Iterator[np.ndarray]:
        """Die Sätze der Synthese; mit ``vorsynthese`` rechnet der Hilfsthread voraus.

        Ein fertiger Satz wartet, ein weiterer wird gerechnet.
        Nach ``stopp`` rechnet er den laufenden Satz zu Ende, ohne ihn auszugeben (Rest).
        """
        synthese = synthese or self.synthese
        if not self.vorsynthese:
            yield from synthese.saetze(text)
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
                for audio in synthese.saetze(text):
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


class MehrsprachigeSynthese:
    """Wählt je Text die Piper-Stimme der erkannten Sprache; Stimmen werden erst beim ersten Gebrauch geladen.

    Fehlt die Stimme einer Sprache (oder lässt sie sich nicht laden), spricht die Standardstimme.
    """

    def __init__(self, standard: Synthese, laden: Callable[[str], Synthese], sprachen: Iterable[str]) -> None:
        self._standard = standard
        self._laden = laden
        self._offen = set(sprachen)
        self._stimmen: dict[str, Synthese] = {}
        self.stimme, self.rate = standard.stimme, standard.rate

    def __getattr__(self, name: str):  # übrige Eigenschaften (Sprache, Datensatz …) kommen von der Standardstimme
        if name.startswith("_"):
            raise AttributeError(name)
        return getattr(self._standard, name)

    def fuer(self, text: str) -> Synthese:
        sprache = erkenne_sprache(text)
        if sprache in self._stimmen:
            return self._stimmen[sprache]
        if sprache not in self._offen:
            return self._standard
        try:
            self._stimmen[sprache] = self._laden(sprache)
        except Exception as exc:  # Stimme fehlt oder lässt sich nicht laden: Standardstimme
            self._offen.discard(sprache)
            log.warning("Stimme für %s nicht verfügbar (%s) – es spricht die Standardstimme", sprache,
                        type(exc).__name__)
            return self._standard
        return self._stimmen[sprache]

    def saetze(self, text: str) -> Iterator[np.ndarray]:
        return self.fuer(text).saetze(text)


def aus_konfiguration(konf, *, verzeichnis: Path | None = None, senke: AudioSenke | None = None,
                      synthese_fabrik: Callable[[str, Path], Synthese] | None = None,
                      bei_pegel: Callable[[float], None] | None = None) -> Sprachausgabe:
    """Sprachausgabe mit Stimme, Lautstärke und Gerät aus ``audio.yaml`` (Stimme nur per Konfiguration)."""
    from jarvis.voice.tts_piper import PiperSynthese, stimmen_verzeichnis

    fabrik = synthese_fabrik or PiperSynthese
    ordner = verzeichnis or stimmen_verzeichnis()
    synthese: Synthese = fabrik(konf.audio.stimme, ordner)
    if konf.audio.stimmen:
        weitere = dict(konf.audio.stimmen)
        synthese = MehrsprachigeSynthese(synthese, lambda sprache: fabrik(weitere[sprache], ordner), weitere)
    return Sprachausgabe(synthese, senke or LautsprecherSenke(konf.audio.senke),
                         lautstaerke=konf.audio.lautstaerke, bei_pegel=bei_pegel, vorsynthese=True)
