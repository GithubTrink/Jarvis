"""PDF aus Markdown über einen kurzlebigen Hilfsprozess (TASK-127, ARCH-051, E-5 Option P1).

Der Kern lädt kein Qt. Der Hilfsprozess ``jarvis.core.pdf_hilfe`` bekommt den Text über stdin, läuft mit der
Minimalumgebung (``sec/umgebung.py``, keine Schlüssel) und Plattform ``offscreen`` und liefert das PDF über stdout.
Dauert er länger als das Zeitlimit, wird er beendet. Vorher macht ``bereinige_markdown`` den Text ungefährlich:
kein HTML, keine Bilder, keine Verweise (gleiche Haltung wie in der Anzeige).
"""

from __future__ import annotations

import contextlib
import re
import subprocess
import sys
import threading
from collections.abc import Sequence

from jarvis.sec.umgebung import starte_strom

PDF_MAX_BYTES = 50 * 1024 * 1024
_ZAUN = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})")
_CODE = re.compile(r"(?<![`\\])(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.DOTALL)  # nur gleich lange Backtick-Folgen paaren
_BILD = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
_BILD_REF = re.compile(r"!\[([^\]]*)\]\[[^\]]*\]")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_LINK_REF = re.compile(r"\[([^\]]*)\]\[[^\]]*\]")
_REF_DEF = re.compile(r"^[ ]{0,3}\[[^\]]+\]:[ \t]*\S.*$", re.MULTILINE)
_LISTE = re.compile(r"^[ ]{0,3}(?:[-+*]|\d{1,9}[.)])(?:[ \t]|$)")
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
    leer_davor = True  # Anfang oder Leerzeile davor: nur dann kann eine Einrückung Code sein
    in_liste = False
    in_code = False
    for zeile in text.split("\n"):
        treffer = _ZAUN.match(zeile)
        if zaun is None:
            eingerueckt = zeile.startswith(("    ", "\t")) and zeile.strip() != ""
            if eingerueckt and (in_code or (leer_davor and not in_liste)):
                in_code = True  # eingerückter Codeblock (CommonMark): unverändert
                aus.append(zeile)
                continue
            if zeile.strip() == "":
                aus.append(zeile)
                leer_davor = True
                continue  # Leerzeile beendet weder Liste noch Code endgültig; ein Block nach Leerzeile entscheidet neu
            in_code = False
            if _LISTE.match(zeile):
                in_liste = True
            elif not eingerueckt:
                in_liste = False
            leer_davor = False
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
        abgelaufen = threading.Event()
        try:
            kind = starte_strom(  # festes Programm, Minimalumgebung ohne Schlüssel (sec/umgebung.py)
                self._befehl, zusatz_umgebung={"QT_QPA_PLATFORM": "offscreen"}, cwd="/",
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            raise PdfFehler(f"Hilfsprozess nicht startbar: {type(exc).__name__}") from exc
        def ablauf() -> None:
            abgelaufen.set()
            kind.kill()

        timer = threading.Timer(max(0.0, self._zeitlimit), ablauf)
        schreiber = threading.Thread(target=self._schreibe, args=(kind, eingabe), daemon=True)
        grenze = PDF_MAX_BYTES  # zur Laufzeit lesen (Tests setzen sie)
        daten = bytearray()
        zu_gross = False
        try:
            timer.start()
            schreiber.start()
            while True:
                stueck = kind.stdout.read1(65536)  # type: ignore[union-attr]
                if not stueck:
                    break
                daten += stueck
                if len(daten) > grenze:  # Ausgabe wird vor dem Weiterlesen begrenzt, nicht erst danach
                    zu_gross = True
                    break
        finally:
            timer.cancel()
            if kind.poll() is None:
                kind.kill()
            with contextlib.suppress(subprocess.TimeoutExpired):  # SIGKILL wirkt; sonst bleibt nichts zu tun
                kind.wait(timeout=5)
            if kind.stdout:
                kind.stdout.close()
            schreiber.join(timeout=2)
        if zu_gross:
            raise PdfFehler("Ausgabe des Hilfsprozesses über der Grenze")
        if abgelaufen.is_set():
            raise PdfFehler("Zeitlimit des Hilfsprozesses überschritten")
        if kind.returncode != 0 or not daten.startswith(b"%PDF-"):
            raise PdfFehler(f"Hilfsprozess ohne gültiges PDF (Rückgabe {kind.returncode})")
        return bytes(daten)

    @staticmethod
    def _schreibe(kind: subprocess.Popen, eingabe: bytes) -> None:
        """Eingabe in eigenem Thread, damit ein Kind, das erst schreibt, nicht an vollen Puffern hängt."""
        try:
            kind.stdin.write(eingabe)  # type: ignore[union-attr]
            kind.stdin.close()  # type: ignore[union-attr]
        except (OSError, ValueError):
            pass
