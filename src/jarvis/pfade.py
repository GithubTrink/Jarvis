"""Ablageort der Jarvis-Daten: ``~/.jarvis`` (überschreibbar mit ``JARVIS_HOME``).

Darunter: ``modelle/`` (Sprach- und Erkennungsmodelle), ``memory/`` und ``verlauf/`` (Gedächtnis), ``debug/``.
Schlüssel und Konfiguration bleiben getrennt unter ``~/.config/jarvis``.
"""

from __future__ import annotations

import os
from pathlib import Path


def jarvis_home() -> Path:
    return Path(os.environ.get("JARVIS_HOME") or Path.home() / ".jarvis")


def modelle_verzeichnis() -> Path:
    return jarvis_home() / "modelle"
