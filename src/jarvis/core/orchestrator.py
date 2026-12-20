"""Orchestrator: Befehl oder Modell, gestufte Modellwahl, Offline-Verhalten.

- Zuordnung: Was ``Befehlssatz.erkenne`` trifft, wirkt lokal und erreicht nie das Modell; alles andere
  geht zuerst an ``ebene_1``.
- Eskalation (AUTO-002): eskaliert wird nur über die Unsicherheitsmarke ``<eskalation …/>``
  am Anfang des Stroms, also vor dem Sprechen, höchstens ``max_stufen_je_anfrage`` Mal. ``meta.sicherheit`` und
  ``meta.eskalation`` einer fertigen Antwort werden nur protokolliert (Kalibrierung der Schwelle), sie lösen keine
  zweite Anfrage aus. Die Marke wird nie gesprochen.
- Auflage A-2: Das Modell erreicht (per Marke) höchstens ``modell_wunsch_max`` (Standard ``ebene_2``); ``ebene_3``
  nur, wenn der Nutzer ein Stichwort aus ``stichworte_ebene_3`` gesagt hat (nur sein Text zählt, nie Modell- oder
  Datentext) oder die Konfiguration ``modell_wunsch_max: ebene_3`` setzt (PI-05, PI-10).
- Offline: Scheitert der Aufruf am Netz, folgt eine feste Meldung und ``offline`` ist gesetzt (der
  Dialog meldet es der Statusleiste); die nächste Frage versucht es wieder, Befehle laufen unabhängig vom Netz.
Das Protokoll nennt Ebene und Modell-ID, nie Inhalte.
"""

from __future__ import annotations

import json
import logging
import queue
import re
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from enum import StrEnum

from jarvis.config.schema import Modelle
from jarvis.core.anfrage import FEHLERMELDUNG, Ergebnis, frage_geprueft
from jarvis.core.antwortmodus import Antwortmodus, saetze
from jarvis.core.ausgabe import Ausgabe, AusgabeFehler
from jarvis.core.befehle import Befehlssatz
from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import AUFBEWAHRUNG_TAGE
from jarvis.core.ports import Anfrage
from jarvis.core.prompt import Beitrag, Eingabe, PromptBauer
from jarvis.core.protokoll import Anfrageprotokoll
from jarvis.core.tags import TagRegister
from jarvis.core.text import antwort_text, normalisiere
from jarvis.core.verlauf import Verlauf
from jarvis.model.port import Abbruchsignal, Modell, Nutzung

WIEDERHERSTELLEN_BEITRAG_MAX = 2000  # Zeichen je wiederhergestelltem Beitrag (SEC-F-82)
DIALOG_MAX = 20  # Beiträge (je Frage und Antwort einer), älteste fallen heraus
OFFLINE_MELDUNG = "Ich bin gerade offline. Befehle gehen weiter, Fragen später wieder."
EBENEN = ("ebene_1", "ebene_2", "ebene_3")
# TASK-132/156: ehrliche Antwort auf „Vergiss …“ (PO 2026-12-20: der Wortlaut bleibt und wird genannt)
VERGISS_BLEIBT = ("Bestehen bleibt es im Wortlaut des Gesprächs; den entfernst du mit „Lösche den Verlauf von heute“ "
                  f"oder „… gestern“. Außerdem in Tagesnotizen, im Papierkorb ({AUFBEWAHRUNG_TAGE} Tage), in "
                  "Vorzuständen und Sicherungen sowie in gespeicherten Plänen des Gedächtnisses.")

log = logging.getLogger("jarvis.orchestrator")


# Rückfrage zur Dateiausgabe: nur diese ganzen Antworten erteilen die Dauererlaubnis (SEC-F-23)
DAUERERLAUBNIS_FORMEN = frozenset({
    ("immer",), ("ja", "immer"), ("ja", "immer", "bitte"), ("ja", "bitte", "immer"), ("immer", "bitte"),
    ("immer", "gerne"), ("immer", "gern"), ("ja", "immer", "gerne"), ("ja", "immer", "gern"),
    ("ja", "gerne", "immer"), ("ja", "gern", "immer"), ("bitte", "immer"),
})
VERNEINUNGEN = frozenset({
    "nein", "nee", "nö", "no", "nope", "net", "nich", "not", "never", "nie", "niemals", "kein", "keine", "keinen",
    "keiner", "keinesfalls", "keineswegs", "ohne", "abbrechen", "stopp", "stop",
})

