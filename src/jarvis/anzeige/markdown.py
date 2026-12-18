"""Markdown-Aufbereitung der Anzeige (ARCH-004, ARCH-026): Text aus dem Kern → Blockmodell für QML.

@implements SWR-UI-003 (Überschriften, Listen, Tabellen, Code-Blöcke)

Das Ergebnis enthält nur Klartext in festen Blockarten – kein HTML, keine Links, keine Bilder, keine Ressourcen.
Rohes HTML im Markdown bleibt wörtlicher Text; Link- und Bildziele werden verworfen, nur der sichtbare Text bleibt.
QML zeigt jedes Feld mit ``Text.PlainText`` (nie Rich-/Auto-/Markdown-Text).

Blockarten: ``h`` (stufe 2|3, text), ``absatz`` (text, vorspann), ``liste`` (geordnet, eintraege), ``tabelle``
(kopf, zeilen), ``code`` (text).
"""

from __future__ import annotations

import re

MAX_BLOECKE = 2000

# Steuerzeichen (außer Zeilenumbruch/Tab) sowie Bidi-/Zero-Width-Zeichen, die Text umdeuten oder verbergen
_STEUER = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")
_FENCE = re.compile(r"^\s*(```|~~~)")
_KOPF = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_LISTE = re.compile(r"^\s*([-*+]|\d+[.)])\s+(.*)$")
_TRENNER = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
_BILD = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_FETT = re.compile(r"\*\*(.+?)\*\*|__(.+?)__")
_KURSIV = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")
_CODE = re.compile(r"(`[^`]+`)")


def bereinige(text: str) -> str:
    return _STEUER.sub("", text.replace("\r\n", "\n").replace("\r", "\n"))


def _inline(text: str) -> str:
    """Entfernt Auszeichnungszeichen; Link-/Bildziele fallen weg, Inline-Code bleibt wörtlich."""
    teile = []
    for teil in _CODE.split(text):
        if teil.startswith("`") and teil.endswith("`") and len(teil) > 2:
            teile.append(teil[1:-1])
            continue
        teil = _BILD.sub(r"\1", teil)
        teil = _LINK.sub(r"\1", teil)
        teil = _FETT.sub(lambda m: m.group(1) or m.group(2), teil)
        teile.append(_KURSIV.sub(r"\1", teil))
    return "".join(teile).strip()


def _zellen(zeile: str) -> list[str]:
    zeile = zeile.strip()
    if zeile.startswith("|"):
        zeile = zeile[1:]
    if zeile.endswith("|"):
        zeile = zeile[:-1]
    return [_inline(z) for z in zeile.split("|")]


def _ist_tabellenanfang(zeilen: list[str], i: int) -> bool:
    return (
        "|" in zeilen[i]
        and i + 1 < len(zeilen)
        and "-" in zeilen[i + 1]
        and _TRENNER.match(zeilen[i + 1]) is not None
        and (("|" in zeilen[i + 1]) or len(_zellen(zeilen[i])) == 1)
    )


def _blockanfang(zeilen: list[str], i: int) -> bool:
    z = zeilen[i]
    return bool(_FENCE.match(z) or _KOPF.match(z) or _LISTE.match(z) or _ist_tabellenanfang(zeilen, i))


def bereite_auf(markdown: str, vorspann: bool = True) -> list[dict]:
    """Zerlegt Markdown in Blöcke (höchstens ``MAX_BLOECKE``); ``vorspann`` hebt den ersten Absatz hervor."""
    zeilen = bereinige(markdown).split("\n")
    bloecke: list[dict] = []
    i, n = 0, len(zeilen)
    while i < n and len(bloecke) < MAX_BLOECKE:
        z = zeilen[i]
        if not z.strip():
            i += 1
            continue
        if _FENCE.match(z):
            zaun = _FENCE.match(z).group(1)
            i += 1
            code: list[str] = []
            while i < n and not zeilen[i].strip().startswith(zaun):
                code.append(zeilen[i])
                i += 1
            i += 1  # schließender Zaun (oder Ende)
            bloecke.append({"art": "code", "text": "\n".join(code)})
        elif m := _KOPF.match(z):
            bloecke.append({"art": "h", "stufe": 2 if len(m.group(1)) <= 2 else 3, "text": _inline(m.group(2))})
            i += 1
        elif _ist_tabellenanfang(zeilen, i):
            kopf = _zellen(z)
            i += 2
            zellen = []
            while i < n and zeilen[i].strip():
                zeile = (_zellen(zeilen[i]) + [""] * len(kopf))[: len(kopf)]
                zellen.append(zeile)
                i += 1
            bloecke.append({"art": "tabelle", "kopf": kopf, "zeilen": zellen})
        elif m := _LISTE.match(z):
            geordnet = m.group(1)[0].isdigit()
            eintraege: list[str] = []
            while i < n:
                m = _LISTE.match(zeilen[i])
                if m and m.group(1)[0].isdigit() == geordnet:
                    eintraege.append(m.group(2).strip())
                    i += 1
                elif zeilen[i].strip() and not _blockanfang(zeilen, i):
                    eintraege[-1] += " " + zeilen[i].strip()
                    i += 1
                elif not zeilen[i].strip():
                    nxt = next((k for k in range(i, n) if zeilen[k].strip()), None)
                    m = _LISTE.match(zeilen[nxt]) if nxt is not None else None
                    if m and m.group(1)[0].isdigit() == geordnet:
                        i = nxt
                    else:
                        break
                else:
                    break
            bloecke.append({"art": "liste", "geordnet": geordnet, "eintraege": [_inline(e) for e in eintraege]})
        else:
            absatz = [z.strip()]
            i += 1
            while i < n and zeilen[i].strip() and not _blockanfang(zeilen, i):
                absatz.append(zeilen[i].strip())
                i += 1
            bloecke.append({"art": "absatz", "text": _inline(" ".join(absatz)), "vorspann": False})
    if vorspann:
        for b in bloecke:
            if b["art"] == "absatz":
                b["vorspann"] = True
                break
    return bloecke
