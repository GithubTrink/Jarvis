"""Auftrag ``themenpflege`` (TASK-124, Konzept §7.1, §8.7, §6.7).

Der Arbeiter rechnet die Tag-Statistik ohne Modell (``statistik.py``) und legt daraus einen Auftrag für das freie Modell
ab: nach einem Abschnitt höchstens einmal je Stunde, nachts einmal gründlich. Der Auftrag enthält **nur Statistik**
(Datenklasse K1: Gruppen als Tag-Listen mit Zählwerten, Titel und Tags vorhandener Themen), nie Wortlaut oder
Zusammenfassungen. Kurzfassungen der Themen (K4) kämen nur mit der Datenklasse ``profil_themen`` (TASK-128) dazu; sie
gibt es noch nicht, deshalb bleiben sie weg.

Derselbe Statistikstand erzeugt keinen zweiten Auftrag: die Prüfsumme der Gruppen steht in ``.gk/stand.json``.
Der Auftrag trägt eine Nummer ab ``PFLEGE_AB_NR`` (nachrangig nach Abschnitten, nie gebündelt).
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timedelta

from jarvis.core.gedaechtnis_schreiber import Schreiber
from jarvis.core.gk_auftrag import PFLEGE_AB_NR, Auftragsordner
from jarvis.core.themen import Themenverzeichnis
from jarvis.core.uhr import Uhr
from jarvis.gk.datenklassen import Baustein, Freigabe, Rueckfall
from jarvis.gk.pflegehinweise import auswahl_aus_dateien, berechne_hinweise
from jarvis.gk.statistik import Tagstatistik

log = logging.getLogger("jarvis.gk")

ART = "themenpflege"
ERLAUBTE_OPERATIONEN = ("thema_anlegen", "kurz_setzen", "verweis_setzen", "bereich_vorschlagen",
                        "fakt_veraltet", "fakt_verschieben", "thema_teilen", "themen_zusammenfuehren",
                        "thema_archivieren")  # die fünf strukturellen: TASK-125
ABSTAND = timedelta(hours=1)
NACHT_VON, NACHT_BIS = 2, 5      # Stunden (Ortszeit der Uhr), in denen die gründliche Pflege läuft
GRUPPEN_TAGSUEBER = 15           # Gruppen im Auftrag nach einem Abschnitt
GRUPPEN_NACHTS = 40              # nachts gründlicher: mehr Gruppen
MIN_ABSCHNITTE = 2               # kleinere Gruppen sind Rauschen
STAND_SCHLUESSEL = "themenpflege"


def pruefsumme(gruppen: list[dict]) -> str:
    daten = json.dumps([[g["tags"], g["abschnitte"], g["tage"]] for g in gruppen], ensure_ascii=False,
                       sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(daten.encode("utf-8")).hexdigest()


class Themenpflege:
    def __init__(self, wurzel, uhr: Uhr, schreiber: Schreiber, auftraege: Auftragsordner, statistik: Tagstatistik,
                 freigabe: Freigabe | None = None) -> None:
        self._freigabe = freigabe or Freigabe()
        self._wurzel = wurzel
        self._uhr = uhr
        self._schreiber = schreiber
        self._auftraege = auftraege
        self._statistik = statistik

    def _kurzfassungen_erlaubt(self) -> bool:
        try:
            return bool(self._freigabe.pruefe([Baustein("K4", "x", "kurzfassungen")], ()).bausteine)
        except Rueckfall:
            return False  # ``anthropic``: nicht an das freie Modell

    def _stand(self) -> dict:
        wert = self._schreiber.stand_wert(STAND_SCHLUESSEL)
        return wert if isinstance(wert, dict) else {}

    def nach_abschnitt(self) -> bool:
        """Legt höchstens einmal je Stunde einen Auftrag ab; ``True``, wenn einer entstanden ist."""
        letzte = self._stand().get("ts")
        try:
            if letzte and self._uhr.jetzt() - datetime.fromisoformat(str(letzte)) < ABSTAND:
                return False
        except ValueError:
            pass
        return self._erzeuge(gruendlich=False)

    def nachts(self) -> bool:
        """Einmal je Nacht gründlich, auch innerhalb der Stunde seit dem letzten Auftrag."""
        jetzt = self._uhr.jetzt()
        if not NACHT_VON <= jetzt.hour < NACHT_BIS:
            return False
        if self._stand().get("nacht") == jetzt.date().isoformat():
            return False
        return self._erzeuge(gruendlich=True)

    def _erzeuge(self, *, gruendlich: bool) -> bool:
        jetzt = self._uhr.jetzt()
        themen = Themenverzeichnis(self._wurzel).alle()
        neu = {g.tags for g in self._statistik.neue_themen(themen)}
        gruppen = [{"tags": list(g.tags), "abschnitte": g.abschnitte, "tage": g.tage, "neu": g.tags in neu}
                   for g in self._statistik.gruppen() if g.abschnitte >= MIN_ABSCHNITTE]
        gruppen = gruppen[:GRUPPEN_NACHTS if gruendlich else GRUPPEN_TAGSUEBER]
        if not gruppen:
            return False
        summe = pruefsumme(gruppen)
        stand = self._stand()
        if stand.get("pruefsumme") == summe:
            return False  # derselbe Statistikstand: kein zweiter Auftrag
        tag = jetzt.date().isoformat()
        nr = self._auftraege.naechste_nr(tag, PFLEGE_AB_NR)
        auftrag = {"id": f"{tag}-{nr}", "art": ART, "ts": jetzt.isoformat(), "tag": tag, "nr": nr,
                   "gruendlich": gruendlich, "gruppen": gruppen,
                   "themen": [{"titel": t.titel, "tags": list(t.tags)} for t in themen if t.status == "aktiv"],
                   "pruefsumme": summe}
        auswahl = auswahl_aus_dateien(self._wurzel, themen, jetzt.date())
        # Dateiname und Faktanker (nie Text), damit der Planer Themen und Fakten ansprechen kann (TASK-160)
        anker = {a.stamm: list(a.anker) for a in auswahl}
        auftrag["themen"] = [{"titel": t.titel, "tags": list(t.tags), "stamm": t.stamm, "fakten": anker[t.stamm]}
                             for t in themen if t.status == "aktiv" and t.stamm in anker]
        hinweise = berechne_hinweise(auswahl, self._statistik.gruppen())
        auftrag["hinweise"] = hinweise  # Auslöser nach Konzept §9.9 (TASK-125); leer, wenn keiner zutrifft
        if self._kurzfassungen_erlaubt():  # K4: nur, wenn ``profil_themen`` es zulässt (TASK-128)
            auftrag["kurzfassungen"] = {t.titel: t.kurz for t in themen if t.status == "aktiv" and t.kurz}
        try:
            abgelegt = self._auftraege.lege_ab(auftrag)
        except OSError as exc:
            log.error("Themenpflege nicht abgelegt: %s", type(exc).__name__)
            return False
        if not abgelegt:
            return False
        neuer_stand = {"pruefsumme": summe, "ts": jetzt.isoformat(), "nacht": stand.get("nacht")}
        if gruendlich:
            neuer_stand["nacht"] = tag
        self._schreiber.stand_setze(STAND_SCHLUESSEL, neuer_stand)
        return True