class Weg(StrEnum):
    BEFEHL = "befehl"
    MODELL = "modell"


class Orchestrator:
    """Erfüllt den Port ``Bearbeiter`` des Dialogs; ``bearbeite`` blockiert und läuft im Thread-Pool."""

    def __init__(self, modell: Modell, konf: Modelle, befehle: Befehlssatz, bauer: PromptBauer,
                 antwortmodus: Antwortmodus, *, fliesstext: bool = False,
                 gedaechtnis: Gedaechtnis | None = None, verlauf: Verlauf | None = None,
                 protokoll: Anfrageprotokoll | None = None, ausgabe: Ausgabe | None = None,
                 tags: TagRegister | None = None) -> None:
        self._protokoll = protokoll
        self._tags = tags
        self._ausgabe = ausgabe
        self._ausgabe_woerter = (
            {tuple(normalisiere(w)) for w in ausgabe.befehl_woerter} if ausgabe is not None else set())
        self._ausgabe_woerter_pdf = (
            {tuple(normalisiere(w)) for w in ausgabe.befehl_woerter_pdf} if ausgabe is not None else set())
        self._offen: tuple[str, str, str, str] | None = None  # (Titel, Format, Markdown, Quelle); wartet auf Antwort
        self._spur: dict = {}
        self._verlauf = verlauf
        self._gedaechtnis = gedaechtnis
        self._letzte_tags: deque[list[str]] = deque(maxlen=2)
        self._sperre = threading.Lock()  # schützt ``_dialog`` gegen das Aufräumen im Zeitgeber-Thread
        self._zuletzt = None
        self._aufgeraeumt = True
        self._fliesstext = fliesstext
        self._modell = modell
        self._konf = konf
        self._befehle = befehle
        self._bauer = bauer
        self._modus = antwortmodus
        self._letzte: list[str] = []
        self._dialog: list[Beitrag] = []
        self._dialog_tage: set[str] = set()  # Tage, deren Inhalt im Gesprächsspeicher steht (SEC-F-46)
        self.offline = False

    def stelle_wieder_her(self) -> int:
        """Nach einem Neustart des Kerns: Gesprächsspeicher aus dem Wortlaut des laufenden Abschnitts (SWR-CORE-017).

        Gibt die Zahl der Beiträge zurück. Ein bereits begonnener Dialog wird nicht überschrieben."""
        if self._verlauf is None:
            return 0
        with self._sperre:
            if self._dialog:
                return 0
            beitraege = [Beitrag(rolle, text[:WIEDERHERSTELLEN_BEITRAG_MAX])
                         for rolle, text in self._verlauf.letzter_dialog(DIALOG_MAX)]
            gesamt_max = self._gedaechtnis.e.verdichten_ab_zeichen if self._gedaechtnis is not None else 6000
            while len(beitraege) > 1 and sum(len(b.text) for b in beitraege) > gesamt_max:
                beitraege.pop(0)  # die ältesten fallen heraus, bis die Gesamtlänge passt
            while beitraege and beitraege[0].rolle != "user":  # der Dialog beginnt mit einer Frage
                beitraege.pop(0)
            if not beitraege:
                return 0
            self._dialog = beitraege
            if self._gedaechtnis is not None:
                self._dialog_tage.add(self._gedaechtnis.jetzt().date().isoformat())
                self._zuletzt, self._aufgeraeumt = self._gedaechtnis.jetzt(), False
            return len(beitraege)

    def ordne_zu(self, text: str) -> Weg:
        return Weg.MODELL if self._befehle.erkenne(text) is None else Weg.BEFEHL

    def bearbeite(self, anfrage: Anfrage, abbruch: Abbruchsignal) -> Iterator[str]:
        """Eine Anfrage bearbeiten; das Anfrageprotokoll bekommt genau einen Eintrag (auch bei Abbruch)."""
        start = time.monotonic()
        self._spur = {"weg": "modell", "ergebnis": "ok"}
        try:
            yield from self._bearbeite(anfrage, abbruch)
        finally:
            if self._protokoll is not None:
                self._schreibe_protokoll(round((time.monotonic() - start) * 1000), abbruch.abgebrochen)

    def _schreibe_protokoll(self, dauer_ms: int, abgebrochen: bool) -> None:
        s = self._spur
        felder: dict = {"weg": s["weg"], "ergebnis": "abgebrochen" if abgebrochen else s["ergebnis"],
                        "dauer_ms": {"gesamt": dauer_ms}}
        if s["weg"] in ("modell", "offline_meldung") and "ebene" in s:
            n = s.get("nutzung") or Nutzung()
            felder |= {"modell": f"{s['ebene']} ({self._konf.ebenen[s['ebene']].id})", "modus": self._modus.modus,
                       "tokens": {"eingabe": n.eingabe, "ausgabe": n.ausgabe, "cache_lesen": n.cache_lesen,
                                  "cache_schreiben": n.cache_schreiben},
                       "kosten_usd": self._protokoll.kosten_usd(self._konf.ebenen[s["ebene"]].id, n),
                       "kosten_status": "geschaetzt", "eskaliert_von": s.get("eskaliert_von")}
        if "aktion" in s:
            felder["aktion"] = s["aktion"]
        if "format" in s:  # Dateiausgabe: Format und Größe, nie Inhalt (Konzept §5.5)
            felder["format"] = s["format"]
            felder["bytes"] = s.get("bytes")
        if "tags" in s:
            felder["tags"] = s["tags"]
        self._protokoll.schreibe(**felder)

    def _bearbeite(self, anfrage: Anfrage, abbruch: Abbruchsignal) -> Iterator[str]:
        if self._ausgabe is not None:
            if (antwort := self._ausgabe_antwort(anfrage.text)) is not None:
                self._spur["weg"] = "lokale_aktion"
                yield antwort
                return
            if tuple(normalisiere(anfrage.text)) in self._ausgabe_woerter:
                self._spur["weg"] = "lokale_aktion"
                yield from self._ausgabe_befehl()
                return
            if tuple(normalisiere(anfrage.text)) in self._ausgabe_woerter_pdf:
                self._spur["weg"] = "lokale_aktion"
                yield from self._ausgabe_befehl("pdf")
                return
        treffer = self._befehle.erkenne(anfrage.text)
        if treffer is not None:
            self._spur["weg"] = "befehl"
            if self._verlauf is not None:
                self._verlauf.protokolliere("user", anfrage.text, art="befehl",
                                            tags=self._befehle.tags_fuer(treffer.name), tags_quelle="befehl")
            yield from self._befehle.fuehre_aus(treffer, tuple(self._letzte)).sprechen
            return
        if self._gedaechtnis is not None and (antwort := self._gedaechtnis_befehl(anfrage.text)) is not None:
            self._spur["weg"] = "lokale_aktion"
            yield antwort
            return
        # Der erste vollständige Satz des Sprechtexts wird schon gesprochen, während die Antwort noch eintrifft;
        # Modus, Kürzung und Schritte folgen aus ``meta`` am Ende und gelten für den Rest.
        eingang: queue.Queue = queue.Queue()
        threading.Thread(target=self._lauf, args=(anfrage.text, abbruch, eingang), daemon=True).start()
        erster = ""
        while True:
            art, wert = eingang.get()
            if art == "satz":
                erster = wert
                yield wert
            elif art == "fehler":
                raise wert
            else:
                ergebnis = wert
                break
        if ergebnis is None:
            return
        if isinstance(ergebnis, str):
            yield ergebnis
            return
        with self._sperre:
            self._dialog += [Beitrag("user", anfrage.text), Beitrag("assistant", ergebnis.sprechtext)]
            del self._dialog[:-DIALOG_MAX]
            if self._gedaechtnis is not None:
                self._dialog = self._gedaechtnis.verdichte(self._dialog)
                self._dialog_tage.add(self._gedaechtnis.jetzt().date().isoformat())
                self._zuletzt, self._aufgeraeumt = self._gedaechtnis.jetzt(), False
        ausgabe = self._modus.verarbeite(ergebnis.objekt)
        sprech = [s for s in (ausgabe.ansage, *ausgabe.beitraege, ausgabe.ansage_danach) if s]
        self._letzte = [s for s in ausgabe.beitraege if s]
        if self._verlauf is not None:
            frage_id = self._verlauf.protokolliere("user", anfrage.text)
            felder = self._tag_felder(ergebnis.objekt)
            self._verlauf.protokolliere("assistant", ergebnis.sprechtext, zu=frage_id or None, **felder)
            if felder.get("tags"):
                self._letzte_tags.append(list(felder["tags"]))
        sprech += self._lokale_aktion(ergebnis.objekt["meta"].get("lokale_aktion"))
        sprech += self._datei_aktion(ergebnis.objekt)
        yield from _ohne_bereits_gesprochenen(sprech, erster)

    def _themenauszug(self, text: str) -> str:
        """Datenblock zu passenden Themen (Tags der letzten zwei Wortwechsel, Wörter der Äußerung); sonst leer."""
        if self._gedaechtnis is None:
            return ""
        tags = [tag for liste in self._letzte_tags for tag in liste]
        return self._gedaechtnis.themenauszug(text, tags)

    def _tag_felder(self, objekt: dict) -> dict:
        """Tags der Antwort (Stufe 1a): aus ``meta.tags`` normalisiert, sonst lokaler Rückfall; zählt nur als Kandidat.

        Die Antwort wird wegen fehlender oder ungültiger Tags nie verworfen oder neu angefordert (Kosten, Latenz).
        Das Protokoll bekommt nur Zahlen (Quelle, Anzahl, Anteil aus dem Vorrat, geschätzte Zusatzkosten).
        """
        register = self._tags
        if register is None:
            return {}
        meta = objekt["meta"]
        tags = register.bereite_auf(meta["tags"]) if "tags" in meta else []
        quelle = "modell" if tags else "lokal"
        if not tags:
            tags = register.bereite_lokal_auf(str(meta.get("thema", "")), f"{objekt['sprechtext']} {objekt['anzeige']}")
        register.zaehle(tags)
        abschnitt = self._verlauf.abschnitt() if self._verlauf is not None else ""
        vorrat = set(register.vorrat(abschnitt).split(", "))
        aus_vorrat = sum(t in vorrat for t in tags)
        zusatz = (len(json.dumps({"tags": meta.get("tags"), "art": meta.get("art")}, ensure_ascii=False)) // 3 + 1
                  if quelle == "modell" else 0)
        ebene = self._spur.get("ebene")
        kosten = (self._protokoll.kosten_usd(self._konf.ebenen[ebene].id, Nutzung(0, zusatz, 0, 0))
                  if self._protokoll is not None and ebene in self._konf.ebenen else None)
        self._spur["tags"] = {"quelle": quelle, "anzahl": len(tags), "aus_vorrat": aus_vorrat,
                              "vorrat_anteil": round(aus_vorrat / len(tags), 2), "zusatz_tokens": zusatz,
                              "zusatz_kosten_usd": kosten}
        return {"art": meta.get("art"), "thema": meta.get("thema") or None, "tags": tags, "tags_quelle": quelle}

    def _gedaechtnis_befehl(self, text: str) -> str | None:
        """„Merk dir …“, „Vergiss …“, „Lösche den Verlauf von heute/gestern“; ``None`` = kein Gedächtnisbefehl."""
        g = self._gedaechtnis
        assert g is not None
        if (merk := _merk_text(text)) is not None:
            status = g.merke_status(merk)
            return {"gemerkt": "Gemerkt.", "vorschlag": "Das Profil ist gesperrt, ich habe es als Vorschlag abgelegt.",
                    "belegt": "Das Gedächtnis ist gerade belegt, ich habe nichts gemerkt. Sag es gleich noch einmal."
                    }.get(status, "Was soll ich mir merken?")
        woerter = normalisiere(text)
        if woerter[:3] in (["lösche", "den", "verlauf"], ["loesche", "den", "verlauf"]) and woerter[-1:] in (
                ["heute"], ["gestern"]):
            with self._sperre:  # SEC-F-50 (c): schließt sich mit dem Aufräumen (``pflege``) aus
                geloescht = g.verlauf_loeschen(woerter[-1])
                if geloescht is None:
                    return "Das Gedächtnis ist gerade belegt, ich habe nichts gelöscht. Sag es gleich noch einmal."
                verworfen = self._vergiss_dialog(g.tag_von(woerter[-1]))
            if not geloescht:
                return ("Gespeicherten Verlauf gab es dazu nicht; das laufende Gespräch habe ich verworfen."
                        if verworfen else "Dazu gibt es keinen Verlauf.")
            return (f"Verlauf gelöscht. Er liegt {AUFBEWAHRUNG_TAGE} Tage im Papierkorb, der Wortlaut des Tages "
                    "eingeschlossen, und lässt sich in dieser Zeit wiederherstellen; danach ist er endgültig weg. "
                    "In älteren Sicherungsständen kann die Zusammenfassung noch stehen, bis sie rotieren. "
                    "Gemerkte Punkte im Profil bleiben; dafür sag „Vergiss …“."
                    + (" Was davon in die Notiz von heute eingeflossen ist, bleibt dort."
                       if woerter[-1] == "gestern" else ""))
        if woerter[:1] == ["vergiss"]:
            rest = [w for w in woerter[1:] if w not in ("dass", "bitte", "was", "ich", "gesagt", "habe", "über")]
            if not rest:
                return "Was soll ich vergessen?"
            bericht = g.vergiss_bericht(" ".join(rest))
            if bericht.belegt:
                return "Das Gedächtnis ist gerade belegt, ich habe nichts entfernt. Sag es gleich noch einmal."
            fest = bericht.name_bleibt - bericht.name_technisch  # gesperrt oder vom Menschen verwaltet
            name = ("Der Dateiname von {} Thema{} enthält den Text noch: gesperrt oder von dir verwaltet, der Name "
                    "bleibt. ".format(fest, "" if fest == 1 else "en") if fest else "")
            if bericht.name_technisch:  # SEC-F-76: der echte Grund, nicht „gesperrt“
                name += ("Der Dateiname von {} Thema{} enthält den Text noch: die Umbenennung war technisch nicht "
                         "möglich (z. B. Grenze je Lauf überschritten), der Name bleibt. "
                         .format(bericht.name_technisch, "" if bericht.name_technisch == 1 else "en"))
            if bericht.links_bleiben:  # SEC-F-72: ehrlich, wo noch ein Link mit dem alten Namen steht
                name += ("Links in {} zeigen noch auf den alten Namen, weil die Dateien gesperrt oder von dir "
                         "verwaltet sind. ".format(", ".join(bericht.links_bleiben)))
            if not bericht.gesamt:
                return ((("Das Profil oder eine Themendatei ist gesperrt, ich habe nichts entfernt. "
                          if bericht.gesperrt else "Ich habe nichts entfernt. ") + name).strip()
                        if bericht.gesperrt or bericht.name_bleibt else "Dazu habe ich nichts gespeichert.")
            orte = " und ".join(o for o, n in (("Profil", bericht.profil), ("Themen", bericht.themen),
                                               ("Eingang", bericht.eingang)) if n)
            umbenannt = (f"Umbenannt habe ich {bericht.umbenannt} Themendatei"
                         f"{'' if bericht.umbenannt == 1 else 'en'}, deren Name den Text trug. "
                         if bericht.umbenannt else "")
            return ((f"Vergessen. Entfernt habe ich es aus: {orte}. " if orte else "Vergessen. ") + umbenannt + name
                    + ("Gesperrte oder von Hand geänderte Dateien habe ich nicht angefasst. "
                       if bericht.gesperrt else "") + VERGISS_BLEIBT)
        return None

    def _vergiss_dialog(self, tag: str | None) -> bool:
        """SEC-F-46: Stammt der Gesprächsspeicher (auch) vom gelöschten Tag, wird er verworfen, damit das nächste
        Aufräumen den gelöschten Inhalt nicht neu schreibt; ``True``, wenn etwas verworfen wurde."""
        # Aufrufer hält ``_sperre`` (SEC-F-50 c)
        self._letzte, self._letzte_tags = [], deque(maxlen=2)  # SEC-F-52: „Wiederholen“ spricht nichts Gelöschtes
        self._befehle.vergiss_langfassungen()
        if tag is None or tag not in self._dialog_tage or not self._dialog:
            return False
        self._dialog, self._dialog_tage = [], set()
        self._aufgeraeumt = True
        return True

    def _lokale_aktion(self, aktion: dict | None) -> list[str]:
        """``verlauf_zeigen`` / ``verlauf_suchen`` / ``gedaechtnis_zeigen`` (nur lesend): Ergebnis ins Verlaufsfenster,
        Kurzfassung sprechen."""
        if not aktion:
            return []
        argumente = aktion.get("argumente") or {}
        name = aktion.get("name")
        if name == "verlauf_zeigen" and self._verlauf is not None:
            markdown, sprech = self._verlauf.zeigen(str(argumente.get("zeitraum", "")))
        elif name == "verlauf_suchen" and self._verlauf is not None:
            markdown, sprech = self._verlauf.suchen(str(argumente.get("suchtext", "")))
        elif name == "gedaechtnis_zeigen" and self._gedaechtnis is not None:
            markdown, sprech = self._gedaechtnis.zeige_thema(str(argumente.get("thema", "")))
        else:
            return []
        if markdown:
            self._befehle.zeige_verlauf(markdown)
        return [sprech]

    # ── Dateiausgabe (TASK-118) ─────────────────────────────────

    def _datei_aktion(self, objekt: dict) -> list[str]:
        """``datei_schreiben{titel, format}``: schreibt die Langfassung; Pfad, Name und Inhalt bestimmt der Kern."""
        aktion = objekt["meta"].get("lokale_aktion")
        if self._ausgabe is None or not aktion or aktion.get("name") != "datei_schreiben":
            return []
        argumente = aktion.get("argumente") or {}
        markdown = (objekt.get("anzeige") or "").strip() or (objekt.get("sprechtext") or "").strip()
        return [self._schreibe_datei(str(argumente.get("titel", "")), str(argumente.get("format", "md")), markdown,
                                     "modell")]

    def _ausgabe_befehl(self, fmt: str = "md") -> Iterator[str]:
        markdown = self._befehle.letzte_langfassung()
        if not markdown:
            yield "Ich habe gerade nichts zum Speichern."
            return
        zeile = next((z.lstrip("# ").strip() for z in markdown.splitlines() if z.strip()), "")
        yield self._schreibe_datei(zeile, fmt, markdown, "befehl")

    def _schreibe_datei(self, titel: str, fmt: str, markdown: str, quelle: str, *, freigegeben: bool = False) -> str:
        assert self._ausgabe is not None
        self._spur["aktion"] = "datei_schreiben"
        if self._ausgabe.nie and not self._ausgabe.erlaubt:
            self._spur["ergebnis"] = "abgelehnt"
            return "Du hast Dateien dauerhaft verboten, ich schreibe keine Dateien."
        if not (freigegeben or self._ausgabe.erlaubt):
            self._offen = (titel, fmt, markdown, quelle)
            return "Soll ich Dateien in den Ausgabeordner schreiben? Sag ja, immer oder nein."
        try:
            erg = self._ausgabe.schreibe(titel, fmt, markdown, quelle)
        except AusgabeFehler as fehler:
            self._spur["ergebnis"] = "fehler"
            return fehler.meldung
        self._spur["format"] = erg.pfad.suffix.lstrip(".")
        self._spur["bytes"] = erg.bytes
        self._befehle.melde(f"Gespeichert: {erg.pfad.name}")
        if erg.ersatz:  # DEC-008: PDF ging nicht, Markdown liegt stattdessen im Ausgabeordner
            return f"Das PDF hat nicht geklappt, ich habe Markdown abgelegt: {erg.pfad.name}, im Ausgabeordner."
        return f"Gespeichert als {erg.pfad.name}, im Ausgabeordner."

    def _ausgabe_antwort(self, text: str) -> str | None:
        """Antwort auf die Rückfrage („ja“, „immer“, „nein“); alles andere verwirft sie und läuft normal weiter."""
        if self._offen is None:
            return None
        titel, fmt, markdown, quelle = self._offen
        self._offen = None
        woerter = set(normalisiere(antwort_text(text)))
        ja = {"ja", "einmal", "okay", "gern", "gerne", "klar"}
        if "nie" in woerter and not woerter & ja:  # „nie“: dauerhaft verbieten, danach wird nicht mehr gefragt
            assert self._ausgabe is not None
            self._ausgabe.verbiete_dauerhaft()
            return "Gut, ich habe nichts gespeichert und frage nicht mehr nach Dateien."
        # Dauererlaubnis (SEC-F-23): nur, wenn die ganze Antwort eine feste Positivform ist; jede andere Antwort mit
        # „immer“ gilt höchstens einmal, nie dauerhaft – eine geschlossene Liste von Verneinungen reicht dafür nicht.
        glatt = antwort_text(text)
        # nur Buchstaben/Ziffern, Leerraum und . , ! – Fragezeichen und Symbole jeder Schrift nicht
        einfach = re.fullmatch(r"[^\W_]+(?:[\s.,!]+[^\W_]+)*[\s.,!]*", glatt.strip()) is not None
        positiv = einfach and tuple(normalisiere(glatt)) in DAUERERLAUBNIS_FORMEN
        if positiv:
            assert self._ausgabe is not None
            self._ausgabe.erlaube_immer()
        elif woerter & VERNEINUNGEN or ("nicht" in woerter and not woerter & ja) or (
                "immer" in woerter and not woerter & ja):
            return "Gut, ich habe nichts gespeichert."
        elif not woerter & ja:
            return None
        self._spur["aktion"] = "datei_schreiben"
        return self._schreibe_datei(titel, fmt, markdown, quelle, freigegeben=True)

    @property
    def hat_gedaechtnis(self) -> bool:
        return self._gedaechtnis is not None

    def gk_hinweise(self) -> list[str]:
        """Meldungen des Gedächtnis-Arbeiters für die Anzeige (einmalig)."""
        g = self._gedaechtnis
        return g.gk_hinweise() if g is not None else []

    def pflege(self, erzwingen: bool = False) -> bool:
        """Räumt einmal je Pause auf (Dialog → Zusammenfassung, Gedächtnis); ``True``, wenn aufgeräumt wurde."""
        g = self._gedaechtnis
        if g is None:
            return False
        try:
            g.gk_pflege()  # Ergebnisse des Arbeiters abholen, bei Ausfall übernehmen (TASK-119)
        except Exception as exc:  # die Pflege darf das Gespräch nie stören
            log.error("Arbeiter-Pflege fehlgeschlagen: %s", type(exc).__name__)
        with self._sperre:
            if self._aufgeraeumt or self._zuletzt is None or (
                    not erzwingen and (g.jetzt() - self._zuletzt).total_seconds() < g.e.pause_s):
                return False
            self._aufgeraeumt = True  # auch bei Fehlschlag nur ein Versuch je Pause
            neu = g.aufraeumen(self._dialog)
            if neu is None:
                return False
            self._dialog = neu
            # SEC-F-49: Inhalt früherer Tage steckt weiter in der Zusammenfassung, darum vereinigen
            self._dialog_tage |= {g.jetzt().date().isoformat()}
            if self._verlauf is not None:
                self._verlauf.neuer_abschnitt()  # Wortlaut: neuer Abschnitt nach jedem Aufräumen (TASK-113)
            return True

    def _lauf(self, text: str, abbruch: Abbruchsignal, eingang: queue.Queue) -> None:
        """Fragt das Modell in eigenem Thread; der erste Satz geht vor dem Ende der Antwort weiter."""
        puffer, gemeldet = [], False

        def bei_sprechtext(stueck: str) -> None:
            nonlocal gemeldet
            if gemeldet:
                return
            puffer.append(stueck)
            teile = saetze("".join(puffer))
            if len(teile) >= 2:  # der erste Satz ist vollständig
                gemeldet = True
                eingang.put(("satz", teile[0]))

        try:
            eingang.put(("ende", self._frage(text, abbruch, bei_sprechtext)))
        except BaseException as exc:  # an den Aufrufer weiterreichen
            eingang.put(("fehler", exc))

    # ── Modellwahl ──────────────────────────────────────────────

    def _frage(self, text: str, abbruch: Abbruchsignal,
               bei_sprechtext: Callable[[str], None] | None = None) -> Ergebnis | str | None:
        """Geprüfte Antwort, feste Meldung oder ``None`` bei Abbruch."""
        modus = self._modus
        eingabe = Eingabe(text, modus=modus.modus, vorgabe=modus.vorgabe, schritt=modus.schritt,
                          schritte_gesamt=modus.schritte_gesamt, dialog=tuple(self._dialog),
                          gedaechtnis=self._gedaechtnis.kontext() if self._gedaechtnis else "",
                          themenauszug=self._themenauszug(text))
        prompt = self._bauer.baue(eingabe).prompt
        ebene, stufen = EBENEN[0], 0
        while True:
            erg = frage_geprueft(self._modell, prompt, ebene, abbruch=abbruch, fliesstext=self._fliesstext,
                                bei_sprechtext=bei_sprechtext)
            self.offline = erg.fehler == "offline"
            self._spur["ebene"] = ebene
            n = self._spur.get("nutzung") or Nutzung()
            for u in erg.nutzung:
                n = Nutzung(n.eingabe + u.eingabe, n.ausgabe + u.ausgabe, n.cache_lesen + u.cache_lesen,
                            n.cache_schreiben + u.cache_schreiben)
            self._spur["nutzung"] = n
            if stufen:
                self._spur["eskaliert_von"] = EBENEN[0]
            self._spur["ergebnis"] = ("abgebrochen" if erg.abgebrochen else f"fehler:{erg.fehler}" if erg.fehler
                                      else "format_fehler" if erg.objekt is None and not erg.ohne_format
                                      and not erg.eskalation else "ok")
            if erg.fehler == "offline":
                self._spur["weg"] = "offline_meldung"
            ausgang = "abgebrochen" if erg.abgebrochen else erg.fehler or ("Marke" if erg.eskalation else "ok")
            log.info("Modellaufruf %s (%s) Ausgang %s", ebene, self._konf.ebenen[ebene].id, ausgang)
            if erg.abgebrochen or abbruch.abgebrochen:  # auch ein Abbruch während der Marke: keine weitere Ebene
                return None
            if erg.objekt is not None:
                self._protokolliere_meta(erg.objekt["meta"], ebene)
            frei = stufen < self._konf.eskalation.max_stufen_je_anfrage
            ziel, grund = self._ziel(erg, ebene, text) if frei else (None, "")
            if ziel is None:
                break
            log.info("Eskalation %s -> %s (%s, %s), Grund: %s", ebene, ziel, self._konf.ebenen[ebene].id,
                     self._konf.ebenen[ziel].id, grund)
            ebene, stufen = ziel, stufen + 1
        if erg.objekt is None and erg.ohne_format:
            return erg.sprechtext
        if erg.objekt is None:
            return OFFLINE_MELDUNG if erg.fehler == "offline" else FEHLERMELDUNG
        return erg

    def _protokolliere_meta(self, meta: dict, ebene: str) -> None:
        """Nur zur Kalibrierung der Schwelle: keine Eskalation, keine Inhalte."""
        wunsch = (meta["eskalation"] or {}).get("ebene", "-")
        unter = meta["sicherheit"] < self._konf.eskalation.sicherheit_unter
        log.info("Antwort %s (%s): Sicherheit unter Schwelle: %s, Wunsch im meta: %s", ebene,
                 self._konf.ebenen[ebene].id, "ja" if unter else "nein", wunsch)

    def _ziel(self, erg: Ergebnis, ebene: str, text: str) -> tuple[str | None, str]:
        """Ebene, auf die die Marke führt (nach A-2 gekappt), und Kriterium; sonst ``(None, "")``."""
        if erg.eskalation is None:
            return None, ""
        esk = self._konf.eskalation
        naechste = EBENEN[min(EBENEN.index(ebene) + 1, len(EBENEN) - 1)]
        wunsch = erg.eskalation.ebene if esk.modell_wunsch_erlaubt else naechste
        grenze = "ebene_3" if self._stichwort(text) else esk.modell_wunsch_max
        ziel = min(wunsch, grenze, key=EBENEN.index)
        if EBENEN.index(ziel) <= EBENEN.index(ebene):
            return None, ""
        if self._konf.ebenen[ziel].id == self._konf.ebenen[ebene].id:
            return None, ""  # gleiches Modell (z. B. Start mit --modell sonnet): ein zweiter Aufruf brächte nichts
        return ziel, "Marke"

    def _stichwort(self, text: str) -> bool:
        """Stichwort des Nutzers für ``ebene_3`` (Auflage A-2): ganze Wörter im Nutzertext."""
        woerter = normalisiere(text)
        for stichwort in self._konf.eskalation.stichworte_ebene_3:
            muster = normalisiere(stichwort)
            n = len(muster)
            if n and any(woerter[i:i + n] == muster for i in range(len(woerter) - n + 1)):
                return True
        return False


def _ohne_bereits_gesprochenen(sprech: list[str], erster: str) -> list[str]:
    """Streicht den schon gesprochenen ersten Satz am Anfang des ersten Beitrags, der mit ihm beginnt."""
    if not erster:
        return sprech
    ziel = " ".join(erster.split())
    for i, beitrag in enumerate(sprech):
        text = " ".join(beitrag.split())
        if text.startswith(ziel):
            rest = text[len(ziel):].strip()
            return [*sprech[:i], *([rest] if rest else []), *sprech[i + 1:]]
    return sprech


_MERKE = ("merk dir", "merke dir", "merk dir bitte", "bitte merk dir", "remember that", "souviens-toi que")


def _merk_text(text: str) -> str | None:
    """Text nach „Merk dir …“ (auch ohne Inhalt: leer); ``None``, wenn die Äußerung kein Merkbefehl ist."""
    klein = " ".join(text.split())
    unten = klein.lower()
    for muster in sorted(_MERKE, key=len, reverse=True):
        if unten.startswith(muster):
            rest = klein[len(muster):].lstrip(" ,:.-")
            return rest[:-1] if rest.endswith((".", "!")) else rest
    return None
