"""Ort des Sockets zwischen Kern und Anzeige (von beiden Seiten genutzt, ohne den Server zu laden)."""

from __future__ import annotations

import os
from pathlib import Path


class IpcFehler(Exception):
    """Der IPC-Server kann nicht gestartet werden."""


def socket_pfad() -> Path:
    basis = os.environ.get("XDG_RUNTIME_DIR")
    if not basis:
        raise IpcFehler("XDG_RUNTIME_DIR ist nicht gesetzt")
    return Path(basis) / "jarvis" / "anzeige.sock"
