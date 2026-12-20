"""Auslöser der Regeln aus Konzept §9.9 (TASK-125): rechnerisch ermittelt, dem Planer des Auftrags ``themenpflege``
als Hinweis mitgegeben – nur mit Titeln, Dateinamen (Stämmen) und Zahlen, nie mit Faktentexten.

- Teilen: mehr als 6000 Zeichen oder mehr als 40 Fakten **und** eine Teilgruppe von mindestens 8 Abschnitten (größte
  Statistik-Gruppe, deren Tags eine echte Teilmenge der Tags des Themas sind).
- Zusammenführen: Tag-Ähnlichkeit (Jaccard) ≥ 0,6 und beide Themen unter 10 Fakten, oder überschneidende
  Titel/``aliases``.
- Archivieren: 180 Tage ohne neue Quelle (``aktualisiert`` des Themas); ``fest``-Themen nie.
- Zwischenebene: mehr als 12 Themen je Bereich (erstes Segment des ersten Tags).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from jarvis.core.gedaechtnis_schreiber import THEMEN, _kopf, _kopf_wert
from jarvis.core.themen import Thema
from jarvis.gk.statistik import Gruppe

TEILEN_ZEICHEN = 6000
TEILEN_FAKTEN = 40
TEILGRUPPE_MIN = 8
AEHNLICHKEIT_MIN = 0.6
KLEIN_FAKTEN = 10        # „beide Themen unter 10 Fakten“
ARCHIV_TAGE = 180
BEREICH_THEMEN_MAX = 12
HINWEISE_JE_REGEL = 10   # Obergrenze je Regel, damit der Auftrag klein bleibt
ANKER_JE_THEMA = 100     # Obergrenze der Faktanker je Thema im Auftrag (TASK-160)
STAMM_FORM = re.compile(r"memory_[a-z0-9äöüß_-]+")   # Form des Dateinamens, wie ihn der Schreiber annimmt
ANKER_FORM = re.compile(r"f-[0-9a-f]{6}")
_FAKTZEILE = re.compile(r"- .+ \^(f-[0-9a-f]{6})\s*$")


@dataclass(frozen=True)
class Auswahl:
    stamm: str
    titel: str
    tags: tuple[str, ...]
    aliases: tuple[str, ...]
    zeichen: int
    fakten: int
    fest: bool
    tage_ohne_quelle: int
    anker: tuple[str, ...] = ()   # Faktanker (nur ``f-…``, nie Text); TASK-160


def _namen(t: Auswahl) -> set[str]:
    return {n.casefold().strip() for n in (t.titel, *t.aliases) if n.strip()}


def _aehnlichkeit(a: Auswahl, b: Auswahl) -> float:
    x, y = set(a.tags), set(b.tags)
    return len(x & y) / len(x | y) if x | y else 0.0


def berechne_hinweise(themen: Sequence[Auswahl], gruppen: Sequence[Gruppe]) -> list[dict]:
    """Hinweise zu Teilen, Zusammenführen, Archivieren und Zwischenebene; deterministisch sortiert."""
    hinweise: list[dict] = []
    for t in sorted(themen, key=lambda x: x.stamm):
        if t.zeichen > TEILEN_ZEICHEN or t.fakten > TEILEN_FAKTEN:
            teil = max((g.abschnitte for g in gruppen if g.tags and set(g.tags) < set(t.tags)), default=0)
            if teil >= TEILGRUPPE_MIN:
                hinweise.append({"regel": "teilen", "thema": t.titel, "stamm": t.stamm, "zeichen": t.zeichen,
                                 "fakten": t.fakten, "teilgruppe": teil})
    ordnung = sorted(themen, key=lambda x: x.stamm)
    for i, a in enumerate(ordnung):
        for b in ordnung[i + 1:]:
            if a.fest or b.fest:
                continue
            aehnlich = _aehnlichkeit(a, b)
            ueberschneidung = bool(_namen(a) & _namen(b))
            if ueberschneidung or (aehnlich >= AEHNLICHKEIT_MIN and a.fakten < KLEIN_FAKTEN
                                   and b.fakten < KLEIN_FAKTEN):
                hinweise.append({"regel": "zusammenfuehren", "themen": [a.titel, b.titel],
                                 "staemme": [a.stamm, b.stamm], "aehnlichkeit": round(aehnlich, 2)})
    for t in ordnung:
        if not t.fest and t.tage_ohne_quelle >= ARCHIV_TAGE:
            hinweise.append({"regel": "archivieren", "thema": t.titel, "stamm": t.stamm, "tage": t.tage_ohne_quelle})
    je_bereich: dict[str, int] = {}
    for t in ordnung:
        if t.tags:
            bereich = t.tags[0].split("/", 1)[0]
            je_bereich[bereich] = je_bereich.get(bereich, 0) + 1
    for bereich, anzahl in sorted(je_bereich.items()):
        if anzahl > BEREICH_THEMEN_MAX:
            hinweise.append({"regel": "zwischenebene", "bereich": bereich, "themen": anzahl})
    gekappt: list[dict] = []
    for regel in ("teilen", "zusammenfuehren", "archivieren", "zwischenebene"):
        gekappt += [h for h in hinweise if h["regel"] == regel][:HINWEISE_JE_REGEL]
    return gekappt


def auswahl_aus_dateien(wurzel: Path, themen: Sequence[Thema], heute: date) -> list[Auswahl]:
    """Zahlen aus den Themendateien (Zeichen, Fakten, ``fest``, Alter); gelesen wird nur, nie geschrieben."""
    aus: list[Auswahl] = []
    for t in themen:
        if t.status != "aktiv":
            continue
        if STAMM_FORM.fullmatch(t.stamm) is None:
            continue  # Dateiname aus dem Vault ist Datenwert: nur in der erlaubten Form in den Prompt (TASK-152)
        try:
            text = (Path(wurzel) / THEMEN / f"{t.stamm}.md").read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        fakten = text.partition("\n## Fakten\n")[2].split("\n## ", 1)[0]
        try:
            alter = (heute - date.fromisoformat(t.aktualisiert)).days
        except ValueError:
            alter = 0
        anker = [m.group(1) for z in fakten.splitlines() if (m := _FAKTZEILE.match(z))]
        fest = _kopf_wert(_kopf(text), "fest") in ("true", "yes", "ja", "1", "on")
        aus.append(Auswahl(t.stamm, t.titel, t.tags, t.aliases, len(text),
                           len(anker), fest, max(0, alter), tuple(anker[:ANKER_JE_THEMA])))
    return aus


def bindung_aus_hinweisen(hinweise: object, themen: Sequence[Thema]) -> dict[str, frozenset]:
    """Bindung des Schreibers an die berechneten Hinweise (SEC-F-61): welche Themen (Stämme) archiviert oder geteilt und
    welche Paare zusammengeführt werden dürfen. Zugeordnet wird über den Dateinamen (Stamm) im Hinweis, nie über den
    Titel (SEC-F-67: Titel sind nicht eindeutig, z. B. „(entfernt)“). Hinweise ohne Stamm, mit unbekanntem Stamm und
    fremde Hinweise bleiben ohne Wirkung; ohne Hinweis ist die Bindung leer."""
    aktiv = {t.stamm for t in themen if t.status == "aktiv"}
    teilen: set[str] = set()
    archivieren: set[str] = set()
    paare: set[frozenset[str]] = set()
    for h in hinweise if isinstance(hinweise, list) else ():
        if not isinstance(h, dict):
            continue
        regel = h.get("regel")
        if regel in ("teilen", "archivieren") and isinstance(h.get("stamm"), str) and h["stamm"] in aktiv:
            (teilen if regel == "teilen" else archivieren).add(h["stamm"])
        elif regel == "zusammenfuehren" and isinstance(h.get("staemme"), list) and len(h["staemme"]) == 2:
            a, b = h["staemme"]
            if isinstance(a, str) and isinstance(b, str) and a != b and a in aktiv and b in aktiv:
                paare.add(frozenset({a, b}))
    bindung = {"teilen": frozenset(teilen), "archivieren": frozenset(archivieren),
               "zusammenfuehren": frozenset(paare)}
    return {k: v for k, v in bindung.items() if v}
