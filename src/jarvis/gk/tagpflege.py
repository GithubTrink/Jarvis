"""Auftrag ``tagpflege`` (TASK-126, Konzept §7.1, §8.4, §6.7).

Einmal je Tag (und nur bei geändertem Register) legt der Arbeiter einen Auftrag für das freie Modell ab, der **nur das
Tag-Register** enthält (Datenklasse K1, Baustein ``tags``: Tag, Status, Anzahl, zuletzt, Bereich, Synonyme, Thema;
dazu die bestätigten Bereiche), nie Wortlaut oder Zusammenfassungen. Das Modell darf nur ``tag_synonym`` und
``tag_bereich`` liefern; der Schreiber prüft jede Operation. Der Auftrag trägt eine Nummer ab ``TAGPFLEGE_AB_NR`` und
steht damit hinter Abschnitten und Themenpflege (Konzept §6.7).

Seltene Tags (mindestens ``SELTEN_TAGE`` Tage ohne Vorkommen, nicht ``fest`` oder ``ersetzt``) werden ohne Modell
nur als Vorschlag in ``_eingang/`` markiert, je Tag einmal; gelöscht oder verändert wird nie etwas.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from datetime import date

from jarvis.core.gedaechtnis_schreiber import Schreiber
from jarvis.core.gk_auftrag import TAGPFLEGE_AB_NR, Auftragsordner
from jarvis.core.tags import TagRegister, normalisiere_tag
from jarvis.core.uhr import Uhr

log = logging.getLogger("jarvis.gk")

ART = "tagpflege"
ERLAUBTE_OPERATIONEN = ("tag_synonym", "tag_bereich")
TAGS_MAX = 200           # Tags im Auftrag (die häufigsten)
MIN_TAGS = 2             # unter zwei Tags gibt es nichts zusammenzuführen
SELTEN_TAGE = 60
STAND_SCHLUESSEL = "tagpflege"
_ZUSTAENDE = ("kandidat", "aktiv", "ruhend", "fest")


def _bereich_ok(wert: object) -> bool:
    return isinstance(wert, str) and re.fullmatch(r"[a-z0-9äöüß-]{1,40}", wert) is not None


def _thema_ok(wert: object) -> bool:
    return isinstance(wert, str) and re.fullmatch(r"memory_[a-z0-9äöüß_-]{1,80}", wert) is not None


def _normal(name: object) -> bool:
    return isinstance(name, str) and normalisiere_tag(name) == [name]


class Tagpflege:
    def __init__(self, wurzel, uhr: Uhr, schreiber: Schreiber, auftraege: Auftragsordner) -> None:
        self._wurzel = wurzel
        self._uhr = uhr
        self._schreiber = schreiber
        self._auftraege = auftraege

    def _stand(self) -> dict:
        wert = self._schreiber.stand_wert(STAND_SCHLUESSEL)
        return wert if isinstance(wert, dict) else {}

    def taeglich(self) -> bool:
        """Markiert seltene Tags und legt höchstens einen Auftrag je Tag ab; ``True``, wenn einer entstanden ist.
        Derselbe Registerstand erzeugt keinen zweiten Auftrag (Prüfsumme in ``.gk/stand.json``)."""
        jetzt = self._uhr.jetzt()
        heute = jetzt.date()
        tag = heute.isoformat()
        register = TagRegister(self._wurzel / "brain", self._uhr)
        daten = register.lese()
        self._markiere_seltene(daten["tags"], heute)
        stand = self._stand()
        if stand.get("tag") == tag:
            return False
        tags = [{"tag": n, "status": e.get("status"), "anzahl": int(e.get("anzahl") or 0),
                 "zuletzt": e.get("zuletzt"), "bereich": e.get("bereich") if _bereich_ok(e.get("bereich")) else None,
                 "synonyme": [s for s in e.get("synonyme") or () if _normal(s)],
                 "thema": e.get("thema") if _thema_ok(e.get("thema")) else None}
                for n, e in daten["tags"].items() if e.get("status") in _ZUSTAENDE and _normal(n)]
        tags = sorted(tags, key=lambda t: (-t["anzahl"], t["tag"]))[:TAGS_MAX]
        if len(tags) < MIN_TAGS:
            return False
        bereiche = [b for b in register.bereiche() if _bereich_ok(b)]
        summe = hashlib.sha256(json.dumps([tags, bereiche], ensure_ascii=False, sort_keys=True,
                                          separators=(",", ":")).encode("utf-8")).hexdigest()
        if stand.get("pruefsumme") == summe:
            return False
        nr = self._auftraege.naechste_nr(tag, TAGPFLEGE_AB_NR)
        auftrag = {"id": f"{tag}-{nr}", "art": ART, "ts": jetzt.isoformat(), "tag": tag, "nr": nr, "tags": tags,
                   "bereiche": bereiche, "pruefsumme": summe}
        try:
            abgelegt = self._auftraege.lege_ab(auftrag)
        except OSError as exc:
            log.error("Tagpflege nicht abgelegt: %s", type(exc).__name__)
            return False
        if not abgelegt:
            return False
        self._schreiber.stand_setze(STAND_SCHLUESSEL, {**stand, "pruefsumme": summe, "tag": tag})
        return True

    def _markiere_seltene(self, tags: dict, heute: date) -> None:
        """Vorschlag in ``_eingang/`` je selten genutztem Tag (einmal); das Register bleibt unberührt."""
        gemeldet = self._stand().get("selten")
        gemeldet = [str(t) for t in gemeldet] if isinstance(gemeldet, list) else []
        neu = []
        for name, e in sorted(tags.items()):
            if e.get("status") not in ("kandidat", "aktiv", "ruhend") or not _normal(name) or name in gemeldet:
                continue
            try:
                ungenutzt = (heute - date.fromisoformat(str(e.get("zuletzt")))).days
            except ValueError:
                continue
            if ungenutzt >= SELTEN_TAGE:
                neu.append(name)
        if not neu:
            return
        try:
            with self._schreiber.lauf() as lauf:
                for name in neu:
                    lauf.vorschlag_ablegen("tag_selten", {"tag": name},
                                           f"seit mindestens {SELTEN_TAGE} Tagen ohne Vorkommen")
        except Exception as exc:  # die Pflege ist nachrangig; ein belegter Schreiber macht es morgen noch einmal
            log.error("Seltene Tags nicht markiert: %s", type(exc).__name__)
            return
        self._schreiber.stand_setze(STAND_SCHLUESSEL, {**self._stand(), "selten": [*gemeldet, *neu]})
