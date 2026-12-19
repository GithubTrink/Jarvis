"""``python -m jarvis.gk``: der Gedächtnis-Arbeiter als eigener Prozess (niedrige Priorität, nur Hintergrund).

Mit ``aktiv: false`` (Vorgabe) arbeitet er mit dem Fake-Planer (TASK-119). Mit ``aktiv: true`` plant er über den freien
Modellzugang (TASK-120); den Schlüssel liest nur dieser Prozess aus seiner eigenen Datei. Fehlt er, meldet der Arbeiter
„kein Modell“ und der Kern arbeitet nach dem bisherigen Verfahren.
"""

from __future__ import annotations

import argparse
import contextlib
import logging
import os
import signal
import sys
import threading
from pathlib import Path

from jarvis.config.laden import lade
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.uhr import EchtzeitUhr
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from jarvis.gk.datenklassen import Freigabe
from jarvis.gk.zugang import planer_aus_konfiguration
from jarvis.pfade import jarvis_home
from jarvis.sec.schwaerzung import ProtokollFilter, Schwaerzer


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m jarvis.gk", description="Gedächtnis-Arbeiter (Hintergrundprozess)")
    ap.add_argument("--wurzel", type=Path, default=None, help="Datenwurzel (Standard: JARVIS_HOME)")
    ap.add_argument("--einmal", action="store_true", help="einen Durchgang und beenden")
    a = ap.parse_args(argv)
    with contextlib.suppress(OSError):
        os.nice(10)  # nie im Sprechpfad: niedrige Priorität
    wurzel = a.wurzel or jarvis_home()
    uhr = EchtzeitUhr()
    konf = lade().gedaechtnis_ki
    schwaerzer = Schwaerzer()
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    for handler in logging.getLogger().handlers:
        handler.addFilter(ProtokollFilter(schwaerzer))  # Schlüssel und Schlüsselform nie im Protokoll
    hinweise = Auftragsordner(wurzel / "gk", uhr).hinweis_schreiben  # Meldungen an die Anzeige, über den Kern
    planer = (planer_aus_konfiguration(konf, wurzel, uhr, schwaerzer, melde=hinweise) if konf.aktiv
              else fake_planer)
    arbeiter = Arbeiter(wurzel, uhr, planer, modell="frei" if konf.aktiv else "fake", schwaerzer=schwaerzer,
                        freigabe=Freigabe(konf.datenklassen), schwelle=konf.gruppen_schwelle)
    if a.einmal:
        arbeiter.lauf_einmal()
        return 0
    stopp = threading.Event()
    for signal_nr in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signal_nr, lambda *_: stopp.set())
    arbeiter.schleife(stopp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
