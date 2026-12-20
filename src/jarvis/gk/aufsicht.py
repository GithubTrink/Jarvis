"""Prozessaufsicht im Arbeiter selbst (TASK-133, SIC-18, ARCH-007): Priorität, umask, Schlüsseltrennung.

Gilt in beiden Betriebsarten (``start: kern`` und ``extern``), denn der Arbeiter setzt es für sich selbst.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable, Mapping
from typing import Any

log = logging.getLogger("jarvis.gk")

NICE = 19
UMASK = 0o077


def anthropic_namen(umgebung: Mapping[str, str] | None = None) -> list[str]:
    """Namen (nie Werte) aller Variablen mit Präfix ``ANTHROPIC`` – der Arbeiter darf keine haben (SIC-18)."""
    env = os.environ if umgebung is None else umgebung
    return sorted(n for n in env if n.upper().startswith("ANTHROPIC"))


def bereite_prozess_vor(betriebssystem: Any = os, *, melde: Callable[[str], None] = log.warning) -> None:
    """``umask 077``, ``nice 19`` und – soweit das System es erlaubt – ``SCHED_IDLE``.

    Fehler bei der Priorität sind nicht fatal (der Arbeiter läuft dann eben mit normaler Priorität) und werden einmal
    gemeldet.
    """
    betriebssystem.umask(UMASK)
    fehler: list[str] = []
    try:
        betriebssystem.nice(NICE)
    except (OSError, AttributeError) as exc:
        fehler.append(f"nice: {type(exc).__name__}")
    idle = getattr(betriebssystem, "SCHED_IDLE", None)
    if idle is not None and hasattr(betriebssystem, "sched_setscheduler"):
        try:
            betriebssystem.sched_setscheduler(0, idle, betriebssystem.sched_param(0))
        except (OSError, AttributeError) as exc:
            fehler.append(f"SCHED_IDLE: {type(exc).__name__}")
    if fehler:
        melde("Priorität des Arbeiters nicht vollständig gesetzt (" + ", ".join(fehler) + ") – er läuft weiter")
