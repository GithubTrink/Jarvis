"""Textnormalisierung für gesprochene Befehle."""

from __future__ import annotations

import re


def normalisiere(text: str) -> list[str]:
    """Kleinschreibung, Satzzeichen weg, Bindestriche als Leerzeichen, ß → ss."""
    text = text.lower().replace("-", " ").replace("ß", "ss")
    return re.sub(r"[^\w\s]", " ", text).split()
