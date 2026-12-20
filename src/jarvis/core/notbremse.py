"""Notbremse der Gedächtnis-KI (TASK-130, SIC-19, DEC-008 Punkt 6).

Mehr als ``SCHWELLE`` zurückgenommene Läufe an einem Tag (Rücknahme durch den Prüflauf **oder** durch den Menschen;
Tag nach der Uhr der Datenwurzel) schalten den Arbeiter bis zum nächsten Tag ab. Der Zustand liegt atomar in
``<wurzel>/gk/notbremse.json`` und überlebt einen Neustart; jede Abfrage liest die Datei neu, so sehen auch zwei
Prozesse (Kern, Arbeiter, Kommandozeile) denselben Stand. Am nächsten Tag läuft der Arbeiter von selbst wieder an.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from pathlib import Path

from jarvis.core.uhr import Uhr

SCHWELLE = 2  # mehr als zwei zurückgenommene Läufe je Tag lösen die Notbremse aus


class Notbremse:
    def __init__(self, gk_ordner: Path, uhr: Uhr) -> None:
        self._datei = Path(gk_ordner) / "notbremse.json"
        self._uhr = uhr

    def _heute(self) -> str:
        return self._uhr.jetzt().date().isoformat()

    def _lies(self) -> dict:
        try:
            daten = json.loads(self._datei.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return daten if isinstance(daten, dict) else {}

    @staticmethod
    def _zahl(wert: object) -> int:
        """Nur ein echter, nichtnegativer ``int`` zählt; jede andere Eintragung in der Datei gilt als 0."""
        return wert if isinstance(wert, int) and not isinstance(wert, bool) and wert >= 0 else 0

    def _schreibe(self, daten: dict) -> None:
        self._datei.parent.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(prefix=".", suffix=".tmp", dir=self._datei.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as datei:
                json.dump(daten, datei)
                datei.flush()
                os.fsync(datei.fileno())
            os.replace(temp, self._datei)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temp)
            raise

    def zaehle_ruecknahme(self, lauf: str | None = None) -> bool:
        """Zählt eine Rücknahme; ``True``, wenn sie die Notbremse **jetzt** auslöst (die dritte des Tages).

        Mit ``lauf`` zählt jeder zurückgenommene Lauf je Tag nur einmal (PO 2026-12-20): Wird erst ein Teil per
        Sprachbefehl und der Rest per Kommandozeile zurückgenommen, ist das eine Zählung. Ohne ``lauf`` wie bisher.
        Ein älterer Zustand ohne Laufliste bleibt lesbar."""
        heute = self._heute()
        daten = self._lies()
        if daten.get("tag") != heute:
            daten = {"tag": heute, "anzahl": 0}
        if lauf is not None:
            bekannt = daten.get("laeufe")
            bekannt = [k for k in bekannt if isinstance(k, str)] if isinstance(bekannt, list) else []
            if lauf in bekannt:
                return False
            daten["laeufe"] = [*bekannt, lauf]
        daten["anzahl"] = self._zahl(daten.get("anzahl")) + 1
        ausgeloest = daten["anzahl"] > SCHWELLE and daten.get("aus_am") != heute
        if ausgeloest:
            daten["aus_am"] = heute
            daten["gemeldet"] = False
        self._schreibe(daten)
        return ausgeloest

    def aktiv(self) -> bool:
        """Ist der Arbeiter heute abgeschaltet? Nach Tageswechsel nicht mehr."""
        return self._lies().get("aus_am") == self._heute()

    def melde_einmal(self) -> bool:
        """``True`` genau einmal je Auslösung (für die Meldung an die Anzeige), auch über einen Neustart hinweg."""
        daten = self._lies()
        if daten.get("aus_am") != self._heute() or daten.get("gemeldet"):
            return False
        daten["gemeldet"] = True
        self._schreibe(daten)
        return True
