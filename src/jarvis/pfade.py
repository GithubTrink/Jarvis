"""Ablageort der Jarvis-Daten: ``~/.jarvis`` (überschreibbar mit ``JARVIS_HOME``).

Darunter: ``modelle/`` (Sprach- und Erkennungsmodelle), ``memory/`` und ``verlauf/`` (Gedächtnis).
Das Debug-Audio liegt seit TASK-139 im Projektordner (``logs/debug/``, nicht versioniert);
überschreibbar mit ``JARVIS_DEBUG_DIR``.
Schlüssel und Konfiguration bleiben getrennt unter ``~/.config/jarvis``.
"""

from __future__ import annotations

import os
from pathlib import Path


def jarvis_home() -> Path:
    return Path(os.environ.get("JARVIS_HOME") or Path.home() / ".jarvis")


def modelle_verzeichnis() -> Path:
    return jarvis_home() / "modelle"


def debug_verzeichnis() -> Path:
    """``logs/debug`` im Projektstamm (neben ``logs/jarvis.log``), überschreibbar mit ``JARVIS_DEBUG_DIR``."""
    vorgabe = os.environ.get("JARVIS_DEBUG_DIR")
    return Path(vorgabe) if vorgabe else Path(__file__).resolve().parents[2] / "logs" / "debug"
