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
    try:  # kein Symlink (O_NOFOLLOW), nur eine normale Datei, Eigentümer ist der laufende Nutzer (SEC-F-17)
        fd = os.open(pfad, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None, [f"Schlüsseldatei {pfad} fehlt"]
    except OSError:
        return None, [f"Schlüsseldatei {pfad} nicht lesbar (Symlinks sind nicht erlaubt)"]
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            return None, [f"Schlüsseldatei {pfad} ist keine normale Datei"]
        if info.st_uid != os.getuid():
            return None, [f"Schlüsseldatei {pfad} gehört einem anderen Eigentümer – freier Zugang bleibt aus"]
        modus = stat.S_IMODE(info.st_mode)
        if modus != 0o600:
            return None, [f"Schlüsseldatei {pfad} hat Rechte {modus:04o}, erwartet 0600 – freier Zugang bleibt aus"]
        with os.fdopen(fd, encoding="utf-8", closefd=False) as datei:
            zeilen = datei.read(65536).splitlines()
    except (OSError, UnicodeDecodeError):
        return None, [f"Schlüsseldatei {pfad} nicht lesbar"]
    finally:
        os.close(fd)
    for zeile in zeilen:
        wert = _wert(zeile, name)
        if wert:
            return wert, []
    return None, [f"Schlüsseldatei {pfad} enthält {name} nicht"]
