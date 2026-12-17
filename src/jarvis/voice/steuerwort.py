"""Steuerwort-Abgleich (ARCH-001 Nachtrag 2026-12-17): kurze Äußerungen auf die Wörter der Befehlsliste setzen.

Parakeet kennt keine Wortvorgabe. Bei Äußerungen bis 4 Wörter wird jedes Wort, das einem Steuerwort ähnelt
(„Javis“ → „jarvis“, „Stop“ → „stopp“), durch dieses ersetzt; längere Sätze bleiben unverändert.
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Sequence

from jarvis.config.schema import Befehle

MAX_WOERTER = 4
AEHNLICHKEIT = 0.75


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


def steuerwort_abgleich(text: str, worte: Sequence[str], max_woerter: int = MAX_WOERTER,
                        aehnlichkeit: float = AEHNLICHKEIT) -> str:
    """Kurze Äußerung: normalisierte Wörter, ähnliche auf das Steuerwort gesetzt; sonst ``text`` unverändert."""
    woerter = normalisiere(text)
    if not woerter or len(woerter) > max_woerter:
        return text
    liste = list(worte)
    return " ".join((difflib.get_close_matches(w, liste, n=1, cutoff=aehnlichkeit) or [w])[0] for w in woerter)
