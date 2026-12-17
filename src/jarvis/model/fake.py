"""Fake-Modell mit Drehbuch für alle Tests (ARCH-002): Antworten, Verzögerung, Fehler, Tokens, Aufrufzähler."""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass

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
