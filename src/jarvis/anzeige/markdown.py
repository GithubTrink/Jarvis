"""Markdown-Aufbereitung der Anzeige: Text aus dem Kern → Blockmodell für QML.

Das Ergebnis enthält nur Klartext in festen Blockarten – kein HTML, keine Links, keine Bilder, keine Ressourcen.
Rohes HTML im Markdown bleibt wörtlicher Text; Link- und Bildziele werden verworfen, nur der sichtbare Text bleibt.
QML zeigt jedes Feld mit ``Text.PlainText`` (nie Rich-/Auto-/Markdown-Text).

Blockarten: ``h`` (stufe 2|3, text), ``absatz`` (text, vorspann), ``liste`` (geordnet, eintraege), ``tabelle``
(kopf, zeilen, bei Kürzung gekuerzt=True), ``code`` (text), ``formel`` (text = LaTeX ohne Begrenzer).
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

from jarvis.anzeige.mathe_inline import inline_formeln

# Eine gemeinsame Grenze je Dokument für alles, woraus QML Elemente („Delegates“) baut: Blöcke + Listeneinträge +
# Tabellenzellen. Sie greift beim Zerlegen, bevor Elemente entstehen; der Überschuss wird mit EINEM
# Hinweis „… gekürzt“ ersetzt (der Hinweisblock zählt mit).
MAX_DELEGATES = 400
MAX_BLOECKE = MAX_DELEGATES
MAX_LISTE = 200  # Einträge je Liste
MAX_SPALTEN = 12  # Tabellen
MAX_ZELLEN = 500  # je Tabelle (Kopf und Zeilen), zusätzlich unter der gemeinsamen Grenze
MAX_ZEICHEN = 5000  # je Textfeld, Rest wird mit „…“ ersetzt
HINWEIS = "… gekürzt"

# Unsichtbare Zeichen, die Text umdeuten oder verbergen: Kategorien Cc (Steuer), Cf (Format: Bidi, Zero-Width, Tags,
# weicher Trennstrich …), Zl/Zp (Zeilen-/Absatztrenner) – außer Zeilenumbruch und Tab – sowie einige Zeichen anderer
# Kategorien ohne sichtbare Gestalt (Kombinations-Verbinder, Hangul-Füller)
_VERBOTEN = frozenset({"Cc", "Cf", "Zl", "Zp"})
_ZUSATZ = frozenset("\u034f\u115f\u1160\u3164\uffa0")
_FENCE = re.compile(r"^\s*(```|~~~)")
_FORMEL = re.compile(r"^\s*(?:\$\$(.+?)\$\$|\\\[(.+?)\\\])\s*$")
_FORMEL_ZAUN = re.compile(r"^\s*(?:\$\$|\\\[)\s*$")
_FORMEL_ENDE = re.compile(r"^\s*(?:\$\$|\\\])\s*$")
_KOPF = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*)$")
_LISTE = re.compile(r"^\s*([-*+]|\d+[.)])\s+(.*)$")
_FETT = re.compile(r"\*\*((?:[^*]|\*(?!\*))+?)\*\*|__((?:[^_]|_(?!_))+?)__")
_KURSIV = re.compile(r"(?<![\w*])\*(?!\s)([^*]+?)(?<!\s)\*(?![\w*])")
_TRENNZEICHEN = frozenset(" \t|:-")
_CODE = re.compile(r"(`[^`]+`)")


_ZEILENWECHSEL = {c: " " for c in (0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029)}


def einzeilig(text: str) -> str:
    """Für einzeilige Felder (Debugtext, Fenstertitel): jeder Zeilenwechsel wird zum Leerzeichen, dann bereinigt."""
    return bereinige(text.translate(_ZEILENWECHSEL)).strip()


@lru_cache(maxsize=4096)
def _erlaubt(zeichen: str) -> bool:
    return zeichen in "\n\t" or (unicodedata.category(zeichen) not in _VERBOTEN and zeichen not in _ZUSATZ)


def bereinige(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return "".join(filter(_erlaubt, text))


def _ohne_ziele(text: str) -> str:
    """Ersetzt ``[t](ziel)`` und ``![t](ziel)`` durch ``t`` in einem Durchlauf (linear; kein Regex mit Rücklauf)."""
    teile: list[str] = []
    i, n = 0, len(text)
    schliesst = klammer = -2  # Lage der nächsten "]" bzw. ")" (-1: es gibt keine mehr)
    while i < n:
        k = text.find("[", i)
        if k < 0:
            break
        if schliesst != -1 and schliesst < k:
            schliesst = text.find("]", k + 1)
        if schliesst == -1:
            break
        ende = schliesst  # "]" nach der öffnenden Klammer
        if text.startswith("(", ende + 1):
            if klammer != -1 and klammer < ende + 2:
                klammer = text.find(")", ende + 2)
            if klammer == -1:
                break
            teile.append(text[i : k - 1 if k > i and text[k - 1] == "!" else k])
            teile.append(text[k + 1 : ende])
            i = klammer + 1
        else:
            teile.append(text[i : k + 1])
            i = k + 1
    teile.append(text[i:])
    return "".join(teile)


def _inline(text: str) -> str:
    """Entfernt Auszeichnungszeichen; Link-/Bildziele fallen weg, Inline-Code bleibt wörtlich."""
    teile = []
    for teil in _CODE.split(text):
        if teil.startswith("`") and teil.endswith("`") and len(teil) > 2:
            teile.append(teil[1:-1])
            continue
        teil = inline_formeln(_ohne_ziele(teil))
        teil = _FETT.sub(lambda m: m.group(1) or m.group(2), teil)
        teile.append(_KURSIV.sub(r"\1", teil))
    return "".join(teile).strip()


def _kuerze(text: str) -> str:
    return text if len(text) <= MAX_ZEICHEN else text[: MAX_ZEICHEN - 1] + "…"


def _zellen(zeile: str, hoechstens: int) -> tuple[list[str], bool]:
    """Zellen einer Tabellenzeile, höchstens ``hoechstens``; der Rest wird nie zerlegt. Zweiter Wert: abgeschnitten."""
    zeile = zeile.strip()
    if zeile.startswith("|"):
        zeile = zeile[1:]
    if zeile.endswith("|"):
        zeile = zeile[:-1]
    teile = zeile.split("|", hoechstens)
    return [_inline(_kuerze(z)) for z in teile[:hoechstens]], len(teile) > hoechstens


def _ohne_schlussrauten(text: str) -> str:
    """Entfernt Leerraum am Ende und eine abschließende Rautenfolge, wenn ein Leerzeichen davor steht."""
    text = text.rstrip()
    j = len(text)
    while j > 0 and text[j - 1] == "#":
        j -= 1
    if j < len(text) and (j == 0 or text[j - 1] in " \t"):
        text = text[:j].rstrip()
    return text


def _ist_trenner(zeile: str) -> bool:
    """Trennzeile einer Tabelle: nur ``|``, ``:``, ``-`` und Leerraum, mindestens ein ``-``."""
    return "-" in zeile and set(zeile) <= _TRENNZEICHEN


def _ist_tabellenanfang(zeilen: list[str], i: int) -> bool:
    return (
        "|" in zeilen[i]
        and i + 1 < len(zeilen)
        and _ist_trenner(zeilen[i + 1])
        and (("|" in zeilen[i + 1]) or len(_zellen(zeilen[i], 2)[0]) == 1)
    )


def _blockanfang(zeilen: list[str], i: int) -> bool:
    z = zeilen[i]
    return bool(_FENCE.match(z) or _KOPF.match(z) or _LISTE.match(z) or _ist_tabellenanfang(zeilen, i))


def bereite_auf(markdown: str, vorspann: bool = True) -> list[dict]:
    """Zerlegt Markdown in Blöcke (höchstens ``MAX_BLOECKE``); ``vorspann`` hebt den ersten Absatz hervor."""
    zeilen = bereinige(markdown).split("\n")
    bloecke: list[dict] = []
    i, n = 0, len(zeilen)
    rest = MAX_DELEGATES - 1  # Platz für den Hinweisblock
    abgeschnitten = False
    while i < n:
        z = zeilen[i]
        if not z.strip():
            i += 1
            continue
        if rest <= 0:
            abgeschnitten = True
            break
        rest -= 1  # dieser Block
        if m := _FORMEL.match(z):
            bloecke.append({"art": "formel", "text": _kuerze(m.group(1) or m.group(2)).strip()})
            i += 1
        elif _FORMEL_ZAUN.match(z):
            i += 1
            teile: list[str] = []
            while i < n and not _FORMEL_ENDE.match(zeilen[i]):
                teile.append(zeilen[i].strip())
                i += 1
            i += 1  # schließender Begrenzer (oder Ende)
            bloecke.append({"art": "formel", "text": _kuerze(" ".join(teile)).strip()})
        elif _FENCE.match(z):
            zaun = _FENCE.match(z).group(1)
            i += 1
            code: list[str] = []
            while i < n and not zeilen[i].strip().startswith(zaun):
                code.append(zeilen[i])
                i += 1
            i += 1  # schließender Zaun (oder Ende)
            bloecke.append({"art": "code", "text": _kuerze("\n".join(code))})
        elif m := _KOPF.match(z):
            text = _inline(_kuerze(_ohne_schlussrauten(m.group(2))))
            bloecke.append({"art": "h", "stufe": 2 if len(m.group(1)) <= 2 else 3, "text": text})
            i += 1
        elif _ist_tabellenanfang(zeilen, i):
            limit = min(MAX_ZELLEN, rest)
            i += 2
            if limit <= 0:
                abgeschnitten = True
                break
            kopf, gekuerzt = _zellen(z, min(MAX_SPALTEN, limit))
            zeilen_max = max(0, limit // len(kopf) - 1)
            daten: list[list[str]] = []
            while i < n and zeilen[i].strip():
                if len(daten) < zeilen_max:
                    zeile = _zellen(zeilen[i], len(kopf))[0]
                    daten.append(zeile + [""] * (len(kopf) - len(zeile)))
                else:
                    gekuerzt = True  # weitere Zeilen werden übersprungen, ohne sie zu zerlegen
                i += 1
            rest -= len(kopf) * (1 + len(daten))
            tabelle = {"art": "tabelle", "kopf": kopf, "zeilen": daten}
            bloecke.append({**tabelle, "gekuerzt": True} if gekuerzt else tabelle)
        elif m := _LISTE.match(z):
            geordnet = m.group(1)[0].isdigit()
            eintraege: list[list[str]] = []
            hoechstens = min(MAX_LISTE, rest)
            if hoechstens <= 0:
                abgeschnitten = True
                break
            ueberspringe = False
            laenge = 0  # Zeichen des aktuellen Eintrags
            while i < n:
                m = _LISTE.match(zeilen[i])
                if m and m.group(1)[0].isdigit() == geordnet:
                    if len(eintraege) < hoechstens:
                        eintraege.append([_kuerze(m.group(2).strip())])
                        laenge = len(eintraege[-1][0])
                        ueberspringe = False
                    else:
                        ueberspringe = abgeschnitten = True  # weitere Einträge werden nicht zerlegt
                    i += 1
                elif zeilen[i].strip() and not _blockanfang(zeilen, i):
                    if not ueberspringe and laenge <= MAX_ZEICHEN:  # mehr wird ohnehin abgeschnitten
                        eintraege[-1].append(zeilen[i].strip())
                        laenge += len(eintraege[-1][-1]) + 1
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
            texte = [_inline(_kuerze(" ".join(e))) for e in eintraege]
            rest -= len(texte)
            bloecke.append({"art": "liste", "geordnet": geordnet, "eintraege": texte})
        else:
            absatz = [z.strip()]
            laenge = len(absatz[0])
            i += 1
            while i < n and zeilen[i].strip() and not _blockanfang(zeilen, i):
                if laenge <= MAX_ZEICHEN:  # mehr wird ohnehin abgeschnitten
                    absatz.append(zeilen[i].strip())
                    laenge += len(absatz[-1]) + 1
                i += 1
            bloecke.append({"art": "absatz", "text": _inline(_kuerze(" ".join(absatz))), "vorspann": False})
    if vorspann:
        for b in bloecke:
            if b["art"] == "absatz":
                b["vorspann"] = True
                break
    if abgeschnitten:
        bloecke.append({"art": "absatz", "text": HINWEIS, "vorspann": False})
    return bloecke
