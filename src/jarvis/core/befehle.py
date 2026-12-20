"""Befehlserkennung und Befehle ohne Modell (… -011 Kernseite).

Der erkannte Text einer Äußerung wird normalisiert und gegen die Wendungen aus ``befehle.yaml`` abgeglichen –
ganz, nicht als Teilstück: „Stopp“ allein oder „Wann muss ich stoppen?“ sind kein Befehl. „weiter“, „zurück“
(Schritt), „nochmal“, „Schritt n“, „fertig“ und „beenden“ gelten nur im Schrittmodus. ``stopp`` und ``mute`` wirken
auf den Dialogzustand und führt ``Dialog`` selbst aus; alle anderen Befehle führt ``Befehlssatz.fuehre_aus`` aus und
gibt zurück, was gesprochen werden soll. Es gibt keinen Befehl zum Beenden des Prozesses.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from jarvis.config.schema import Befehle
from jarvis.core.antwortmodus import ZURUFE, Antwortmodus
from jarvis.core.ports import Sprecher
from jarvis.core.text import kanonisch, normalisiere
from jarvis.core.uhr import EchtzeitUhr, Uhr, Zeitgeber

NUR_SCHRITTE = frozenset({"schritt_weiter", "schritt_nr", "schritt_fertig"})
ZAHLWOERTER = {"eins": 1, "ein": 1, "zwei": 2, "drei": 3, "vier": 4, "fuenf": 5, "fünf": 5, "sechs": 6,
               "sieben": 7, "acht": 8, "neun": 9, "zehn": 10}
HILFE_ID = "hilfe"
DEBUG_MAX_S = 24 * 3600  # Debug schaltet sich nach höchstens 24 h selbst ab
MAX_LANGFASSUNGEN = 10
BESCHREIBUNG = {
    "stopp": "Ausgabe und laufende Anfrage abbrechen",
    "mute": "Jarvis hört nicht mehr zu",
    "weiter": "im Mute: Jarvis hört wieder zu",
    "wiederholen": "letzte Antwort noch einmal sprechen",
    "lauter": "Ausgabe lauter",
    "leiser": "Ausgabe leiser",
    "zurueck": "vorheriger Schritt, sonst vorheriges Fenster bzw. vorherige Anzeige",
    "anzeige_schliessen": "oberstes Zusatzfenster schließen, sonst Anzeige leeren",
    "debug_an": "Debugmodus an",
    "debug_aus": "Debugmodus aus",
    "hilfe": "diese Liste",
    "kuerzer": "kurze Antworten",
    "ausfuehrlicher": "ausführliche Antworten",
    "schritt_fuer_schritt": "Anleitungen Schritt für Schritt",
    "schritt_weiter": "nächster Schritt (nur bei Schritt für Schritt)",
    "schritt_nr": "„Schritt 3“: zu diesem Schritt (nur bei Schritt für Schritt)",
    "schritt_fertig": "Schrittfolge verlassen (nur bei Schritt für Schritt)",
    "scroll_runter": "Anzeige eine Seite nach unten",
    "scroll_hoch": "Anzeige eine Seite nach oben",
    "gedaechtnis_zuruecknehmen": "den jüngsten Lauf der Gedächtnis-KI zurücknehmen",
}


@dataclass(frozen=True)
class Treffer:
    name: str
    nr: int | None = None  # nur bei ``schritt_nr``


@dataclass(frozen=True)
class Wirkung:
    """Was der Dialog nach einem Befehl sprechen soll (der Rest ging schon als Nachricht an die Anzeige)."""

    sprechen: tuple[str, ...] = ()


class Befehlssatz:
    """Erkennung (``erkenne``, ``verwirft``) und Ausführung (``fuehre_aus``) der Befehle ohne Modell."""

    def __init__(self, konf: Befehle, antwortmodus: Antwortmodus, sprecher: Sprecher,
                 anzeige: Callable[[dict], object], uhr: Uhr | None = None,
                 gedaechtnis_zuruecknehmen: Callable[[], str] | None = None) -> None:
        self._uhr = uhr or EchtzeitUhr()
        self._debug_zeitgeber: Zeitgeber | None = None
        self._konf = konf
        self._modus = antwortmodus
        self._sprecher = sprecher
        self._anzeige = anzeige
        self.gedaechtnis_zuruecknehmen = gedaechtnis_zuruecknehmen  # TASK-130: vom Kern gesetzt, kein Modellaufruf
        self._wendungen: dict[tuple[str, ...], str] = {}
        for name, befehl in konf.befehle.items():
            for wendung in befehl.woerter:
                self._wendungen.setdefault(tuple(normalisiere(wendung)), name)
        self._verwerfen = {tuple(normalisiere(w)) for w in konf.verwerfen}
        self.debug = False
        self._fenster: list[str] = []
        self._langfassungen: deque[tuple[str, str]] = deque(maxlen=MAX_LANGFASSUNGEN)

    @property
    def schrittmodus(self) -> bool:
        return self._modus.schritt is not None

    # ── Erkennung ───────────────────────────────────────────────

    def erkenne(self, text: str) -> Treffer | None:
        woerter = tuple(kanonisch(normalisiere(text)))
        if not woerter:
            return None
        name = self._wendungen.get(woerter)
        if name == "schritt_nr":
            name = None  # nur mit Nummer („Schritt 3“), siehe unten
        if name is not None:
            return None if name in NUR_SCHRITTE and not self.schrittmodus else Treffer(name)
        if self.schrittmodus and len(woerter) == 2 and (kopf := self._wendungen.get((woerter[0],))) == "schritt_nr":
            nr = int(woerter[1]) if woerter[1].isdigit() and len(woerter[1]) <= 3 else ZAHLWOERTER.get(woerter[1])
            return None if nr is None else Treffer(kopf, nr)
        return None

    def tags_fuer(self, name: str) -> list[str]:
        """Feste Tags eines Befehls aus der Konfiguration; ohne Eintrag ``befehl/<name>`` (Konzept §8.1)."""
        befehl = self._konf.befehle.get(name)
        if befehl is not None and befehl.tags:
            return list(befehl.tags)
        return ["befehl/" + name.replace("_", "-")]

    def verwirft(self, text: str) -> bool:
        """Kurze Äußerung aus der konfigurierbaren Liste („Stopp“ „Halt“ „Moment“)."""
        return tuple(normalisiere(text)) in self._verwerfen

    def letzte_langfassung(self) -> str | None:
        """Markdown der zuletzt gezeigten Langfassung (für die Dateiausgabe)."""
        return self._langfassungen[-1][1] if self._langfassungen else None

    def vergiss_langfassungen(self) -> None:
        """SEC-F-52: nach „Verlauf löschen“ keine Langfassung mehr abrufbar."""
        self._langfassungen.clear()

    def melde(self, text: str) -> None:
        """Kurze Meldung in der Anzeige (Dateiname nach dem Speichern)."""
        self._anzeige({"typ": "meldung", "stufe": "info", "text": text, "dauer_s": 8})

    # ── Zustand der Anzeige, den der Kern kennen muss ───────────

    def melde_fenster(self, fenster_id: str) -> None:
        """Ein Zusatzfenster wurde geöffnet (für „Zurück“ und „Anzeige schließen“)."""
        if fenster_id in self._fenster:
            self._fenster.remove(fenster_id)
        self._fenster.append(fenster_id)

    def melde_fenster_geschlossen(self, fenster_id: str) -> None:
        if fenster_id in self._fenster:
            self._fenster.remove(fenster_id)

    def melde_langfassung(self, antwort_id: str, markdown: str) -> None:
        self._langfassungen.append((antwort_id, markdown))

    # ── Ausführung ──────────────────────────────────────────────

    def fuehre_aus(self, treffer: Treffer, letzte_antwort: Sequence[str]) -> Wirkung:
        name = treffer.name
        if name in ("stopp", "mute", "weiter"):
            return Wirkung()  # wirken auf den Dialogzustand (Dialog)
        if name in ("lauter", "leiser"):
            pegel = getattr(self._sprecher, name)()
            text = f"Lautstärke {round(pegel * 100)} %"
            self._anzeige({"typ": "meldung", "stufe": "info", "text": text, "dauer_s": 3})
        elif name == "wiederholen":
            if self.schrittmodus:
                return self._schritt(self._modus.nochmal())
            return Wirkung(tuple(letzte_antwort))
        elif name in ("debug_an", "debug_aus"):
            self._setze_debug(name == "debug_an")
        elif name == "hilfe":
            self._hilfe()
        elif name == "anzeige_schliessen":
            self._schliessen() or self._anzeige({"typ": "anzeige_leeren"})
        elif name == "zurueck":
            if self.schrittmodus:
                return self._schritt(self._modus.zurueck())
            self._schliessen() or self._vorherige_langfassung()
        elif name in ZURUFE:
            ansage = self._modus.zuruf(name)
            self._melde_modus()
            return Wirkung((ansage,) if ansage else ())
        elif name == "schritt_weiter":
            return self._schritt(self._modus.weiter())
        elif name == "schritt_nr":
            return self._schritt(self._modus.gehe_zu(treffer.nr or 0))
        elif name == "schritt_fertig":
            ansage = self._modus.fertig()
            self._melde_modus()
            return Wirkung((ansage,) if ansage else ())
        elif name == "gedaechtnis_zuruecknehmen":
            text = (self.gedaechtnis_zuruecknehmen() if self.gedaechtnis_zuruecknehmen is not None
                    else "Das Gedächtnis ist nicht eingerichtet, es gibt nichts zurückzunehmen.")
            return Wirkung((text,))
        elif name in ("scroll_runter", "scroll_hoch"):
            self._anzeige({"typ": "scrollen", "richtung": name.removeprefix("scroll_")})
        return Wirkung()

    def _melde_modus(self) -> None:
        self._anzeige(self._modus.meldung())

    def _schritt(self, text: str | None) -> Wirkung:
        if text is None:
            return Wirkung()
        self._melde_modus()
        self._anzeige({"typ": "schritte", "schritte": self._modus.schrittliste()})
        return Wirkung((text,))

    def _schliessen(self) -> bool:
        if not self._fenster:
            return False
        self._anzeige({"typ": "fenster_schliessen", "fenster_id": self._fenster.pop()})
        return True

    def _vorherige_langfassung(self) -> None:
        if len(self._langfassungen) > 1:
            self._langfassungen.pop()
            antwort_id, markdown = self._langfassungen[-1]
            self._anzeige({"typ": "langfassung", "antwort_id": antwort_id, "markdown": markdown})

    def _setze_debug(self, an: bool) -> None:
        """Debug an/aus; „an“ schaltet sich nach ``DEBUG_MAX_S`` selbst ab (Audit M-1, höchstens 24 h)."""
        if self._debug_zeitgeber is not None:
            self._debug_zeitgeber.abbrechen()
            self._debug_zeitgeber = None
        self.debug = an
        if an:
            self._debug_zeitgeber = self._uhr.zeitgeber(DEBUG_MAX_S, lambda: self._setze_debug(False))
        self._anzeige({"typ": "debug", "an": an})

    def zeige_verlauf(self, markdown: str) -> None:
        """Verlaufsfenster mit dem vom Kern gelieferten Inhalt (Verlauf zeigen, Suchtreffer)."""
        self.melde_fenster("verlauf")
        self._anzeige({"typ": "fenster_oeffnen", "fenster_id": "verlauf", "art": "verlauf", "titel": "Verlauf",
                       "markdown": markdown})

    def _hilfe(self) -> None:
        zeilen = ["# Befehle", ""]
        for name, befehl in self._konf.befehle.items():
            wendung = " / ".join(f"„{w}“" for w in befehl.woerter)
            zeilen.append(f"- **{wendung}** – {BESCHREIBUNG.get(name, name)}")
        zeilen += ["", "„Stopp“ allein ist kein Befehl, sag „Jarvis stopp“."]
        self.melde_fenster(HILFE_ID)
        self._anzeige({"typ": "fenster_oeffnen", "fenster_id": HILFE_ID, "art": "hilfe", "titel": "Hilfe",
                       "markdown": "\n".join(zeilen)})
