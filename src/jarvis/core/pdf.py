"""PDF aus Markdown über einen kurzlebigen Hilfsprozess (TASK-127, ARCH-051, E-5 Option P1).

Der Kern lädt kein Qt. Der Hilfsprozess ``jarvis.core.pdf_hilfe`` bekommt den Text über stdin, läuft mit der
Minimalumgebung (``sec/umgebung.py``, keine Schlüssel) und Plattform ``offscreen`` und liefert das PDF über stdout.
Dauert er länger als das Zeitlimit, wird er beendet. Vorher macht ``bereinige_markdown`` den Text ungefährlich:
kein HTML, keine Bilder, keine Verweise (gleiche Haltung wie in der Anzeige).
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Sequence

from jarvis.sec.umgebung import starte

PDF_MAX_BYTES = 50 * 1024 * 1024
_ZAUN = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})")
_CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.DOTALL)  # nur gleich lange Backtick-Folgen paaren
_BILD = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_BILD_REF = re.compile(r"!\[([^\]]*)\]\[[^\]]*\]")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_LINK_REF = re.compile(r"\[([^\]]*)\]\[[^\]]*\]")
_REF_DEF = re.compile(r"^[ ]{0,3}\[[^\]]+\]:[ \t]*\S.*$", re.MULTILINE)
_AUTOLINK = re.compile(r"<(?:https?|ftp|mailto|file):[^>\s]*>", re.IGNORECASE)


class PdfFehler(Exception):
    """Das PDF konnte nicht erzeugt werden; es gibt nichts, was gespeichert werden könnte."""


def _ausserhalb_code(zeile: str) -> str:
    """Entfernt Bilder, Verweise und HTML aus einer Zeile; Codeabschnitte (``…``) bleiben unberührt."""
    teile: list[str] = []
    pos = 0
    for treffer in _CODE.finditer(zeile):
        teile.append(_ohne_aktives(zeile[pos:treffer.start()]))
        teile.append(treffer.group(0))
        pos = treffer.end()
    teile.append(_ohne_aktives(zeile[pos:]))
    return "".join(teile)


def _ohne_aktives(text: str) -> str:
    text = _AUTOLINK.sub(lambda t: t.group(0)[1:-1].split(":", 1)[-1], text)
    text = _BILD.sub(r"\1", text)
    text = _BILD_REF.sub(r"\1", text)
    text = _LINK.sub(r"\1", text)
    text = _LINK_REF.sub(r"\1", text)
    return text.replace("<", "&lt;")  # Qt würde rohes HTML sonst auswerten


def bereinige_markdown(markdown: str) -> str:
    """Macht Markdown ohne aktive Inhalte: kein HTML, keine Bilder, keine Verweise (Zielangaben fallen weg)."""
    text = _REF_DEF.sub("", str(markdown).replace("\r\n", "\n").replace("\r", "\n"))
    aus: list[str] = []
    zaun: str | None = None
    for zeile in text.split("\n"):
        treffer = _ZAUN.match(zeile)
        if zaun is None:
            if treffer:
                zaun = treffer.group(1)[0]
                aus.append(zeile)
            else:
                aus.append(_ausserhalb_code(zeile))
        else:
            if treffer and treffer.group(1)[0] == zaun:
                zaun = None
            aus.append(zeile)
    return "\n".join(aus)


class PdfErzeuger:
    """Ruft den Hilfsprozess auf. ``befehl`` ist für Tests austauschbar (Fake-Hilfsprozess)."""

    def __init__(self, zeitlimit_s: float = 30.0, befehl: Sequence[str] | None = None) -> None:
        self._zeitlimit = float(zeitlimit_s)
        self._befehl = list(befehl) if befehl is not None else [sys.executable, "-I", "-m", "jarvis.core.pdf_hilfe"]

    def __call__(self, markdown: str) -> bytes:
        eingabe = bereinige_markdown(markdown).encode("utf-8")
        try:
            lauf = starte(  # Minimalumgebung ohne Schlüssel (sec/umgebung.py); festes Programm
                self._befehl, zusatz_umgebung={"QT_QPA_PLATFORM": "offscreen"}, input=eingabe,
                capture_output=True, timeout=self._zeitlimit, check=False, cwd="/",
            )
        except subprocess.TimeoutExpired as exc:  # run() beendet das Kind selbst (kill) und wartet
            raise PdfFehler("Zeitlimit des Hilfsprozesses überschritten") from exc
        except OSError as exc:
            raise PdfFehler(f"Hilfsprozess nicht startbar: {type(exc).__name__}") from exc
        daten = lauf.stdout
        if lauf.returncode != 0 or not daten.startswith(b"%PDF-") or len(daten) > PDF_MAX_BYTES:
            raise PdfFehler(f"Hilfsprozess ohne gültiges PDF (Rückgabe {lauf.returncode})")
        return daten
