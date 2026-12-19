"""``python -m jarvis.gk``: der Gedächtnis-Arbeiter als eigener Prozess (niedrige Priorität, nur Hintergrund).

In TASK-119 arbeitet er nur mit dem Fake-Modell; der freie Modellzugang folgt mit TASK-120.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import signal
import sys
import threading
from pathlib import Path

from jarvis.core.uhr import EchtzeitUhr
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from jarvis.pfade import jarvis_home


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m jarvis.gk", description="Gedächtnis-Arbeiter (Hintergrundprozess)")
    ap.add_argument("--wurzel", type=Path, default=None, help="Datenwurzel (Standard: JARVIS_HOME)")
    ap.add_argument("--einmal", action="store_true", help="einen Durchgang und beenden")
    a = ap.parse_args(argv)
    with contextlib.suppress(OSError):
        os.nice(10)  # nie im Sprechpfad: niedrige Priorität
    arbeiter = Arbeiter(a.wurzel or jarvis_home(), EchtzeitUhr(), fake_planer)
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
