"""Zustandsobjekt der Anzeige: Werte für QML aus IPC-Nachrichten, ohne Geschäftslogik.

Zeigt Statusleiste, Banner, Langfassung, Schrittansicht, Zusatzfenster, Debugzeile und Scrollen.
"""

from __future__ import annotations

import time
from collections.abc import Callable

from PySide6.QtCore import Property, QObject, Signal, Slot

from jarvis.anzeige.markdown import bereinige, bereite_auf, einzeilig

MAX_BANNER = 5
MAX_FENSTER = 10
_SYMBOLFARBE = {
    "zuhoeren": "accent",
    "erkennen": "warn",
    "arbeiten": "warn",
    "sprechen": "speak",
    "mute": "error",
    "idle": "inactive",
    "startet": "inactive",
}
_PLATZHALTER = "–"
_FENSTERTITEL = {"verlauf": "Verlauf", "hilfe": "Hilfe"}
_SCHRITTSTATUS = {"erledigt": "erledigt", "aktuell": "aktuell", "offen": "offen"}


def _schrittliste(s: dict) -> list[dict]:
    gesamt = len(s["eintraege"])
    liste = []
    for e in s["eintraege"]:
        status = "aktuell" if e["nr"] == s["aktuell"] else ("erledigt" if e["erledigt"] else "offen")
        titel, _, detail = bereinige(e["anzeige"]).partition("\n")
        titel = titel.strip()
        liste.append(
            {
                "nr": e["nr"],
                "titel": titel,
                "detail": " ".join(detail.split()),
                "status": status,
                "beschreibung": f"Schritt {e['nr']} von {gesamt}, {_SCHRITTSTATUS[status]}: {titel}",
            }
        )
    return liste


def _betrag(wert: float) -> str:
    text = f"{wert:,.2f}"
    return text.replace(",", "\0").replace(".", ",").replace("\0", ".") + " $"


def _ganzzahl_oder_betrag(wert: float) -> str:
    return f"{wert:,.0f}".replace(",", ".") if float(wert).is_integer() else f"{wert:.2f}".replace(".", ",")


