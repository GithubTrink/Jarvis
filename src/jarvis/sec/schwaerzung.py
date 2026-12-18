"""Schwärzung von Geheimnissen in Protokoll, Ausnahmetexten und Nutzlasten (ARCH-021, Auflage A-9).

Registrierte Werte (aus der Geheimnisquelle) und alles, was wie ein Anthropic-Schlüssel aussieht, werden
durch ``MARKE`` ersetzt – bevor Text das Programm verlässt (Protokoll, IPC, Gedächtnis, Prompt).
Erkannt werden auch Werte mit eingefügtem Leerraum/Zeilenumbruch, ihre base64-Formen und lange Präfixe
(ab ``PRAEFIX_MIN`` Zeichen).
"""

from __future__ import annotations

import base64
import logging
import re
import threading
import traceback

MARKE = "[GESCHWÄRZT]"
MIN_LAENGE = 8
PRAEFIX_MIN = 16
_PRAEFIX_OPTIONAL = 48  # so viele Zeichen hinter dem Mindestpräfix werden noch mit erfasst
_LEER = r"(?:\s|\\[nrt])*"  # Leerraum, auch maskiert (wörtliches \n aus repr/JSON)
_MUSTER = re.compile(r"sk-ant-(?:[A-Za-z0-9_-]|[ \t]*(?:\r?\n|\\[nrt])[ \t]*(?=[A-Za-z0-9_-])){10,}")
_FORMATFEHLER = "(Formatfehler)"
_UNBEKANNT = "<nicht darstellbar>"


def _ersatz_text(obj: object) -> str:
    try:
        return repr(obj)
    except Exception:  # noqa: BLE001 - jede Darstellung darf scheitern, das Ergebnis bleibt sicher
        return _UNBEKANNT


def _vollmuster(wert: str) -> re.Pattern[str]:
    # Leerraum im Wert entfällt: die Lücke zwischen den Zeichen erlaubt ihn ohnehin (sonst ReDoS durch Mehrdeutigkeit)
    return re.compile(_LEER.join(re.escape(c) for c in "".join(wert.split())))


def _praefixmuster(wert: str) -> re.Pattern[str] | None:
    zeichen = [re.escape(c) for c in "".join(wert.split())]
    if len(zeichen) <= PRAEFIX_MIN:
        return None
    kern = _LEER.join(zeichen[:PRAEFIX_MIN])
    rest = zeichen[PRAEFIX_MIN:PRAEFIX_MIN + _PRAEFIX_OPTIONAL]
    optional = ""
    for c in reversed(rest):
        optional = f"(?:{_LEER}{c}{optional})?"
    return re.compile(kern + optional)


def _ableitungen(wert: str) -> set[str]:
    roh = wert.encode("utf-8")
    formen = {wert}
    for kodiert in (base64.b64encode(roh), base64.urlsafe_b64encode(roh)):
        text = kodiert.decode("ascii")
        formen.update((text, text.rstrip("=")))
    return {f for f in formen if len(f) >= MIN_LAENGE}


class Schwaerzer:
    def __init__(self) -> None:
        self._werte: set[str] = set()
        self._voll: list[re.Pattern[str]] = []
        self._praefix: list[re.Pattern[str]] = []
        self._sperre = threading.Lock()

    def registriere(self, wert: str) -> None:
        if isinstance(wert, str) and len(wert) >= MIN_LAENGE:
            with self._sperre:
                self._werte.update(_ableitungen(wert))
                werte = sorted(self._werte, key=len, reverse=True)
                self._voll = [_vollmuster(w) for w in werte]
                self._praefix = [p for p in (_praefixmuster(w) for w in werte) if p]

    def schwaerze(self, text: str) -> str:
        with self._sperre:
            muster = self._voll + self._praefix
        for m in muster:
            text = m.sub(MARKE, text)
        return _MUSTER.sub(MARKE, text)

    def schwaerze_daten(self, obj: object, *, unbekannt_als_text: bool = False) -> object:
        def rekursiv(v: object) -> object:
            return self.schwaerze_daten(v, unbekannt_als_text=unbekannt_als_text)

        if isinstance(obj, str):
            return self.schwaerze(obj)
        if isinstance(obj, (bytes, bytearray)):
            text = bytes(obj).decode("utf-8", "surrogateescape")
            roh = self.schwaerze(text).encode("utf-8", "surrogateescape")
            return bytearray(roh) if isinstance(obj, bytearray) else roh
        if isinstance(obj, dict):
            ergebnis: dict[object, object] = {}
            for k, v in obj.items():
                neu = rekursiv(k)
                if neu in ergebnis:  # Kollision nach dem Schwärzen: nichts überschreiben
                    zaehler = 2
                    while (kandidat := f"{neu} ({zaehler})") in ergebnis:
                        zaehler += 1
                    neu = kandidat
                ergebnis[neu] = rekursiv(v)
            return ergebnis
        if isinstance(obj, list):
            return [rekursiv(v) for v in obj]
        if isinstance(obj, tuple):
            return tuple(rekursiv(v) for v in obj)
        if isinstance(obj, (set, frozenset)):
            elemente = [rekursiv(v) for v in obj]
            return frozenset(elemente) if isinstance(obj, frozenset) else set(elemente)
        if unbekannt_als_text and obj is not None and not isinstance(obj, (bool, int, float)):
            return self.schwaerze(_ersatz_text(obj))
        return obj

    def schwaerze_ausnahme(self, exc: BaseException) -> str:
        return self.schwaerze("".join(traceback.format_exception(exc)))


_STANDARD = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message", "asctime", "taskName"}


class ProtokollFilter(logging.Filter):
    """Schwärzt Nachricht, Argumente, Traceback und Zusatzfelder (``extra=``) eines Protokolleintrags.

    Wirft nie: Scheitert die Schwärzung, bleibt nur ein fester Ersatztext (geschlossen ausfallen).
    """

    def __init__(self, schwaerzer: Schwaerzer) -> None:
        super().__init__()
        self._schwaerzer = schwaerzer

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            self._schwaerze(record)
        except Exception:  # noqa: BLE001 - der Filter darf den Aufrufer nie erreichen
            record.msg = f"{MARKE} (Schwärzung fehlgeschlagen)"
            record.args = None
            record.exc_info = None
            record.exc_text = None
            record.stack_info = None
            for name in [n for n in record.__dict__ if n not in _STANDARD]:
                del record.__dict__[name]
        return True

    def _schwaerze(self, record: logging.LogRecord) -> None:
        s = self._schwaerzer
        try:
            text = record.getMessage()
        except Exception:  # noqa: BLE001 - falsche Formatargumente
            text = f"{_ersatz_text(record.msg) if not isinstance(record.msg, str) else record.msg} {_FORMATFEHLER}"
        record.msg = s.schwaerze(text)
        record.args = None
        if record.exc_info:
            record.exc_text = s.schwaerze("".join(traceback.format_exception(*record.exc_info)))
            record.exc_info = None
        elif record.exc_text:
            record.exc_text = s.schwaerze(record.exc_text)
        if record.stack_info:
            record.stack_info = s.schwaerze(record.stack_info)
        for name in [n for n in record.__dict__ if n not in _STANDARD]:
            record.__dict__[name] = s.schwaerze_daten(record.__dict__[name], unbekannt_als_text=True)
