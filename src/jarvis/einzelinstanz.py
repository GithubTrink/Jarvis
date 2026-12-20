"""Nur eine Jarvis-Instanz: eine ältere Instanz wird beendet, damit der Start sauber ist.

Die Prozessnummer steht in einer Datei unter ``XDG_RUNTIME_DIR``. Beendet wird nur ein Prozess, dessen Kommandozeile
wirklich ``jarvis`` enthält (Schutz vor wiederverwendeten Nummern); erst SIGTERM, nach der Frist SIGKILL.
"""

from __future__ import annotations

import atexit
import contextlib
import os
import signal
import time
from collections.abc import Callable, Mapping
from pathlib import Path


class DienstLaeuft(Exception):
    """Ein Handstart trifft auf den Dienst (systemd): der Dienst wird nicht beendet, sonst starte ihn systemd neu und
    beende den Handstart, bis das Startlimit greift (F-03)."""


def pid_datei(umgebung: Mapping[str, str] | None = None) -> Path:
    umgebung = os.environ if umgebung is None else umgebung
    basis = umgebung.get("XDG_RUNTIME_DIR")
    return Path(basis) / "jarvis.pid" if basis else Path(f"/tmp/jarvis-{os.getuid()}.pid")


def _lies_sperre(datei: Path) -> tuple[int, bool]:
    """(PID, vom Dienst) aus der Sperrdatei: Zeile 1 die PID, Zeile 2 ``dienst`` (nur vom systemd-Dienst gesetzt)."""
    zeilen = datei.read_text(encoding="ascii").splitlines()
    return int(zeilen[0].strip()), len(zeilen) > 1 and zeilen[1].strip() == "dienst"


def _ist_jarvis(pid: int) -> bool:
    try:
        roh = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return False
    teile = roh.decode("utf-8", "replace").split("\0")
    return any(a == "-m" and n == "jarvis" for a, n in zip(teile, teile[1:], strict=False))


def _lebt(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def uebernehme(datei: Path, *, eigene_pid: int | None = None, frist_s: float = 5.0,
               melde: Callable[[str], None] = lambda _t: None,
               ist_jarvis: Callable[[int], bool] = _ist_jarvis,
               umgebung: Mapping[str, str] | None = None) -> None:
    """Beendet eine ältere Instanz, trägt die eigene Nummer ein und löscht sie beim Beenden wieder.

    Der systemd-Dienst (``NOTIFY_SOCKET``, von systemd bei Type=notify gesetzt) trägt zusätzlich die Marke ``dienst``
    ein. Ein Handstart ohne diese Umgebung beendet einen laufenden Dienst nicht, sondern wirft ``DienstLaeuft``."""
    eigene = os.getpid() if eigene_pid is None else eigene_pid
    umgebung = os.environ if umgebung is None else umgebung
    ist_dienst = bool(umgebung.get("NOTIFY_SOCKET"))
    with contextlib.suppress(OSError, ValueError):
        alt, alt_dienst = _lies_sperre(datei)
        if alt != eigene and _lebt(alt) and ist_jarvis(alt):
            if alt_dienst and not ist_dienst:
                raise DienstLaeuft(f"Der Jarvis-Dienst läuft (PID {alt}); ein Handstart würde ihn beenden und systemd "
                                   "startete ihn neu. Erst anhalten: systemctl --user stop jarvis-kern.service")
            melde(f"Eine ältere Jarvis-Instanz (PID {alt}) läuft noch – sie wird beendet.")
            os.kill(alt, signal.SIGTERM)
            ende = time.monotonic() + frist_s
            while _lebt(alt) and time.monotonic() < ende:
                time.sleep(0.1)
            if _lebt(alt):
                os.kill(alt, signal.SIGKILL)
                time.sleep(0.2)
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(f"{eigene}\ndienst\n" if ist_dienst else f"{eigene}\n", encoding="ascii")

    def aufraeumen() -> None:
        with contextlib.suppress(OSError, ValueError):
            if _lies_sperre(datei)[0] == eigene:
                datei.unlink()

    atexit.register(aufraeumen)
