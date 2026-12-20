"""Start des Gedächtnis-Arbeiters als Kindprozess des Kerns (TASK-120, ARCH-052, Security-Audit Welle 2).

Nur bei ``aktiv: true``. Die Umgebung ist minimal (``sec.umgebung``); der Kern gibt **keinen** Schlüssel
weiter – weder den Anthropic- noch einen OpenRouter-Schlüssel. Der Arbeiter liest seine eigene Schlüsseldatei selbst;
der Kern kennt sie nicht.
"""

from __future__ import annotations

import contextlib
import logging
import os as betriebssystem
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from jarvis.config.schema import GedaechtnisKiKonf
from jarvis.sec.umgebung import minimale_umgebung

log = logging.getLogger("jarvis.core")

# nicht geheim, aber nötig, damit der Arbeiter dieselben Ordner und dasselbe Paket findet
_DURCHREICHEN = ("XDG_CONFIG_HOME", "PYTHONPATH")


def starte_arbeiter(konf: GedaechtnisKiKonf, wurzel: Path | None, *,
                    popen: Callable[..., Any] = subprocess.Popen) -> Any | None:
    """Startet ``python -m jarvis.gk``; ohne ``aktiv``, ohne Datenwurzel oder bei ``start: extern`` passiert nichts."""
    if not konf.aktiv or wurzel is None or konf.start != "kern":
        return None
    zusatz = {"JARVIS_HOME": str(wurzel)}
    zusatz.update({n: wert for n in _DURCHREICHEN if (wert := betriebssystem.getenv(n))})
    try:
        return popen([sys.executable, "-m", "jarvis.gk", "--wurzel", str(wurzel)], env=minimale_umgebung(zusatz),
                     stdin=subprocess.DEVNULL)
    except OSError as exc:
        log.warning("Arbeiter nicht gestartet (%s) – der Kern arbeitet wie bisher", type(exc).__name__)
        return None


NEUSTART_PAUSEN_S = (5, 30, 120)  # wachsende Pause vor dem 1., 2. und 3. Neustart
NEUSTARTS_JE_STUNDE = len(NEUSTART_PAUSEN_S)
STUNDE_S = 3600.0


class ArbeiterAufsicht:
    """Beaufsichtigt den Kindprozess (Betrieb ``kern``, SIC-18): Neustart nach Absturz, sauberes Beenden.

    Höchstens drei Neustarts je Stunde mit Pausen von 5, 30 und 120 s; danach gibt die Aufsicht auf, meldet das einmal
    und der Kern arbeitet nach dem bisherigen Verfahren. Ohne ``aktiv`` oder bei ``start: extern`` tut sie nichts.
    """

    def __init__(self, konf: GedaechtnisKiKonf, wurzel: Path | None, *, popen: Callable[..., Any] = subprocess.Popen,
                 zeit: Callable[[], float] = time.monotonic, melde: Callable[[str], None] = log.warning) -> None:
        self._konf, self._wurzel, self._popen, self._zeit, self._melde = konf, wurzel, popen, zeit, melde
        self.prozess: Any = None
        self._neustarts: list[float] = []
        self._naechster: float | None = None
        self._aufgegeben = False

    def starte(self) -> None:
        self.prozess = starte_arbeiter(self._konf, self._wurzel, popen=self._popen)

    def pruefe(self) -> None:
        """Von der Pflegeschleife aufgerufen: erkennt einen Absturz und startet nach der Pause neu."""
        if self.prozess is None or self._aufgegeben:
            return
        jetzt = self._zeit()
        if self._naechster is None:
            if self.prozess.poll() is None:
                return
            self._neustarts = [t for t in self._neustarts if jetzt - t < STUNDE_S]
            if len(self._neustarts) >= NEUSTARTS_JE_STUNDE:
                self._aufgegeben = True
                self._melde("Der Gedächtnis-Arbeiter ist mehrfach abgestürzt und wird nicht mehr neu gestartet – "
                            "der Kern arbeitet nach dem bisherigen Verfahren.")
                return
            self._naechster = jetzt + NEUSTART_PAUSEN_S[len(self._neustarts)]
        if jetzt >= self._naechster:
            self._naechster = None
            self._neustarts.append(jetzt)
            neu = starte_arbeiter(self._konf, self._wurzel, popen=self._popen)
            if neu is None:
                self._aufgegeben = True
            else:
                self.prozess = neu

    def beende(self, frist_s: float = 3) -> None:
        """SIGTERM, dann höchstens ``frist_s`` warten, danach SIGKILL."""
        prozess, self.prozess = self.prozess, None
        if prozess is None:
            return
        with contextlib.suppress(Exception):
            prozess.terminate()
            try:
                prozess.wait(frist_s)
            except subprocess.TimeoutExpired:
                prozess.kill()
