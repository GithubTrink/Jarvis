"""Uhr und Zeitgeber (ARCH-028): Port ``Uhr`` mit Echtzeit- und simulierter Uhr.

Die simulierte Uhr läuft nur, wenn ein Test sie vorspult (``vorspulen``, ``schlafen``); fällige Zeitgeber,
Tageswechsel und Stichtage werden dabei in zeitlicher Reihenfolge ausgelöst.
"""

from __future__ import annotations

import heapq
import itertools
import threading
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Protocol


class Zeitgeber(Protocol):
    def abbrechen(self) -> None: ...

    def neu_starten(self) -> None: ...


class Uhr(Protocol):
    def jetzt(self) -> datetime: ...

    def schlafen(self, sekunden: float) -> None: ...

    def zeitgeber(self, nach_sekunden: float, rueckruf: Callable[[], None]) -> Zeitgeber: ...

    def bei_tageswechsel(self, rueckruf: Callable[[date], None]) -> None: ...

    def bei_stichtag(self, tag: int, rueckruf: Callable[[date], None]) -> None: ...


def _sekunden(dauer: float | timedelta) -> float:
    return dauer.total_seconds() if isinstance(dauer, timedelta) else float(dauer)


def _pruefe_tag(tag: int) -> None:
    if not 1 <= tag <= 28:
        raise ValueError("Stichtag muss zwischen 1 und 28 liegen")


# ── Simulierte Uhr ────────────────────────────────────────────────────────────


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
    """Uhr für Tests: Zeit bewegt sich nur durch ``vorspulen`` oder ``schlafen``."""

    def __init__(self, start: datetime) -> None:
        if start.tzinfo is None:
            raise ValueError("Startzeit muss zeitzonenbehaftet sein")
        self._jetzt = start
        self._warteschlange: list[list] = []
        self._zaehler = itertools.count()
        self._tageswechsel: list[Callable[[date], None]] = []
        self._stichtage: list[tuple[int, Callable[[date], None]]] = []

    def jetzt(self) -> datetime:
        return self._jetzt

    def schlafen(self, sekunden: float) -> None:
        self.vorspulen(sekunden)

    def zeitgeber(self, nach_sekunden: float, rueckruf: Callable[[], None]) -> _SimZeitgeber:
        return _SimZeitgeber(self, float(nach_sekunden), rueckruf)

    def bei_tageswechsel(self, rueckruf: Callable[[date], None]) -> None:
        self._tageswechsel.append(rueckruf)

    def bei_stichtag(self, tag: int, rueckruf: Callable[[date], None]) -> None:
        _pruefe_tag(tag)
        self._stichtage.append((tag, rueckruf))

    def vorspulen(self, dauer: float | timedelta) -> None:
        ziel = self._jetzt + timedelta(seconds=_sekunden(dauer))
        while True:
            naechster = self._naechstes_ereignis(ziel)
            if naechster is None:
                break
            zeitpunkt, ausloesen = naechster
            self._jetzt = zeitpunkt
            ausloesen()
        self._jetzt = ziel

    def _plane(self, zeitpunkt: datetime, aktion: Callable[[], None]) -> list:
        eintrag = [zeitpunkt, next(self._zaehler), aktion]
        heapq.heappush(self._warteschlange, eintrag)
        return eintrag

    def _naechstes_ereignis(self, ziel: datetime):
        while self._warteschlange and self._warteschlange[0][-1] is None:
            heapq.heappop(self._warteschlange)
        mitternacht = _naechste_mitternacht(self._jetzt)
        zeitgeber = self._warteschlange[0][0] if self._warteschlange else None
        if mitternacht <= ziel and (self._tageswechsel or self._stichtage) and (
            zeitgeber is None or mitternacht <= zeitgeber
        ):
            return mitternacht, lambda: self._neuer_tag(mitternacht.date())
        if zeitgeber is not None and zeitgeber <= ziel:
            aktion = heapq.heappop(self._warteschlange)[-1]
            return zeitgeber, aktion
        return None

    def _neuer_tag(self, tag: date) -> None:
        for rueckruf in list(self._tageswechsel):
            rueckruf(tag)
        for stichtag, rueckruf in list(self._stichtage):
            if tag.day == stichtag:
                rueckruf(tag)


def _naechste_mitternacht(jetzt: datetime) -> datetime:
    morgen = (jetzt + timedelta(days=1)).date()
    return datetime(morgen.year, morgen.month, morgen.day, tzinfo=jetzt.tzinfo)


# ── Echtzeit ──────────────────────────────────────────────────────────────────


class _EchtZeitgeber:
    def __init__(self, nach: float, rueckruf: Callable[[], None]) -> None:
        self._nach = nach
        self._rueckruf = rueckruf
        self._timer: threading.Timer | None = None
        self.neu_starten()

    def abbrechen(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def neu_starten(self) -> None:
        self.abbrechen()
        self._timer = threading.Timer(self._nach, self._rueckruf)
        self._timer.daemon = True
        self._timer.start()


class EchtzeitUhr:
    """Uhr des Betriebs: Ortszeit, Zeitgeber über Threads, Tageswechsel über einen Mitternachts-Zeitgeber."""

    def __init__(self) -> None:
        self._tageswechsel: list[Callable[[date], None]] = []
        self._stichtage: list[tuple[int, Callable[[date], None]]] = []
        self._mitternacht: _EchtZeitgeber | None = None

    def jetzt(self) -> datetime:
        return datetime.now().astimezone()

    def schlafen(self, sekunden: float) -> None:
        time.sleep(sekunden)

    def zeitgeber(self, nach_sekunden: float, rueckruf: Callable[[], None]) -> _EchtZeitgeber:
        return _EchtZeitgeber(float(nach_sekunden), rueckruf)

    def bei_tageswechsel(self, rueckruf: Callable[[date], None]) -> None:
        self._tageswechsel.append(rueckruf)
        self._plane_mitternacht()

    def bei_stichtag(self, tag: int, rueckruf: Callable[[date], None]) -> None:
        _pruefe_tag(tag)
        self._stichtage.append((tag, rueckruf))
        self._plane_mitternacht()

    def _plane_mitternacht(self) -> None:
        if self._mitternacht is not None:
            return
        jetzt = self.jetzt()
        rest = (_naechste_mitternacht(jetzt) - jetzt).total_seconds()
        self._mitternacht = _EchtZeitgeber(max(rest, 0.0), self._mitternacht_erreicht)

    def _mitternacht_erreicht(self) -> None:
        self._mitternacht = None
        heute = self.jetzt().date()
        for rueckruf in list(self._tageswechsel):
            rueckruf(heute)
        for stichtag, rueckruf in list(self._stichtage):
            if heute.day == stichtag:
                rueckruf(heute)
        self._plane_mitternacht()
