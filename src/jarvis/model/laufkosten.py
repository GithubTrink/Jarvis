"""Kostenwächter je Lauf (TASK-087): harte Grenze vor und nach jedem Modellaufruf, nur im Speicher.

Umhüllt einen ``ModellAdapter`` (unter dem schwärzenden ``Modell``-Port). Vor dem Aufruf wird vorsichtig geschätzt
(2 Zeichen je Token, volle ``max_tokens`` als Ausgabe, wie im Spike-Skript SPIKE-063); sprengt die Schätzung die Grenze
oder fehlt der Preis, geht kein Aufruf hinaus. Nach dem Aufruf wird die gemeldete Nutzung gebucht. Ist die Grenze
erreicht, gehen keine weiteren Aufrufe hinaus. Keine Buchung über Läufe hinweg, kein Anfrageprotokoll (kommt später).
Kosten eines mittendrin abgebrochenen Stroms ohne Nutzungsangabe sind nicht erfasst.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator

from jarvis.config.schema import Preise
from jarvis.model.port import (
    Abbruchsignal,
    Abgebrochen,
    Ereignis,
    Fehler,
    Fertig,
    ModellAdapter,
    ModellAnfrage,
    Nutzung,
)

MELDUNG = "Kostengrenze des Laufs erreicht"


class Laufkosten:
    def __init__(self, adapter: ModellAdapter, preise: Preise, grenze_usd: float, *,
                 bei_buchung: Callable[[float], None] | None = None,
                 bei_grenze: Callable[[], None] | None = None) -> None:
        self._adapter = adapter
        self._preise = preise
        self.grenze_usd = grenze_usd
        self._bei_buchung = bei_buchung
        self._bei_grenze = bei_grenze
        self._sperre = threading.Lock()
        self.summe_usd = 0.0
        self.aufrufe = 0
        self.erreicht = False

    def sende(self, anfrage: ModellAnfrage, abbruch: Abbruchsignal) -> Iterator[Ereignis]:
        preis = self._preise.modelle.get(anfrage.modell_id)
        if preis is None:
            self._sperren()
            yield Fehler("ungueltig", "Kein Preis für das Modell hinterlegt – kein Aufruf")
            return
        with self._sperre:
            gesperrt = self.erreicht or self.summe_usd + self._schaetzung(anfrage, preis) > self.grenze_usd
        if gesperrt:
            self._sperren()
            yield Fehler("ungueltig", MELDUNG)
            return
        for ereignis in self._adapter.sende(anfrage, abbruch):
            if isinstance(ereignis, Fertig | Abgebrochen):
                self._buche(preis, ereignis.nutzung)
            yield ereignis

    @staticmethod
    def _schaetzung(anfrage: ModellAnfrage, preis) -> float:
        p = anfrage.prompt
        zeichen = len(p.fest) + len(p.variabel) + sum(len(n.text) for n in p.nachrichten)
        return (zeichen / 2 * max(preis.eingabe, preis.cache_schreiben) + anfrage.max_tokens * preis.ausgabe) / 1e6

    def _buche(self, preis, nutzung: Nutzung) -> None:
        kosten = (nutzung.eingabe * preis.eingabe + nutzung.ausgabe * preis.ausgabe
                  + nutzung.cache_lesen * preis.cache_lesen + nutzung.cache_schreiben * preis.cache_schreiben) / 1e6
        with self._sperre:
            self.summe_usd += kosten
            self.aufrufe += 1
            summe = self.summe_usd
        if self._bei_buchung is not None:
            self._bei_buchung(summe)
        if summe >= self.grenze_usd:
            self._sperren()

    def _sperren(self) -> None:
        with self._sperre:
            erstmals = not self.erreicht
            self.erreicht = True
        if erstmals and self._bei_grenze is not None:
            self._bei_grenze()
