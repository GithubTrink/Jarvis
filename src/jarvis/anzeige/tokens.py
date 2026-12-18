"""Design-Tokens für QML (ARCH-027): ``design/tokens.json`` → Karte mit QColor (kein CSS-#RRGGBBAA)."""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtGui import QColor

TOKENS_PFAD = Path(__file__).resolve().parents[3] / "design" / "tokens.json"


def _farbe(eintrag: dict) -> QColor:
    farbe = QColor(eintrag["hex"])
    farbe.setAlphaF(float(eintrag.get("alpha", 1.0)))
    return farbe


def lade_tokens(pfad: Path | None = None) -> dict:
    roh = json.loads((pfad or TOKENS_PFAD).read_text(encoding="utf-8"))
    farben = {name: _farbe(e) for name, e in roh["color"].items() if "hex" in e}
    return {
        "farbe": farben,
        "groesse": roh["size"],
        "schrift": {
            "familie": roh["font"]["family_sans"][0],
            "familie_mono": roh["font"]["family_mono"][0],
            "groesse": roh["font"]["size"],
            "zeilenhoehe": roh["font"]["line_height"],
        },
        "space": roh["space"],
        "border": roh["border"],
        "deckkraft": roh["opacity"],
        "bewegung": roh["motion"],
    }
