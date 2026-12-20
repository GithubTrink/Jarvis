"""systemd-Benachrichtigung ohne Zusatzbibliothek (``Type=notify``, ``WatchdogSec``; ARCH-007).

Ohne ``NOTIFY_SOCKET`` (Entwicklung, Tests, Start von Hand) tut alles nichts. Fehler beim Senden werden geschluckt:
die Aufsicht darf den Dialog nie stören.
"""

from __future__ import annotations

import os
import socket
from collections.abc import Mapping

READY = "READY=1"
WATCHDOG = "WATCHDOG=1"
STOPPING = "STOPPING=1"


def melde(text: str, umgebung: Mapping[str, str] | None = None) -> bool:
    """Sendet ``text`` an den systemd-Socket; ``True`` nur, wenn er gesendet wurde."""
    pfad = (os.environ if umgebung is None else umgebung).get("NOTIFY_SOCKET", "")
    if not pfad or pfad[0] not in "/@":
        return False
    ziel = "\0" + pfad[1:] if pfad[0] == "@" else pfad  # abstrakter Socket
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM | socket.SOCK_CLOEXEC) as s:
            s.sendto(text.encode("ascii"), ziel)
    except (OSError, UnicodeEncodeError):
        return False
    return True


def watchdog_intervall_s(umgebung: Mapping[str, str] | None = None) -> float | None:
    """Abstand der ``WATCHDOG=1``-Meldungen (halbe Frist); ``None``, wenn systemd keinen Watchdog verlangt."""
    try:
        usec = int((os.environ if umgebung is None else umgebung).get("WATCHDOG_USEC", ""))
    except ValueError:
        return None
    return usec / 2_000_000 if usec > 0 else None
