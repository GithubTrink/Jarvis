"""Schlüsseldatei des freien Zugangs (TASK-120, Security-Audit Welle 2): nur der Arbeiter liest sie.

Die Datei muss Rechte 0600 haben; bei anderen Rechten oder fehlender Datei startet der Zugang nicht. Hinweise nennen nie
einen Wert. Der Kern importiert und liest dieses Modul nie.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path


def _wert(zeile: str, name: str) -> str | None:
    text = zeile.strip()
    if text.startswith("export "):
        text = text[7:].lstrip()
    var, trenner, rest = text.partition("=")
    if not trenner or var.strip() != name:
        return None
    rest = rest.strip()
    if rest[:1] in ("'", '"'):
        ende = rest.find(rest[0], 1)
        rest = rest[1:ende] if ende > 0 else rest[1:]
    else:
        rest = rest.split(" #", 1)[0].strip()
    return rest or None


def lade_schluessel_datei(pfad: Path, name: str) -> tuple[str | None, list[str]]:
    """Liest den Wert der Variable ``name``; Rückgabe ``(wert | None, hinweise)``; die Hinweise nennen nie den Wert."""
    pfad = Path(os.path.expanduser(str(pfad)))
    try:
        modus = stat.S_IMODE(os.stat(pfad).st_mode)
    except OSError:
        return None, [f"Schlüsseldatei {pfad} fehlt"]
    if modus != 0o600:
        return None, [f"Schlüsseldatei {pfad} hat Rechte {modus:04o}, erwartet 0600 – freier Zugang bleibt aus"]
    try:
        zeilen = pfad.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None, [f"Schlüsseldatei {pfad} nicht lesbar"]
    for zeile in zeilen:
        wert = _wert(zeile, name)
        if wert:
            return wert, []
    return None, [f"Schlüsseldatei {pfad} enthält {name} nicht"]
