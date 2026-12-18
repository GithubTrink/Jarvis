"""Fakes für Tests: Modell mit Drehbuch, Synthese, Sprecher und Audiosenke (kein Gerät, kein Netz)."""

from __future__ import annotations

import re
import time
from collections import deque
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass

import numpy as np

from jarvis.core.ports import Ausgabe
from jarvis.core.uhr import Uhr
from jarvis.model.port import (
    Abbruchsignal,
    Abgebrochen,
    Ereignis,
    Fehler,
    Fertig,
    ModellAnfrage,
    Nutzung,
    TextTeil,
)


@dataclass(frozen=True)
class Antwort:
    text: str | Sequence[str]
    verzoegerung_s: float = 0.0
    stueck_verzoegerung_s: float = 0.0
    eingabe_tokens: int = 10
    ausgabe_tokens: int = 20
    cache_lesen: int = 0
    cache_schreiben: int = 0
    stop_grund: str = "end_turn"


@dataclass(frozen=True)
class FehlerAntwort:
    art: str
    meldung: str = ""
    verzoegerung_s: float = 0.0
    text_vorher: Sequence[str] = ()


Schritt = Antwort | FehlerAntwort


class FakeModell:
    def __init__(self, drehbuch: Iterable[Schritt] = (), uhr: Uhr | None = None) -> None:
        self._drehbuch: deque[Schritt] = deque(drehbuch)
        self._schlafen = uhr.schlafen if uhr is not None else time.sleep
        self.anfragen: list[ModellAnfrage] = []

    @property
    def aufrufe(self) -> int:
        return len(self.anfragen)

    def fuege_hinzu(self, *schritte: Schritt) -> None:
        self._drehbuch.extend(schritte)

    def sende(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]:
        self.anfragen.append(anfrage)
        if not self._drehbuch:
            yield Fehler("ungueltig", "Drehbuch des Fake-Modells ist erschöpft")
            return
        schritt = self._drehbuch.popleft()
        if schritt.verzoegerung_s:
            self._schlafen(schritt.verzoegerung_s)
        if isinstance(schritt, FehlerAntwort):
            for stueck in schritt.text_vorher:
                yield TextTeil(stueck)
            yield Fehler(schritt.art, schritt.meldung)
            return
        stuecke = [schritt.text] if isinstance(schritt.text, str) else list(schritt.text)
        for i, stueck in enumerate(stuecke):
            if abbruch.abgebrochen:
                yield Abgebrochen(Nutzung(eingabe=schritt.eingabe_tokens))
                return
            if i and schritt.stueck_verzoegerung_s:
                self._schlafen(schritt.stueck_verzoegerung_s)
            yield TextTeil(stueck)
        yield Fertig(
            Nutzung(schritt.eingabe_tokens, schritt.ausgabe_tokens, schritt.cache_lesen, schritt.cache_schreiben),
            schritt.stop_grund,
        )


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
