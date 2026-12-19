"""Protokoll je Aufruf an ein freies Modell, ohne Inhalt (TASK-128, SIC-17).

Eine Zeile je Aufruf in ``<wurzel>/gk/anfragen.jsonl`` (Rechte 0600): Zeit, Auftragsart, Modellkennung, Datenklassen
im Prompt, Zeichenzahl, Ergebnis (``ok`` oder Fehlerart), Dauer. Nie Text, nie Schlüssel, nie Fehlermeldungen.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
from pathlib import Path

from jarvis.core.uhr import Uhr

log = logging.getLogger("jarvis.gk")

_WORT = re.compile(r"^[a-z_]{1,32}$")
_KENNUNG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")


class Anfragenprotokoll:
    def __init__(self, ordner: Path, uhr: Uhr) -> None:
        self._datei = Path(ordner) / "anfragen.jsonl"
        self._uhr = uhr

    def schreibe(self, *, art: str, modell: str, klassen: tuple[str, ...], zeichen: int, ergebnis: str,
                 dauer_s: float) -> None:
        # Nur geprüfte Kurzwerte: so kann kein Inhalt über ein Feld ins Protokoll geraten.
        zeile = {
            "zeit": self._uhr.jetzt().isoformat(),
            "art": art if _WORT.match(art) else "unbekannt",
            "modell": modell if _KENNUNG.match(modell) else "unbekannt",
            "klassen": [k for k in klassen if k in ("K0", "K1", "K2", "K3", "K4")],
            "zeichen": int(zeichen),
            "ergebnis": ergebnis if _WORT.match(ergebnis) else "fehler",
            "dauer_s": round(float(dauer_s), 3),
        }
        try:
            self._datei.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(self._datei, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as datei:
                datei.write(json.dumps(zeile, ensure_ascii=False) + "\n")
            with contextlib.suppress(OSError):
                os.chmod(self._datei, 0o600)
        except OSError as exc:  # das Protokoll darf die Arbeit nie stoppen
            log.warning("Anfragenprotokoll nicht geschrieben: %s", type(exc).__name__)
