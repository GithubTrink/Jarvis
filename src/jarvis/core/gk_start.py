"""Start des Gedächtnis-Arbeiters als Kindprozess des Kerns (TASK-120, ARCH-052, Security-Audit Welle 2).

Nur bei ``aktiv: true``. Die Umgebung ist minimal (``sec.umgebung``); der Kern gibt **keinen** Schlüssel
weiter – weder den Anthropic- noch einen OpenRouter-Schlüssel. Der Arbeiter liest seine eigene Schlüsseldatei selbst;
der Kern kennt sie nicht.
"""

from __future__ import annotations

import logging
import os as betriebssystem
import subprocess
import sys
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
    """Startet ``python -m jarvis.gk``; ohne ``aktiv`` oder ohne Datenwurzel passiert nichts."""
    if not konf.aktiv or wurzel is None:
        return None
    zusatz = {"JARVIS_HOME": str(wurzel)}
    zusatz.update({n: wert for n in _DURCHREICHEN if (wert := betriebssystem.getenv(n))})
    try:
        return popen([sys.executable, "-m", "jarvis.gk", "--wurzel", str(wurzel)], env=minimale_umgebung(zusatz),
                     stdin=subprocess.DEVNULL)
    except OSError as exc:
        log.warning("Arbeiter nicht gestartet (%s) – der Kern arbeitet wie bisher", type(exc).__name__)
        return None
