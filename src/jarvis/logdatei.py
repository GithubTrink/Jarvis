"""Logdatei des Prototyps (TASK-088): spiegelt die Terminalzeilen nach ``$XDG_STATE_HOME/jarvis/jarvis.log``.

Die Zeilen sind schon geschwärzt, wenn sie hier ankommen. Die Datei wird je Lauf neu angelegt (Modus 0600).
"""

from __future__ import annotations

import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any


class Logdatei:
    def __init__(self, umgebung: Mapping[str, str]) -> None:
        basis = umgebung.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
        self.pfad = Path(basis) / "jarvis" / "jarvis.log"
        self._datei: Any = None
        self._defekt = False

    def schreibe(self, text: str) -> None:
        if self._defekt:
            return
        try:
            if self._datei is None:
                self.pfad.parent.mkdir(parents=True, exist_ok=True)
                self._datei = self.pfad.open("w", encoding="utf-8")
                self.pfad.chmod(0o600)
            self._datei.write(f"{time.strftime('%H:%M:%S')} {text}\n")
            self._datei.flush()
        except OSError:
            self._defekt = True  # kein Log ist besser als ein Absturz


class ProtokollAdapter:
    """Umhüllt einen ``ModellAdapter`` und protokolliert Anfrage und Antwort (schon geschwärzt, nur in die Logdatei)."""

    def __init__(self, adapter: Any, protokoll: Any) -> None:
        self._adapter = adapter
        self._protokoll = protokoll

    def sende(self, anfrage: Any, abbruch: Any):
        p = anfrage.prompt
        nachrichten = " | ".join(f"{n.rolle}: {n.text}" for n in p.nachrichten)
        self._protokoll(f"MODELL ← Anfrage {anfrage.modell_id} max_tokens={anfrage.max_tokens} "
                        f"denken={anfrage.denken} effort={anfrage.effort}\n"
                        f"   system(fest): {p.fest!r}\n   system(variabel): {p.variabel!r}\n"
                        f"   nachrichten: {nachrichten}")
        teile: list[str] = []
        for ereignis in self._adapter.sende(anfrage, abbruch):
            art = type(ereignis).__name__
            if art == "TextTeil":
                teile.append(ereignis.text)
            elif art == "Fertig":
                self._protokoll(f"MODELL → Antwort {''.join(teile)!r} | Stop: {ereignis.stop_grund} | "
                                f"Nutzung: {ereignis.nutzung}")
            elif art == "Fehler":
                self._protokoll(f"MODELL → Fehler {ereignis.art}: {ereignis.meldung} | bisher: {''.join(teile)!r}")
            elif art == "Abgebrochen":
                self._protokoll(f"MODELL → abgebrochen | bisher: {''.join(teile)!r}")
            yield ereignis
