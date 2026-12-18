"""Kostenbuch: Summen je Tag und Abrechnungsmonat, über Starts hinweg (``~/.jarvis/kosten.json``).

Der Abrechnungsmonat beginnt am Stichtag (11.). Beträge sind Schätzungen aus Tokens × Preistabelle. Das Buch ist
nur eine Anzeige- und Auswertungsgrundlage; eine Sperre gibt es nur, wenn der Nutzer ``--kosten-max`` setzt.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import date
from pathlib import Path

log = logging.getLogger("jarvis.kosten")

STICHTAG = 11


def abrechnungsmonat(tag: date, stichtag: int = STICHTAG) -> str:
    """``2026-12`` für den Zeitraum 11.12.–10.01.; Tage vor dem Stichtag gehören zum Vormonat."""
    jahr, monat = tag.year, tag.month
    if tag.day < stichtag:
        jahr, monat = (jahr - 1, 12) if monat == 1 else (jahr, monat - 1)
    return f"{jahr:04d}-{monat:02d}"


class Kostenbuch:
    def __init__(self, datei: Path | None) -> None:
        self._datei = datei
        self._sperre = threading.Lock()
        self._tage: dict[str, float] = {}
        self._monate: dict[str, float] = {}
        if datei is not None:
            try:
                inhalt = json.loads(datei.read_text(encoding="utf-8"))
                self._tage = {str(k): float(v) for k, v in inhalt.get("tage", {}).items()}
                self._monate = {str(k): float(v) for k, v in inhalt.get("monate", {}).items()}
            except (OSError, ValueError, AttributeError):
                log.warning("Kostenbuch nicht lesbar – beginnt bei null")

    def buche(self, tag: date, usd: float) -> None:
        with self._sperre:
            t, m = tag.isoformat(), abrechnungsmonat(tag)
            self._tage[t] = self._tage.get(t, 0.0) + usd
            self._monate[m] = self._monate.get(m, 0.0) + usd
            self._speichern()

    def heute(self, tag: date) -> float:
        return self._tage.get(tag.isoformat(), 0.0)

    def monat(self, tag: date) -> float:
        return self._monate.get(abrechnungsmonat(tag), 0.0)

    def _speichern(self) -> None:
        if self._datei is None:
            return
        try:
            self._datei.parent.mkdir(parents=True, exist_ok=True)
            temp = self._datei.with_suffix(".tmp")
            temp.write_text(json.dumps({"tage": self._tage, "monate": self._monate}, indent=1, sort_keys=True),
                            encoding="utf-8")
            os.replace(temp, self._datei)
        except OSError as exc:
            log.error("Kostenbuch nicht gespeichert: %s", type(exc).__name__)
