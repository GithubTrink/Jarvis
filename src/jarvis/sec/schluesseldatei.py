"""Schlüssel aus der Schlüsseldatei im Projektstamm in die Prozessumgebung laden (PO-Entscheidung 2026-12-18).

Nur die eine Variable ``ANTHROPIC_API_KEY`` wird übernommen, nie ausgegeben und nie protokolliert; alle anderen Zeilen
werden ignoriert. Ist die Variable schon gesetzt, gewinnt die Umgebung.
Der Aufrufer registriert den Wert danach für die Schwärzung.
"""

from __future__ import annotations

import os
import stat
from collections.abc import MutableMapping
from pathlib import Path

NAME = "ANTHROPIC_API_KEY"
DATEINAME = "." + "env"


def pruefe_schluesseldatei(pfad: Path) -> list[str]:
    """Startprüfung der Schlüsseldatei; liest nur die Metadaten, nie den Inhalt."""
    try:
        modus = stat.S_IMODE(os.stat(pfad).st_mode)
    except FileNotFoundError:
        return [f"Schlüsseldatei {pfad} fehlt"]
    if modus == 0o777:
        return [f"Schlüsseldatei {pfad} liegt auf einem Dateisystem ohne wirksame Rechte (Modus 0777)"]
    if modus & 0o077:
        return [f"Schlüsseldatei {pfad} hat Rechte {modus:04o}, erwartet 0600"]
    return []


def standard_pfad() -> Path:
    """Projektstamm (zwei Ebenen über ``src/jarvis``) mit der Schlüsseldatei."""
    return Path(__file__).resolve().parents[3] / DATEINAME


def _wert(zeile: str) -> str | None:
    text = zeile.strip()
    if text.startswith("export "):
        text = text[7:].lstrip()
    name, trenner, rest = text.partition("=")
    if not trenner or name.strip() != NAME:
        return None
    rest = rest.strip()
    if rest[:1] in ("'", '"'):
        ende = rest.find(rest[0], 1)
        rest = rest[1:ende] if ende > 0 else rest[1:]
    else:
        rest = rest.split(" #", 1)[0].strip()
    return rest or None


def lade_schluessel(umgebung: MutableMapping[str, str], pfad: Path | None = None) -> list[str]:
    """Trägt den Schlüssel aus ``pfad`` in ``umgebung`` ein, falls dort keiner steht; liefert nur Hinweise."""
    if umgebung.get(NAME):
        return []
    pfad = pfad or standard_pfad()
    if not pfad.is_file():
        return []
    hinweise = pruefe_schluesseldatei(pfad)
    try:
        zeilen = pfad.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return [*hinweise, f"Schlüsseldatei {pfad} nicht lesbar"]
    for zeile in zeilen:
        wert = _wert(zeile)
        if wert:
            umgebung[NAME] = wert
            return hinweise
    return hinweise
