"""Textnormalisierung für gesprochene Befehle."""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher


def normalisiere(text: str) -> list[str]:
    """Kleinschreibung, Satzzeichen weg, Bindestriche als Leerzeichen, ß → ss."""
    text = text.lower().replace("-", " ").replace("ß", "ss")
    return re.sub(r"[^\w\s]", " ", text).split()


def antwort_text(text: str) -> str:
    """Macht eine Antwort vergleichbar: NFKC, casefold, unsichtbare Zeichen weg (Cf, Variationsselektoren).

    Vollbreite („ＪＡ“) und Nullbreitenzeichen („ni\u200bcht“) ergeben so dasselbe wie die Schreibweise ohne Tarnung.
    Ähnliche Buchstaben anderer Schriften (punktloses ı) werden bewusst nicht gleichgesetzt.
    """
    glatt = unicodedata.normalize("NFKC", str(text)).casefold()
    return "".join(z for z in glatt if unicodedata.category(z) != "Cf" and not 0xFE00 <= ord(z) <= 0xFE0F
                   and not 0xE0100 <= ord(z) <= 0xE01EF)


_NAME = "jarvis"
_KOMMANDOS = {"stopp": "stopp", "stop": "stopp", "stoppe": "stopp", "weiter": "weiter", "mute": "mute"}


def kanonisch(woerter: list[str]) -> list[str]:
    """Gängige Hörfehler beim Rufnamen glätten: „Davis Stop“, „Javis Stopp“ → „jarvis stopp“.

    Nur zweiteilige Äußerungen aus Rufname und Befehlswort (stopp, weiter, mute); alles andere bleibt unverändert.
    """
    if len(woerter) == 2 and woerter[1] in _KOMMANDOS and (
            woerter[0] == _NAME or SequenceMatcher(None, woerter[0], _NAME).ratio() >= 0.7):
        return [_NAME, _KOMMANDOS[woerter[1]]]
    return woerter
