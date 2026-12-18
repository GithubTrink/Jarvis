"""Kein Weg vorbei an der Schwärzung (Auflage A-9): Absturz-Hooks, alle Handler, asyncio.

``installiere`` leitet ``sys.excepthook``, ``threading.excepthook`` und die asyncio-Fehlerbehandlung über
die Schwärzung und hängt den ``ProtokollFilter`` an jeden vorhandenen und jeden später erzeugten
``logging.Handler`` (auch Root, ``logging.lastResort`` und Handler von Bibliotheken wie dem SDK).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import sys
import threading
import traceback
import warnings
from types import TracebackType

from jarvis.sec.schwaerzung import MARKE, ProtokollFilter, Schwaerzer

_FEHLER = f"{MARKE} (Fehlerausgabe wegen fehlgeschlagener Schwärzung unterdrückt)\n"


def _ersatz(obj: object) -> str:
    try:
        return repr(obj)
    except Exception:  # noqa: BLE001
        return "<nicht darstellbar>"


class Absicherung:
    def __init__(self, schwaerzer: Schwaerzer) -> None:
        self._schwaerzer = schwaerzer
        self._filter = ProtokollFilter(schwaerzer)
        self._alt: tuple | None = None
        self._warnung_alt = None

    # -- Ausgabe ohne Ausnahme zum Aufrufer ---------------------------------------------------------------------
    def _schreibe(self, kopf: str, typ, wert, tb: TracebackType | None) -> None:
        try:
            text = self._schwaerzer.schwaerze(kopf + "".join(traceback.format_exception(typ, wert, tb)))
        except Exception:  # noqa: BLE001 - geschlossen ausfallen
            text = _FEHLER
        try:
            sys.stderr.write(text)
            sys.stderr.flush()
        except Exception:  # noqa: BLE001, S110 - stderr kann geschlossen sein
            pass

    def _excepthook(self, typ, wert, tb) -> None:
        self._schreibe("", typ, wert, tb)

    def _thread_hook(self, args) -> None:
        if args.exc_type is SystemExit:
            return
        name = args.thread.name if args.thread is not None else "<unbekannt>"
        self._schreibe(f"Exception in thread {name}:\n", args.exc_type, args.exc_value, args.exc_traceback)

    def _unraisable_hook(self, args) -> None:
        kopf = f"{args.err_msg or 'Exception ignored in'}: {_ersatz(args.object)}\n"
        self._schreibe(kopf, args.exc_type, args.exc_value, args.exc_traceback)

    def _warnung(self, message, category, filename, lineno, file=None, line=None) -> None:
        # logging.captureWarnings würde Warnungen an einen NullHandler verlieren; hier bleiben sie sichtbar
        try:
            text = self._schwaerzer.schwaerze(warnings.formatwarning(message, category, filename, lineno, line))
        except Exception:  # noqa: BLE001 - geschlossen ausfallen
            text = _FEHLER
        with contextlib.suppress(Exception):
            (file or sys.stderr).write(text)

    def asyncio_handler(self, loop: asyncio.AbstractEventLoop, context: dict) -> None:
        try:
            sicher = self._schwaerzer.schwaerze_daten(dict(context), unbekannt_als_text=True)
            ausnahme = context.get("exception")
            if isinstance(ausnahme, BaseException):
                sicher["exception"] = self._schwaerzer.schwaerze_ausnahme(ausnahme)
            logging.getLogger("asyncio").error("Unbehandelter asyncio-Fehler: %s", sicher)
        except Exception:  # noqa: BLE001 - geschlossen ausfallen
            logging.getLogger("asyncio").error(_FEHLER)

    def behandle_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        loop.set_exception_handler(self.asyncio_handler)

    # -- Handler -----------------------------------------------------------------------------------------------
    def _rueste(self, handler: logging.Handler) -> None:
        if self._filter not in handler.filters:
            handler.addFilter(self._filter)

    def _alle_handler(self):
        loggers = [logging.getLogger()] + [
            lg for lg in logging.Logger.manager.loggerDict.values() if isinstance(lg, logging.Logger)
        ]
        for lg in loggers:
            yield from lg.handlers
        if logging.lastResort is not None:
            yield logging.lastResort

    def installiere(self) -> Absicherung:
        if self._alt is not None:
            return self
        original_init = logging.Handler.__init__
        absicherung = self

        def init(handler, *args, **kwargs):
            original_init(handler, *args, **kwargs)
            absicherung._rueste(handler)

        self._alt = (sys.excepthook, threading.excepthook, original_init, sys.unraisablehook)
        self._warnung_alt = warnings.showwarning
        for handler in self._alle_handler():
            self._rueste(handler)
        logging.Handler.__init__ = init  # type: ignore[method-assign]
        sys.excepthook = self._excepthook
        threading.excepthook = self._thread_hook
        sys.unraisablehook = self._unraisable_hook
        warnings.showwarning = self._warnung
        return self

    def rueckgaengig(self) -> None:
        if self._alt is None:
            return
        sys.excepthook, threading.excepthook, logging.Handler.__init__, sys.unraisablehook = self._alt  # type: ignore[method-assign]
        warnings.showwarning = self._warnung_alt
        self._alt = None
        for handler in self._alle_handler():
            if self._filter in handler.filters:
                handler.removeFilter(self._filter)


_aktiv: dict[int, Absicherung] = {}


def installiere(schwaerzer: Schwaerzer) -> Absicherung:
    """Idempotent je Schwärzer: ein zweiter Aufruf liefert dieselbe Installation."""
    vorhanden = _aktiv.get(id(schwaerzer))
    if vorhanden is not None and vorhanden._alt is not None:
        return vorhanden
    neu = Absicherung(schwaerzer).installiere()
    _aktiv[id(schwaerzer)] = neu
    return neu
