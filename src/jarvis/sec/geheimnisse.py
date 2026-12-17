"""Geheimnisquelle (ARCH-024, Auflage A-5): Schlüssel nur an einer Stelle greifbar.

Stufe 1: aus der Umgebung (systemd ``EnvironmentFile`` mit Rechten 0600). Die Variablen werden beim Laden
aus der Umgebung entfernt, damit Unterprozesse und Absturzberichte sie nicht sehen, und für die Schwärzung
registriert. KeePassXC folgt in Stufe 2 hinter demselben Port.
"""

from __future__ import annotations

import os
import stat
from collections.abc import Iterable, MutableMapping
from pathlib import Path
from typing import Protocol

from jarvis.sec.schwaerzung import Schwaerzer


class GeheimnisFehlt(KeyError):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.name = name

    def __str__(self) -> str:
        return f"Geheimnis '{self.name}' ist nicht gesetzt"


class Geheimnisquelle(Protocol):
    def hole(self, name: str) -> str: ...


class UmgebungsQuelle:
    def __init__(
        self,
        schwaerzer: Schwaerzer,
        namen: Iterable[str] = ("ANTHROPIC_API_KEY",),
        umgebung: MutableMapping[str, str] | None = None,
    ) -> None:
        umgebung = os.environ if umgebung is None else umgebung
        self._werte: dict[str, str] = {}
        for name in namen:
            wert = umgebung.pop(name, None)
            if wert:
                self._werte[name] = wert
                schwaerzer.registriere(wert)

    def hole(self, name: str) -> str:
        try:
            return self._werte[name]
        except KeyError:
            raise GeheimnisFehlt(name) from None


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
