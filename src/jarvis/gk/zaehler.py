"""Zähler für den freien Zugang (TASK-129, ARCH-053, Konzept §6.7).

Je Minute und je Tag (UTC), **vor** dem Aufruf geprüft und gebucht. Der Tageszähler ist die harte Obergrenze (A4): beim
Erreichen ruht der freie Zugang bis zum nächsten Tag. Der Minutenzähler verzögert, statt zu verwerfen. Die Zähler
stehen in ``<wurzel>/gk/zaehler.json`` und überstehen einen Neustart; ein Neustart setzt sie nie zurück. Enthalten
sind nur Zahlen und Zeitstempel, nie Inhalte.
"""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from jarvis.core.uhr import Uhr
from jarvis.gk.sperre import ablage_sperre

MINUTE_S = 60.0


def naechster_tag_utc(jetzt: datetime) -> datetime:
    """Beginn des nächsten UTC-Tages."""
    heute = jetzt.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return heute + timedelta(days=1)


class Zaehler:
    def __init__(self, ordner: Path, uhr: Uhr, *, je_tag: int, je_minute: int, laeufe_je_tag: int) -> None:
        self._datei = Path(ordner) / "zaehler.json"
        self._uhr = uhr
        self.je_tag, self.je_minute, self.laeufe_je_tag = je_tag, je_minute, laeufe_je_tag

    def _lese(self) -> dict:
        heute = self._uhr.jetzt().astimezone(UTC).date().isoformat()
        try:
            daten = json.loads(self._datei.read_text(encoding="utf-8"))
            if daten.get("tag") == heute and isinstance(daten.get("minute"), list):
                return {"tag": heute, "anfragen": int(daten["anfragen"]), "laeufe": int(daten.get("laeufe", 0)),
                        "minute": [float(x) for x in daten["minute"]]}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        return {"tag": heute, "anfragen": 0, "laeufe": 0, "minute": []}

    def _schreibe(self, daten: dict) -> None:
        self._datei.parent.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(prefix=".", suffix=".tmp", dir=self._datei.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as datei:
                datei.write(json.dumps(daten))
                datei.flush()
                os.fsync(datei.fileno())
            os.chmod(temp, 0o600)
            os.replace(temp, self._datei)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temp)
            raise

    def _fenster(self, daten: dict, jetzt: float) -> list[float]:
        return [t for t in daten["minute"] if jetzt - t < MINUTE_S]

    def tag_erschoepft(self) -> bool:
        return self._lese()["anfragen"] >= self.je_tag

    def warte_s(self) -> float:
        """Sekunden bis zum nächsten freien Platz im Minutenfenster (0 = sofort)."""
        daten = self._lese()
        jetzt = self._uhr.jetzt().timestamp()
        fenster = self._fenster(daten, jetzt)
        if len(fenster) < self.je_minute:
            return 0.0
        return max(0.0, MINUTE_S - (jetzt - sorted(fenster)[len(fenster) - self.je_minute]))

    def buche_anfrage(self) -> None:
        with ablage_sperre(self._datei):  # SEC-F-19: Lesen-Ändern-Schreiben unter Dateisperre
            daten = self._lese()
            jetzt = self._uhr.jetzt().timestamp()
            daten["anfragen"] += 1
            daten["minute"] = [*self._fenster(daten, jetzt), jetzt]
            self._schreibe(daten)

    def buche_lauf(self) -> bool:
        """Bucht einen Lauf (ein Auftrag); ``False``, wenn ``laeufe_je_tag`` erreicht ist (nichts gebucht)."""
        with ablage_sperre(self._datei):
            daten = self._lese()
            if daten["laeufe"] >= self.laeufe_je_tag:
                return False
            daten["laeufe"] += 1
            self._schreibe(daten)
            return True

    def storniere_lauf(self) -> None:
        """Nimmt einen gebuchten Lauf zurück, der nie arbeiten konnte (Zugang pausiert, nichts erreicht)."""
        with ablage_sperre(self._datei):
            daten = self._lese()
            if daten["laeufe"] > 0:
                daten["laeufe"] -= 1
                self._schreibe(daten)

    def anfragen_heute(self) -> int:
        return self._lese()["anfragen"]
