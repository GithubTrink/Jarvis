"""Eignungstest für freie Modelle (TASK-129, ARCH-053, Konzept §6.4).

Einmal je Modellkennung bekommt das Modell einen **synthetischen** Auftrag (fest im Paket, nichts aus dem Nutzerbestand)
und muss einen gültigen Plan nach Schema liefern. Erst danach darf es im Betrieb Aufträge mit echten Daten sehen.
"""

from __future__ import annotations

import re

SYNTHETISCHER_AUFTRAG: dict = {
    "id": "0000-01-01-01",
    "zusammenfassung": "Beispiel: Es ging um eine Testsicherung per Cronjob, die jede Nacht um 3 Uhr läuft.",
    "merken": ["Beispiel: Die Testsicherung läuft jede Nacht um 3 Uhr."],
}

_THEMA = {"op", "ref", "titel", "oberthema", "tags", "kurz"}
_FAKT = {"op", "thema", "text", "quelle"}


def pruefe_plan(plan: dict | None, auftrag_id: str) -> bool:
    """Gültig: mindestens eine Operation, nur bekannte Operationen und Felder, Texte als Zeichenketten, Quellen und
    Verweise stimmen mit dem Auftrag überein."""
    if not isinstance(plan, dict) or not isinstance(plan.get("operationen"), list) or not plan["operationen"]:
        return False
    refs: set[str] = set()
    anlegen = False
    for op in plan["operationen"]:
        if not isinstance(op, dict):
            return False
        if op.get("op") == "thema_anlegen":
            if set(op) - _THEMA or not all(isinstance(op.get(f), str) and op[f].strip() for f in ("titel", "kurz")):
                return False
            if not isinstance(op.get("tags", []), list) or not all(isinstance(t, str) for t in op.get("tags", [])):
                return False
            if isinstance(op.get("ref"), str):
                refs.add(op["ref"])
            anlegen = True
        elif op.get("op") == "fakt_hinzufuegen":
            if set(op) - _FAKT or not isinstance(op.get("text"), str) or not op["text"].strip():
                return False
            if op.get("quelle") != f"a-{auftrag_id}" or not isinstance(op.get("thema"), str):
                return False
            if not (op["thema"] in refs or re.fullmatch(r"memory_[a-z0-9äöüß_-]+", op["thema"])):
                return False
        else:
            return False
    return anlegen
