"""Schwärzung des API-Schlüssels in Protokoll, Modellanfragen und Anzeige.

Registrierte Werte und alles, was wie ein Anthropic-Schlüssel aussieht, werden durch ``MARKE`` ersetzt, bevor
Text das Programm verlässt.
"""

from __future__ import annotations

import logging
import re
import threading

MARKE = "[GESCHWÄRZT]"
MIN_LAENGE = 8
_MUSTER = re.compile(r"sk-(?:ant|or)-[A-Za-z0-9_-]{10,}")  # Anthropic- und OpenRouter-Schlüssel


class Schwaerzer:
    def __init__(self) -> None:
        self._werte: list[str] = []
        self._sperre = threading.Lock()

    def registriere(self, wert: str) -> None:
        if isinstance(wert, str) and len(wert) >= MIN_LAENGE:
            with self._sperre:
                if wert not in self._werte:
                    self._werte = sorted([*self._werte, wert], key=len, reverse=True)

    def schwaerze(self, text: str) -> str:
        with self._sperre:
            werte = list(self._werte)
        for wert in werte:
            text = text.replace(wert, MARKE)
        return _MUSTER.sub(MARKE, text)

    def schwaerze_daten(self, obj: object) -> object:
        """Schwärzt alle Zeichenketten in Zuordnungen, Listen und Tupeln (auch Schlüssel)."""
        if isinstance(obj, str):
            return self.schwaerze(obj)
        if isinstance(obj, dict):
            return {self.schwaerze_daten(k): self.schwaerze_daten(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.schwaerze_daten(v) for v in obj]
        if isinstance(obj, tuple):
            return tuple(self.schwaerze_daten(v) for v in obj)
        return obj


class ProtokollFilter(logging.Filter):
    """Schwärzt Nachricht und Argumente eines Protokolleintrags."""

    def __init__(self, schwaerzer: Schwaerzer) -> None:
        super().__init__()
        self._schwaerzer = schwaerzer

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = self._schwaerzer.schwaerze(record.getMessage())
        record.args = None
        return True
