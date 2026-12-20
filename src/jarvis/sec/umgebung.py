"""Unterprozesse mit ausdrücklicher, minimaler Umgebung starten (Auflage A-9).

Piper, ffmpeg u. a. erben nie die Umgebung des Kerns; nur die Variablen aus ``ERLAUBT`` und ausdrücklich
übergebene Zusätze werden durchgereicht.
"""

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Mapping

ERLAUBT = frozenset(
    {"PATH", "HOME", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "XDG_RUNTIME_DIR", "PULSE_SERVER", "PIPEWIRE_RUNTIME_DIR"}
)
_GEHEIM = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWORT", re.IGNORECASE)


def minimale_umgebung(zusatz: Mapping[str, str] | None = None) -> dict[str, str]:
    umgebung = {name: wert for name, wert in os.environ.items() if name in ERLAUBT}
    for name, wert in (zusatz or {}).items():
        if _GEHEIM.search(name):
            raise ValueError(f"Variable {name} sieht nach einem Geheimnis aus und wird nicht weitergegeben")
        umgebung[name] = wert
    return umgebung


def starte(args, *, zusatz_umgebung: Mapping[str, str] | None = None, **kwargs) -> subprocess.CompletedProcess:
    if "env" in kwargs:
        raise TypeError("starte() setzt die Umgebung selbst; env= ist nicht erlaubt")
    return subprocess.run(args, env=minimale_umgebung(zusatz_umgebung), **kwargs)


def starte_strom(args, *, zusatz_umgebung: Mapping[str, str] | None = None, **kwargs) -> subprocess.Popen:
    """Wie ``starte``, aber als laufender Prozess (``Popen``) für Fälle, in denen die Ausgabe begrenzt gelesen wird."""
    if "env" in kwargs:
        raise TypeError("starte_strom() setzt die Umgebung selbst; env= ist nicht erlaubt")
    return subprocess.Popen(args, env=minimale_umgebung(zusatz_umgebung), **kwargs)  # noqa: S603
