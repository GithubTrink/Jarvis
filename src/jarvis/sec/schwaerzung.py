"""Schwärzung von Geheimnissen in Protokoll, Ausnahmetexten und Nutzlasten (ARCH-021, Auflage A-9).

Registrierte Werte (aus der Geheimnisquelle) und alles, was wie ein Anthropic-Schlüssel aussieht, werden
durch ``MARKE`` ersetzt – bevor Text das Programm verlässt (Protokoll, IPC, Gedächtnis, Prompt).
"""

from __future__ import annotations

import logging
import re
import threading
import traceback

MARKE = "[GESCHWÄRZT]"
MIN_LAENGE = 8
_MUSTER = re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}")


class Schwaerzer:
    def __init__(self) -> None:
        self._werte: set[str] = set()
        self._sperre = threading.Lock()

    def registriere(self, wert: str) -> None:
        if isinstance(wert, str) and len(wert) >= MIN_LAENGE:
            with self._sperre:
                self._werte.add(wert)

    def schwaerze(self, text: str) -> str:
        with self._sperre:
            werte = sorted(self._werte, key=len, reverse=True)
        for wert in werte:
            text = text.replace(wert, MARKE)
        return _MUSTER.sub(MARKE, text)

    def schwaerze_daten(self, obj: object) -> object:
        if isinstance(obj, str):
            return self.schwaerze(obj)
        if isinstance(obj, dict):
            return {self.schwaerze_daten(k): self.schwaerze_daten(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.schwaerze_daten(v) for v in obj]
        if isinstance(obj, tuple):
            return tuple(self.schwaerze_daten(v) for v in obj)
        return obj

    def schwaerze_ausnahme(self, exc: BaseException) -> str:
        return self.schwaerze("".join(traceback.format_exception(exc)))


class ProtokollFilter(logging.Filter):
    """Schwärzt Nachricht, Argumente und Traceback eines Protokolleintrags (am Handler anbringen)."""

    def __init__(self, schwaerzer: Schwaerzer) -> None:
        super().__init__()
        self._schwaerzer = schwaerzer

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = self._schwaerzer.schwaerze(record.getMessage())
        record.args = None
        if record.exc_info:
            record.exc_text = self._schwaerzer.schwaerze("".join(traceback.format_exception(*record.exc_info)))
            record.exc_info = None
        elif record.exc_text:
            record.exc_text = self._schwaerzer.schwaerze(record.exc_text)
        if record.stack_info:
            record.stack_info = self._schwaerzer.schwaerze(record.stack_info)
        return True
