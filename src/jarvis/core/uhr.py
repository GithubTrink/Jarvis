"""Uhr und Zeitgeber: Port ``Uhr`` mit Echtzeit-Umsetzung (simulierte Uhr für Tests: ``tests/hilfen.py``)."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from datetime import datetime
from typing import Protocol


class Zeitgeber(Protocol):
    def abbrechen(self) -> None: ...

    def neu_starten(self) -> None: ...


class Uhr(Protocol):
    def jetzt(self) -> datetime: ...

    def schlafen(self, sekunden: float) -> None: ...

    def zeitgeber(self, nach_sekunden: float, rueckruf: Callable[[], None]) -> Zeitgeber: ...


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
    """Uhr des Betriebs: Ortszeit, Zeitgeber über Threads."""

    def jetzt(self) -> datetime:
        return datetime.now().astimezone()

    def schlafen(self, sekunden: float) -> None:
        time.sleep(sekunden)

    def zeitgeber(self, nach_sekunden: float, rueckruf: Callable[[], None]) -> _EchtZeitgeber:
        return _EchtZeitgeber(float(nach_sekunden), rueckruf)
