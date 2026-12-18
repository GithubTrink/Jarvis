"""Sprache eines Textes erkennen (Deutsch, Englisch, Französisch) – offline, über häufige Wörter und Akzentzeichen.

Es genügt für kurze Sprechtexte, die Stimme zu wählen. Ist nichts Eindeutiges zu erkennen, gilt Deutsch.
"""

from __future__ import annotations

import re

STANDARD = "de"
_WORT = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)

_WOERTER = {
    "de": frozenset(
        "der die das und ist nicht ein eine einen ich du er wir ihr sie es mit für auf den dem des zu von im "
        "in an aus bei auch wie was wer wo wann warum wenn dass aber oder nur noch sehr gern gerne bitte "
        "danke ja nein hallo kein mehr schon habe hast hat sind war wird kann kannst mich mir dir dich uns "
        "diese dieser".split()
    ),
    "en": frozenset(
        "the and is are was were you your we they he she it of to in on for with this that these those have "
        "has had not be been will would can could should do does did what who where when why how or but if so "
        "very please thanks thank yes no hello hi my me at from by as an a there here about".split()
    ),
    "fr": frozenset(
        "le la les un une des du de et est sont pas vous nous je tu il elle ils elles ce cette ces que qui "
        "quoi dans pour avec sur sous par au aux en ne se sa son ses mais ou donc car si très bien oui non "
        "bonjour salut merci s'il plaît mon ma mes ton ta tes votre notre peut peux être avoir fait c'est "
        "j'ai l'on qu'il qu'elle d'un d'une l'heure".split()
    ),
}
_AKZENTE = {"de": "äöüß", "fr": "éèêàçùôîïâëûœ"}


def erkenne_sprache(text: str) -> str:
    """``de``, ``en`` oder ``fr``."""
    woerter = [w.lower().replace("’", "'") for w in _WORT.findall(text)]
    punkte = {sprache: 0.0 for sprache in _WOERTER}
    for wort in woerter:
        for sprache, menge in _WOERTER.items():
            if wort in menge or wort.split("'")[-1] in menge and "'" in wort:
                punkte[sprache] += 1
    for zeichen in text.lower():
        for sprache, akzente in _AKZENTE.items():
            if zeichen in akzente:
                punkte[sprache] += 1.5
    beste = max(punkte, key=lambda s: (punkte[s], s == STANDARD))
    return beste if punkte[beste] > 0 else STANDARD
