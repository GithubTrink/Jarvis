"""Zustandsobjekt der Anzeige (ARCH-026): Werte für QML aus IPC-Nachrichten, ohne Geschäftslogik.

@implements SWR-UI-002 (Statusleiste), SWR-UI-009 (Banner)
"""

from __future__ import annotations

import time
from collections.abc import Callable

from PySide6.QtCore import Property, QObject, Signal

MAX_BANNER = 5
_SYMBOLFARBE = {
    "zuhoeren": "accent",
    "erkennen": "warn",
    "arbeiten": "warn",
    "sprechen": "speak",
    "mute": "error",
    "startet": "inactive",
}
_PLATZHALTER = "–"


def _betrag(wert: float) -> str:
    text = f"{wert:,.2f}"
    return text.replace(",", "\0").replace(".", ",").replace("\0", ".") + " $"


def _ganzzahl_oder_betrag(wert: float) -> str:
    return f"{wert:,.0f}".replace(",", ".") if float(wert).is_integer() else f"{wert:.2f}".replace(".", ",")


class AnzeigeZustand(QObject):
    geaendert = Signal()

    def __init__(self, jetzt: Callable[[], float] = time.monotonic, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._jetzt = jetzt
        self._verbunden = False
        self._zustand = "startet"
        self._thema: str | None = None
        self._offline = False
        self._modus: dict = {"modus": "kurz", "schritt": None, "schritte_gesamt": None}
        self._kosten: dict | None = None
        self._meldungen: list[dict] = []
        self._v: dict = {}
        self._neu()

    # ── Eingang ─────────────────────────────────────────────────

    def setze_verbunden(self, verbunden: bool) -> None:
        self._verbunden = bool(verbunden)
        self._neu()

    def verarbeite(self, n: dict) -> None:
        typ = n.get("typ")
        if typ == "zustand_voll":
            self._zustand, self._thema, self._offline = n["zustand"], n["thema"], n["offline"]
            self._modus = {"modus": n["modus"], "schritt": None, "schritte_gesamt": None}
            self._kosten = n["kosten"]
        elif typ == "zustand":
            self._zustand, self._thema, self._offline = n["zustand"], n["thema"], n["offline"]
        elif typ == "modus":
            self._modus = {k: n[k] for k in ("modus", "schritt", "schritte_gesamt")}
        elif typ == "kosten":
            self._kosten = n["kosten"]
        elif typ == "meldung":
            self._meldungen.append(
                {
                    "stufe": n["stufe"],
                    "text": n["text"],
                    "ablauf": None if n.get("dauer_s") is None else self._jetzt() + float(n["dauer_s"]),
                }
            )
            del self._meldungen[:-MAX_BANNER]
        else:
            return
        self._neu()

    def tick(self) -> None:
        """Entfernt abgelaufene Banner (von einem Timer der Anwendung bzw. vom Test mit simulierter Uhr gerufen)."""
        jetzt = self._jetzt()
        rest = [m for m in self._meldungen if m["ablauf"] is None or m["ablauf"] > jetzt]
        if len(rest) != len(self._meldungen):
            self._meldungen = rest
            self._neu()

    # ── Ableitung ───────────────────────────────────────────────

    def _zustandstext(self) -> str:
        if not self._verbunden:
            return "Kern nicht verbunden"
        z, thema = self._zustand, self._thema
        gesperrt = bool(self._kosten) and self._kosten["zugang"] == "gesperrt"
        if z == "zuhoeren":
            return "hört zu – nur Befehle" if (self._offline or gesperrt) else "hört zu"
        if z in ("erkennen", "arbeiten"):
            return f"arbeitet: {thema}" if thema else "arbeitet …"
        return {"sprechen": "spricht", "mute": "Mute – sag „Jarvis weiter“", "startet": "startet …"}[z]

    def _modustext(self) -> str:
        if not self._verbunden:
            return _PLATZHALTER
        m = self._modus
        if m["modus"] == "kurz":
            return "kurz"
        if m["modus"] == "gespraech":
            return "Gespräch"
        if m["schritt"] and m["schritte_gesamt"]:
            return f"Schritt {m['schritt']} von {m['schritte_gesamt']}"
        return "Schritt"

    def _neu(self) -> None:
        k = self._kosten if self._verbunden else None
        geschaetzt = bool(k and k["geschaetzt"])
        zusatz = " · GESCHÄTZT" if geschaetzt else ""
        vor = "≈ " if geschaetzt else ""

        def wert(feld: str) -> str:
            return _PLATZHALTER if k is None else vor + _betrag(k[feld])

        modell, modell_farbe = "", "text"
        if k and k["zugang"] == "ausweich":
            modell, modell_farbe = f"{k.get('zugang_name') or 'Ausweich'} (Ausweich)", "warn"
        elif k and k["zugang"] == "gesperrt":
            modell, modell_farbe = "gesperrt", "error"
        budget = _ganzzahl_oder_betrag(k["budget_usd"]) if k else _PLATZHALTER
        symbol = _SYMBOLFARBE[self._zustand] if self._verbunden else "inactive"
        self._v = {
            "zustandText": self._zustandstext(),
            "symbolFarbe": symbol,
            "rahmenFarbe": "error" if (not self._verbunden or self._zustand == "mute") else "line",
            "modusText": self._modustext(),
            "heuteText": wert("heute_usd"),
            "monatText": wert("monat_usd"),
            "restText": wert("rest_usd"),
            "heuteLabel": "HEUTE" + zusatz,
            "monatLabel": "MONAT" + zusatz,
            "restLabel": f"REST VON {budget} $" + zusatz,
            "geschaetzt": geschaetzt,
            "restFarbe": {"warnung": "warn", "gesperrt": "error"}.get(k["warnstufe"], "text") if k else "text",
            "modellText": modell,
            "modellFarbe": modell_farbe,
            "offline": bool(self._verbunden and self._offline),
            "banner": self._banner(),
        }
        self.geaendert.emit()

    def _banner(self) -> list[dict]:
        liste: list[dict] = []
        if not self._verbunden:
            liste.append(
                {"art": "kern", "stufe": "fehler", "text": "Kern nicht verbunden. Neuer Versuch jede Sekunde."}
            )
        if self._offline:
            liste.append(
                {
                    "art": "offline",
                    "stufe": "warnung",
                    "text": "Keine Verbindung zum Sprachmodell. Befehle funktionieren weiter.",
                }
            )
        liste += [{"art": "meldung", "stufe": m["stufe"], "text": m["text"]} for m in self._meldungen]
        return liste

    # ── Eigenschaften für QML ───────────────────────────────────

    zustandText = Property(str, lambda self: self._v["zustandText"], notify=geaendert)
    symbolFarbe = Property(str, lambda self: self._v["symbolFarbe"], notify=geaendert)
    rahmenFarbe = Property(str, lambda self: self._v["rahmenFarbe"], notify=geaendert)
    modusText = Property(str, lambda self: self._v["modusText"], notify=geaendert)
    heuteText = Property(str, lambda self: self._v["heuteText"], notify=geaendert)
    monatText = Property(str, lambda self: self._v["monatText"], notify=geaendert)
    restText = Property(str, lambda self: self._v["restText"], notify=geaendert)
    heuteLabel = Property(str, lambda self: self._v["heuteLabel"], notify=geaendert)
    monatLabel = Property(str, lambda self: self._v["monatLabel"], notify=geaendert)
    restLabel = Property(str, lambda self: self._v["restLabel"], notify=geaendert)
    geschaetzt = Property(bool, lambda self: self._v["geschaetzt"], notify=geaendert)
    restFarbe = Property(str, lambda self: self._v["restFarbe"], notify=geaendert)
    modellText = Property(str, lambda self: self._v["modellText"], notify=geaendert)
    modellFarbe = Property(str, lambda self: self._v["modellFarbe"], notify=geaendert)
    offline = Property(bool, lambda self: self._v["offline"], notify=geaendert)
    banner = Property("QVariantList", lambda self: self._v["banner"], notify=geaendert)
