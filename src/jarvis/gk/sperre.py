"""Sperren des freien Zugangs (TASK-146, SEC-F-19).

* ``Instanzsperre``: höchstens ein Arbeiter je Ordner (``arbeiter.lock``, ``flock`` ohne Warten). Die Sperre endet mit
  dem Prozess; eine liegengebliebene Datei sperrt nie.
* ``ablage_sperre``: kurze, blockierende Sperre um das Lesen-Ändern-Schreiben einer Ablagedatei (``<datei>.lock``).
  Nach ``WARTE_MAX_S`` läuft die Änderung ohne Sperre weiter (lieber ein seltener Verlust eines Zählschritts als ein
  hängender Arbeiter).
"""

from __future__ import annotations

import contextlib
import fcntl
import logging
import os
import time
from collections.abc import Iterator
from pathlib import Path

log = logging.getLogger(__name__)

WARTE_MAX_S = 10.0


def _oeffne(pfad: Path) -> int:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    return os.open(pfad, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)


class Instanzsperre:
    def __init__(self, ordner: Path) -> None:
        self._pfad = Path(ordner) / "arbeiter.lock"
        self._fd: int | None = None

    def halte(self) -> bool:
        """``True``, wenn diese Instanz die Sperre hält (jetzt oder schon); ``False``, wenn eine andere sie hat."""
        if self._fd is not None:
            return True
        try:
            fd = _oeffne(self._pfad)
        except OSError:
            log.warning("Instanzsperre nicht anlegbar: %s", self._pfad)
            return False
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        self._fd = fd
        return True

    def gib_frei(self) -> None:
        if self._fd is not None:
            with contextlib.suppress(OSError):
                fcntl.flock(self._fd, fcntl.LOCK_UN)
            with contextlib.suppress(OSError):
                os.close(self._fd)
            self._fd = None


@contextlib.contextmanager
def ablage_sperre(datei: Path, warte_max_s: float = WARTE_MAX_S) -> Iterator[None]:
    """Sperrt ``<datei>.lock`` blockierend (höchstens ``warte_max_s``)."""
    datei = Path(datei)
    try:
        fd = _oeffne(datei.with_name(datei.name + ".lock"))
    except OSError:
        log.warning("Ablagesperre nicht anlegbar für %s", datei.name)
        yield
        return
    gehalten = False
    try:
        ende = time.monotonic() + warte_max_s
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                gehalten = True
                break
            except OSError:
                if time.monotonic() >= ende:
                    log.warning("Ablagesperre für %s nicht erhalten, mache ohne weiter", datei.name)
                    break
                time.sleep(0.01)
        yield
    finally:
        if gehalten:
            with contextlib.suppress(OSError):
                fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
