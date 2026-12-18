"""Orchestrator (ARCH-015, TASK-026): Befehl oder Modell, gestufte Modellwahl, Offline-Verhalten.

- Zuordnung (SWR-CORE-012): Was ``Befehlssatz.erkenne`` trifft, wirkt lokal und erreicht nie das Modell; alles andere
  geht zuerst an ``ebene_1``.
- Eskalation (SWR-CORE-013): Kriterien aus ``modelle.yaml``. Die Unsicherheitsmarke ``<eskalation …/>``, ein Wunsch in
  ``meta.eskalation`` (wenn ``modell_wunsch_erlaubt``) und ``meta.sicherheit < sicherheit_unter`` führen zu einer
  größeren Ebene, höchstens ``max_stufen_je_anfrage`` Mal. Gesprochen wird erst die geprüfte Antwort der Ebene, die
  zählt; die Marke wird nie gesprochen.
- Auflage A-2: Das Modell erreicht höchstens ``modell_wunsch_max`` (Standard ``ebene_2``); ``ebene_3`` nur, wenn der
  Nutzer ein Stichwort aus ``stichworte_ebene_3`` gesagt hat (nur sein Text zählt, nie Modell- oder Datentext) oder
  die Konfiguration ``modell_wunsch_max: ebene_3`` setzt (PI-05, PI-10).
- Offline (SWR-CORE-018): Scheitert der Aufruf am Netz, folgt eine feste Meldung und ``offline`` ist gesetzt (der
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
from jarvis.core.dialog import Anfrage
from jarvis.core.prompt import Eingabe, PromptBauer
from jarvis.model.port import Abbruchsignal, Modell
from jarvis.voice.steuerwort import normalisiere

OFFLINE_MELDUNG = "Ich bin gerade offline. Befehle gehen weiter, Fragen später wieder."
EBENEN = ("ebene_1", "ebene_2", "ebene_3")

log = logging.getLogger("jarvis.orchestrator")


class Weg(StrEnum):
    BEFEHL = "befehl"
    MODELL = "modell"


class Orchestrator:
    """Erfüllt den Port ``Bearbeiter`` des Dialogs (ARCH-013); ``bearbeite`` blockiert und läuft im Thread-Pool."""

    def __init__(self, modell: Modell, konf: Modelle, befehle: Befehlssatz, bauer: PromptBauer,
                 antwortmodus: Antwortmodus) -> None:
        self._modell = modell
        self._konf = konf
        self._befehle = befehle
        self._bauer = bauer
        self._modus = antwortmodus
        self._letzte: list[str] = []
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
        ausgabe = self._modus.verarbeite(ergebnis.objekt)
        saetze = [s for s in (ausgabe.ansage, *ausgabe.beitraege, ausgabe.ansage_danach) if s]
        self._letzte = [s for s in ausgabe.beitraege if s]
        yield from saetze

    # ── Modellwahl ──────────────────────────────────────────────

    def _frage(self, text: str, abbruch: Abbruchsignal) -> Ergebnis | str | None:
        """Geprüfte Antwort, feste Meldung oder ``None`` bei Abbruch."""
        modus = self._modus
        eingabe = Eingabe(text, modus=modus.modus, vorgabe=modus.vorgabe, schritt=modus.schritt,
                          schritte_gesamt=modus.schritte_gesamt)
        prompt = self._bauer.baue(eingabe).prompt
        ebene, stufen, bisher = EBENEN[0], 0, None
        while True:
            erg = frage_geprueft(self._modell, prompt, ebene, abbruch=abbruch)
            self.offline = erg.fehler == "offline"
            ausgang = "abgebrochen" if erg.abgebrochen else erg.fehler or ("Marke" if erg.eskalation else "ok")
            log.info("Modellaufruf %s (%s) Ausgang %s", ebene, self._konf.ebenen[ebene].id, ausgang)
            if erg.abgebrochen:
                return None
            if erg.objekt is not None:
                bisher = erg
            frei = stufen < self._konf.eskalation.max_stufen_je_anfrage
            ziel, grund = self._ziel(erg, ebene, text) if frei else (None, "")
            if ziel is None:
                break
            log.info("Eskalation %s -> %s (%s, %s), Grund: %s", ebene, ziel, self._konf.ebenen[ebene].id,
                     self._konf.ebenen[ziel].id, grund)
            ebene, stufen = ziel, stufen + 1
        if erg.objekt is None:
            erg = bisher or erg  # Ausfall der größeren Ebene: Antwort der kleineren behalten
        if erg.objekt is None:
            return OFFLINE_MELDUNG if erg.fehler == "offline" else FEHLERMELDUNG
        return erg

    def _ziel(self, erg: Ergebnis, ebene: str, text: str) -> tuple[str | None, str]:
        """Ebene, auf die zu eskalieren ist (nach A-2 gekappt), und Kriterium; sonst ``(None, "")``."""
        esk = self._konf.eskalation
        naechste = EBENEN[min(EBENEN.index(ebene) + 1, len(EBENEN) - 1)]
        if erg.eskalation is not None:
            wunsch, grund = (erg.eskalation.ebene if esk.modell_wunsch_erlaubt else naechste), "Marke"
        elif erg.objekt is not None and esk.modell_wunsch_erlaubt and erg.objekt["meta"]["eskalation"]:
            wunsch, grund = erg.objekt["meta"]["eskalation"]["ebene"], "Wunsch im meta"
        elif erg.objekt is not None and erg.objekt["meta"]["sicherheit"] < esk.sicherheit_unter:
            wunsch, grund = naechste, "Unsicherheit"
        else:
            return None, ""
        grenze = "ebene_3" if self._stichwort(text) else esk.modell_wunsch_max
        ziel = min(wunsch, grenze, key=EBENEN.index)
        return (ziel, grund) if EBENEN.index(ziel) > EBENEN.index(ebene) else (None, "")

    def _stichwort(self, text: str) -> bool:
        """Stichwort des Nutzers für ``ebene_3`` (Auflage A-2): ganze Wörter im Nutzertext."""
        woerter = normalisiere(text)
        for stichwort in self._konf.eskalation.stichworte_ebene_3:
            muster = normalisiere(stichwort)
            n = len(muster)
            if n and any(woerter[i:i + n] == muster for i in range(len(woerter) - n + 1)):
                return True
        return False