class AnzeigeZustand(QObject):
    geaendert = Signal()
    inhaltGeaendert = Signal()
    fensterGeaendert = Signal()
    debugGeaendert = Signal()
    scrollen = Signal(str)  # "runter" | "hoch"
    beendenAngefordert = Signal()  # Kreuz am Kernfenster: Jarvis beenden
    fensterGeschlossen = Signal(str, str)  # Fenster-ID, Ursache "maus" | "tastatur"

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
        self._inhalt = "leer"
        self._bloecke: list[dict] = []
        self._schritte: list[dict] = []
        self._fenster: list[dict] = []
        self._debug = False
        self._debug_text: str | None = None
        self._debug_erkenner = ""
        self._debug_zeit = ""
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
            self._uebernimm_abbild(n)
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
        elif typ in ("langfassung", "schritte", "anzeige_leeren"):
            self._setze_inhalt(n)
            return
        elif typ == "debug":
            self._setze_debug(bool(n["an"]))
            return
        elif typ == "debug_text":
            if self._debug:
                self._debug_text, self._debug_erkenner = einzeilig(n["text"]), n["erkenner"]
                self._debug_zeit = str(n["zeit"])[11:19]
                self.debugGeaendert.emit()
            return
        elif typ in ("fenster_oeffnen", "fenster_schliessen"):
            self._setze_fenster(n)
            return
        elif typ == "scrollen":
            self.scrollen.emit(n["richtung"])
            return
        else:
            return
        self._neu()

    @Slot()
    def beenden(self) -> None:
        """Kreuz am Kernfenster: Jarvis und Anzeige beenden."""
        self.beendenAngefordert.emit()

    @Slot()
    def schliesseInhalt(self) -> None:
        """Kreuz oder Esc am Inhaltsfenster: Langfassung bzw. Schrittansicht lokal wegräumen (bis zur nächsten)."""
        if self._inhalt != "leer":
            self._inhalt, self._bloecke, self._schritte = "leer", [], []
            self.inhaltGeaendert.emit()

    @Slot(str, str)
    def schliesseFenster(self, fenster_id: str, ursache: str) -> None:
        """Maus (×) bzw. Esc an einem Zusatzfenster: lokal schließen und dem Kern melden (``fenster_geschlossen``)."""
        if any(f["id"] == fenster_id for f in self._fenster):
            self._fenster = [f for f in self._fenster if f["id"] != fenster_id]
            self.fensterGeaendert.emit()
            self.fensterGeschlossen.emit(fenster_id, ursache)

    # ── Inhalte ─────────────────────────────────────────────────

    def _uebernimm_abbild(self, n: dict) -> None:
        self._debug = bool(n["debug"])
        self._debug_text, self._debug_erkenner, self._debug_zeit = None, "", ""
        if n["langfassung"] is not None:
            self._bloecke, self._schritte, self._inhalt = bereite_auf(n["langfassung"]), [], "langfassung"
        elif n["schritte"] is not None:
            self._bloecke, self._schritte, self._inhalt = [], _schrittliste(n["schritte"]), "schritte"
        else:
            self._bloecke, self._schritte, self._inhalt = [], [], "leer"
        bekannt = {f["id"]: f for f in self._fenster}
        self._fenster = [
            bekannt.get(f["fenster_id"])
            or self._fenster_eintrag(f["fenster_id"], f["art"], _FENSTERTITEL.get(f["art"], ""), "")
            for f in n["fenster"]
        ]
        self.inhaltGeaendert.emit()
        self.fensterGeaendert.emit()
        self.debugGeaendert.emit()

    def _setze_inhalt(self, n: dict) -> None:
        typ = n["typ"]
        if typ == "langfassung":
            self._bloecke, self._schritte, self._inhalt = bereite_auf(n["markdown"]), [], "langfassung"
        elif typ == "schritte":
            self._bloecke, self._schritte, self._inhalt = [], _schrittliste(n["schritte"]), "schritte"
        else:
            self._bloecke, self._schritte, self._inhalt = [], [], "leer"
        self.inhaltGeaendert.emit()

    @staticmethod
    def _fenster_eintrag(fenster_id: str, art: str, titel: str, markdown: str) -> dict:
        return {
            "id": fenster_id,
            "art": art,
            "titel": einzeilig(titel),
            "kopf": art.upper(),
            "bloecke": bereite_auf(markdown, vorspann=False),
        }

    def _setze_fenster(self, n: dict) -> None:
        if n["typ"] == "fenster_oeffnen":
            eintrag = self._fenster_eintrag(n["fenster_id"], n["art"], n["titel"], n["markdown"])
            self._fenster = [f for f in self._fenster if f["id"] != eintrag["id"]] + [eintrag]
            del self._fenster[:-MAX_FENSTER]
        elif n["fenster_id"] == "@oberstes":
            self._fenster = self._fenster[:-1]
        else:
            self._fenster = [f for f in self._fenster if f["id"] != n["fenster_id"]]
        self.fensterGeaendert.emit()

    def _setze_debug(self, an: bool) -> None:
        self._debug = an
        if not an:
            self._debug_text, self._debug_erkenner, self._debug_zeit = None, "", ""
        self.debugGeaendert.emit()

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
        return {"sprechen": "spricht", "mute": "Mute – sag „Jarvis weiter“",
                "idle": "Idle – sag „Jarvis weiter“", "startet": "startet …"}[z]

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
            return _PLATZHALTER if k is None or k[feld] is None else vor + _betrag(k[feld])

        modell, modell_farbe = "", "text"
        if k and k["zugang"] == "ausweich":
            modell, modell_farbe = f"{k.get('zugang_name') or 'Ausweich'} (Ausweich)", "warn"
        elif k and k["zugang"] == "gesperrt":
            modell, modell_farbe = "gesperrt", "error"
        budget = _ganzzahl_oder_betrag(k["budget_usd"]) if k and k["budget_usd"] is not None else None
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
            "restLabel": ("REST (KEIN LIMIT)" if budget is None else f"REST VON {budget} $") + zusatz,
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
    inhaltArt = Property(str, lambda self: self._inhalt, notify=inhaltGeaendert)
    bloecke = Property("QVariantList", lambda self: self._bloecke, notify=inhaltGeaendert)
    schrittListe = Property("QVariantList", lambda self: self._schritte, notify=inhaltGeaendert)
    fenster = Property("QVariantList", lambda self: self._fenster, notify=fensterGeaendert)
    debugSichtbar = Property(bool, lambda self: self._debug, notify=debugGeaendert)
    debugText = Property(
        str, lambda self: "„" + (self._debug_text if self._debug_text else _PLATZHALTER) + "“", notify=debugGeaendert
    )
    debugErkenner = Property(str, lambda self: self._debug_erkenner, notify=debugGeaendert)
    debugZeit = Property(str, lambda self: self._debug_zeit, notify=debugGeaendert)
