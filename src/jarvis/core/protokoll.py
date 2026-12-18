"""Anfrageprotokoll (TASK-028, SWR-MEM-007): genau ein Eintrag je Anfrage in ``protokoll/<datum>.jsonl``.

Felder nach ``docs/data-model.md`` §2.2. Kein Prompt- und kein Antwortinhalt (der Wortlaut steht im Verlauf).
Alles wird vor dem Schreiben geschwärzt (A-9); Dateien älter als 7 Tage werden gelöscht, die Kostensummen bleiben im
Kostenbuch. Fehler beim Schreiben stören das Gespräch nie.
"""

from __future__ import annotations

import json
import logging
from datetime import date, timedelta
from pathlib import Path

from jarvis.config.schema import Preise
from jarvis.core.uhr import Uhr
from jarvis.model.port import Nutzung
from jarvis.sec.schwaerzung import Schwaerzer

log = logging.getLogger("jarvis.protokoll_datei")

AUFBEWAHRUNG_TAGE = 7


class Anfrageprotokoll:
    def __init__(self, wurzel: Path, uhr: Uhr, schwaerzer: Schwaerzer | None = None,
                 preise: Preise | None = None) -> None:
        self._ordner = Path(wurzel) / "protokoll"
        self._uhr = uhr
        self._schwaerzer = schwaerzer or Schwaerzer()
        self._preise = preise
        self._zaehler = 0

    def kosten_usd(self, modell_id: str | None, n: Nutzung) -> float | None:
        preis = self._preise.modelle.get(modell_id) if self._preise and modell_id else None
        if preis is None:
            return None
        return (n.eingabe * preis.eingabe + n.ausgabe * preis.ausgabe
                + n.cache_lesen * preis.cache_lesen + n.cache_schreiben * preis.cache_schreiben) / 1e6

    def schreibe(self, **felder: object) -> None:
        jetzt = self._uhr.jetzt()
        self._zaehler += 1
        eintrag = {"art": "anfrage", "zeit": jetzt.isoformat(), "anfrage_id": f"{jetzt:%Y%m%d}-{self._zaehler}",
                   "kategorie": "dialog", **felder}
        try:
            self._ordner.mkdir(parents=True, exist_ok=True)
            zeile = self._schwaerzer.schwaerze(json.dumps(eintrag, ensure_ascii=False))
            with (self._ordner / f"{jetzt.date().isoformat()}.jsonl").open("a", encoding="utf-8") as datei:
                datei.write(zeile + "\n")
        except OSError as exc:
            log.error("Anfrageprotokoll nicht geschrieben: %s", type(exc).__name__)
            return
        self.bereinige()

    def bereinige(self) -> None:
        grenze = self._uhr.jetzt().date() - timedelta(days=AUFBEWAHRUNG_TAGE)
        for pfad in self._ordner.glob("*.jsonl"):
            try:
                if date.fromisoformat(pfad.stem) < grenze:
                    pfad.unlink(missing_ok=True)
            except ValueError:
                continue
