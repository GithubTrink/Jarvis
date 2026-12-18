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

import logging
from collections.abc import Iterator
from enum import StrEnum

from jarvis.config.schema import Modelle
from jarvis.core.anfrage import FEHLERMELDUNG, Ergebnis, frage_geprueft
from jarvis.core.antwortmodus import Antwortmodus
from jarvis.core.befehle import Befehlssatz
from jarvis.core.ports import Anfrage
from jarvis.core.prompt import Beitrag, Eingabe, PromptBauer
from jarvis.core.text import normalisiere
from jarvis.model.port import Abbruchsignal, Modell

DIALOG_MAX = 20  # Beiträge (je Frage und Antwort einer), älteste fallen heraus
OFFLINE_MELDUNG = "Ich bin gerade offline. Befehle gehen weiter, Fragen später wieder."
EBENEN = ("ebene_1", "ebene_2", "ebene_3")

log = logging.getLogger("jarvis.orchestrator")


class Weg(StrEnum):
    BEFEHL = "befehl"
    MODELL = "modell"


class Orchestrator:
    """Erfüllt den Port ``Bearbeiter`` des Dialogs; ``bearbeite`` blockiert und läuft im Thread-Pool."""

    def __init__(self, modell: Modell, konf: Modelle, befehle: Befehlssatz, bauer: PromptBauer,
                 antwortmodus: Antwortmodus, *, fliesstext: bool = False) -> None:
        self._fliesstext = fliesstext
        self._modell = modell
        self._konf = konf
        self._befehle = befehle
        self._bauer = bauer
        self._modus = antwortmodus
        self._letzte: list[str] = []
        self._dialog: list[Beitrag] = []
        self.offline = False

    def ordne_zu(self, text: str) -> Weg:
        return Weg.MODELL if self._befehle.erkenne(text) is None else Weg.BEFEHL

    def bearbeite(self, anfrage: Anfrage, abbruch: Abbruchsignal) -> Iterator[str]:
        treffer = self._befehle.erkenne(anfrage.text)
        if treffer is not None:
            yield from self._befehle.fuehre_aus(treffer, tuple(self._letzte)).sprechen
            return
        ergebnis = self._frage(anfrage.text, abbruch)
        if ergebnis is None:
            return
        if isinstance(ergebnis, str):
            yield ergebnis
            return
        self._dialog += [Beitrag("user", anfrage.text), Beitrag("assistant", ergebnis.sprechtext)]
        del self._dialog[:-DIALOG_MAX]
        ausgabe = self._modus.verarbeite(ergebnis.objekt)
        saetze = [s for s in (ausgabe.ansage, *ausgabe.beitraege, ausgabe.ansage_danach) if s]
        self._letzte = [s for s in ausgabe.beitraege if s]
        yield from saetze

    # ── Modellwahl ──────────────────────────────────────────────

    def _frage(self, text: str, abbruch: Abbruchsignal) -> Ergebnis | str | None:
        """Geprüfte Antwort, feste Meldung oder ``None`` bei Abbruch."""
        modus = self._modus
        eingabe = Eingabe(text, modus=modus.modus, vorgabe=modus.vorgabe, schritt=modus.schritt,
                          schritte_gesamt=modus.schritte_gesamt, dialog=tuple(self._dialog))
        prompt = self._bauer.baue(eingabe).prompt
        ebene, stufen = EBENEN[0], 0
        while True:
            erg = frage_geprueft(self._modell, prompt, ebene, abbruch=abbruch, fliesstext=self._fliesstext)
            self.offline = erg.fehler == "offline"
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
