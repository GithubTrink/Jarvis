"""Normalisierung gesprochener Befehle (Kleinschreibung, Satzzeichen weg) und Steuerwörter aus der Befehlsliste."""

from __future__ import annotations

import re

from jarvis.config.schema import Befehle


def normalisiere(text: str) -> list[str]:
    """Kleinschreibung, Satzzeichen weg, Bindestriche als Leerzeichen, ß → ss."""
    text = text.lower().replace("-", " ").replace("ß", "ss")
    return re.sub(r"[^\w\s]", " ", text).split()


def steuerworte(befehle: Befehle) -> tuple[str, ...]:
    """Einzelwörter aller Befehle (befehle.yaml), normalisiert, ohne Doppelte, in Reihenfolge."""
    worte: dict[str, None] = {}
    for befehl in befehle.befehle.values():
        for wendung in befehl.woerter:
            worte.update(dict.fromkeys(normalisiere(wendung)))
    return tuple(worte)
