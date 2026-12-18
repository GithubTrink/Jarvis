"""Testhilfen: simulierte Uhr (Zeit läuft nur durch ``vorspulen``/``schlafen``)."""

from __future__ import annotations

import heapq
import itertools
from collections.abc import Callable
from datetime import datetime, timedelta


class _SimZeitgeber:
    def __init__(self, uhr: SimulierteUhr, nach: float, rueckruf: Callable[[], None]) -> None:
        self._uhr = uhr
        self._nach = nach
        self._rueckruf = rueckruf
        self._eintrag: list | None = None
        self.neu_starten()

    def abbrechen(self) -> None:
        if self._eintrag is not None:
            self._eintrag[-1] = None
            self._eintrag = None

    def neu_starten(self) -> None:
        self.abbrechen()
        self._eintrag = self._uhr._plane(self._uhr.jetzt() + timedelta(seconds=self._nach), self._feuern)

    def _feuern(self) -> None:
        self._eintrag = None
        self._rueckruf()


class SimulierteUhr:
    def __init__(self, start: datetime) -> None:
        if start.tzinfo is None:
            raise ValueError("Startzeit muss zeitzonenbehaftet sein")
        self._jetzt = start
        self._warteschlange: list[list] = []
        self._zaehler = itertools.count()

    def jetzt(self) -> datetime:
        return self._jetzt

    def schlafen(self, sekunden: float) -> None:
        self.vorspulen(sekunden)

    def zeitgeber(self, nach_sekunden: float, rueckruf: Callable[[], None]) -> _SimZeitgeber:
        return _SimZeitgeber(self, float(nach_sekunden), rueckruf)

    def vorspulen(self, dauer: float | timedelta) -> None:
        sekunden = dauer.total_seconds() if isinstance(dauer, timedelta) else float(dauer)
        ziel = self._jetzt + timedelta(seconds=sekunden)
        while True:
            while self._warteschlange and self._warteschlange[0][-1] is None:
                heapq.heappop(self._warteschlange)
            if not self._warteschlange or self._warteschlange[0][0] > ziel:
                break
            zeitpunkt, _, aktion = heapq.heappop(self._warteschlange)
            self._jetzt = zeitpunkt
            aktion()
        self._jetzt = ziel

    def _plane(self, zeitpunkt: datetime, aktion: Callable[[], None]) -> list:
        eintrag = [zeitpunkt, next(self._zaehler), aktion]
        heapq.heappush(self._warteschlange, eintrag)
        return eintrag
