"""Hilfen für die Anzeige-Tests (TASK-032): Nachrichten, Uhr, Qt-Umgebung ohne echten Desktop."""

from __future__ import annotations

import os

# Nie auf dem echten Desktop: virtuelle Plattform (offscreen) bzw. der von msdp-xvfb.sh gesetzte virtuelle Desktop.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

ZEIT = "2026-12-18T10:00:00+01:00"


def kosten(**ueber) -> dict:
    daten = {
        "heute_usd": 0.42,
        "monat_usd": 18.1,
        "budget_usd": 100,
        "rest_usd": 81.9,
        "warnstufe": "normal",
        "geschaetzt": False,
        "zugang": "haupt",
        "zugang_name": "Claude",
    }
    daten.update(ueber)
    return daten


def nachricht(typ: str, **felder) -> dict:
    return {"v": 1, "typ": typ, "id": 0, "zeit": ZEIT, **felder}


def abbild(**ueber) -> dict:
    daten = {
        "zustand": "zuhoeren",
        "thema": None,
        "modus": "kurz",
        "kosten": kosten(),
        "offline": False,
        "debug": False,
        "langfassung": None,
        "schritte": None,
        "fenster": [],
        "zwischenmeldung": None,
    }
    daten.update(ueber)
    return daten


class Uhr:
    """Simulierte Uhr in Sekunden."""

    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t

    def weiter(self, s: float) -> None:
        self.t += s
