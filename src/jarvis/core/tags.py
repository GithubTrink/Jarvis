"""Tag-Normalform und Tag-Register (TASK-114, ARCH-055, Konzept §8.3, §8.4).

Der **Kern** erzwingt die Normalform (nicht der Prompt), liest das Register ``<brain>/.gk/tags.json`` ohne Sperre und
hängt Zähler und Kandidaten nur an ``<brain>/.gk/tag-zugang.jsonl`` an (atomar, ein Schreibaufruf je Zeile); das
Zusammenführen ins Register macht später der Arbeiter. ``wende_zugang_an`` und ``pflege_status`` sind die dafür
vorgesehenen Regeln als reine Funktionen (Kandidat → aktiv, aktiv → ruhend, ruhend → aktiv; ``fest`` ändert der
Kern nie).

Sicherheit: Gesperrte Muster (Schlüssel-ähnliche Zeichenfolgen, E-Mail-Adressen, Telefonnummern, reine Zahlen) und
alles, was der Schwärzer ändert, werden verworfen. Neue Bereiche (oberste Ebene außerhalb des Startvorrats und der
vom Menschen bestätigten Bereiche) werden vom Kern nie aktiv und nie angelegt; Vorschläge stehen im Feld
``bereich_vorschlaege``.
"""

from __future__ import annotations

import copy
import json
import logging
import os
import re
import unicodedata
from collections.abc import Iterable, Mapping
from datetime import date, datetime
from pathlib import Path

from jarvis.core.uhr import Uhr
from jarvis.sec.schwaerzung import Schwaerzer

log = logging.getLogger("jarvis.tags")

START_BEREICHE = ("technik", "haushalt", "familie", "gesundheit", "arbeit", "freizeit", "finanzen", "projekt", "jarvis")
AUSNAHMEN = {"c++": "cpp", "c#": "csharp", "f#": "fsharp"}
TAG_MIN, TAG_MAX = 2, 40
JE_WORTWECHSEL, NEUE_JE_WORTWECHSEL = 5, 2
VORRAT_GROESSE = 60
KANDIDAT_VORKOMMEN = 3
RUHEND_NACH_TAGEN = 90
STATUS = ("kandidat", "aktiv", "ersetzt", "ruhend", "fest")

_SCHLUESSEL = re.compile(
    r"(?:^|[^a-z])(?:sk|pk|rk)-[a-z0-9_-]{8,}|ghp_|gho_|ghs_|ghu_|github_pat_|xox[abprs]-|akia[0-9a-z]{12,}|"
    r"eyj[a-z0-9_-]{8,}|-----begin|bearer\s")
MAX_ZIFFERN = 7  # ab so vielen Ziffern ist ein Tag gesperrt
ZWISCHENSPEICHER_MAX = 8  # eingefrorene Vorräte im Speicher (je Abschnitt einer)


def _gesperrt(roh: str) -> bool:
    """Schlüssel-ähnlich, E-Mail-Adresse oder Telefonnummer (auf dem rohen, kleingeschriebenen Wert)."""
    if "@" in roh or _SCHLUESSEL.search(roh):
        return True
    if sum(c.isdigit() for c in roh) >= MAX_ZIFFERN:  # Telefonnummern auch mit Wort davor (TASK-140)
        return True
    ohne_trenner = roh.replace(" ", "")
    if re.fullmatch(r"[a-z0-9_]{20,}", ohne_trenner) and any(c.isdigit() for c in ohne_trenner) and any(
            c.isalpha() for c in ohne_trenner):
        return True
    return re.fullmatch(r"[0-9a-f]{32,}", ohne_trenner) is not None


def _segment(text: str) -> str:
    text = re.sub(r"[\s_]+", "-", text)
    text = "".join(c for c in text if c.isalnum() or c == "-")
    return re.sub(r"-{2,}", "-", text).strip("-")


def _gueltig(tag: str) -> bool:
    return TAG_MIN <= len(tag) <= TAG_MAX and any(c.isalpha() for c in tag)


def normalisiere_tag(roh: str, ausnahmen: Mapping[str, str] | None = None) -> list[str]:
    """Normalform nach Konzept §8.3; ein roher Wert kann zwei Tags ergeben (``a/b/c`` → ``a/b`` und ``c``)."""
    ausnahmen = AUSNAHMEN if ausnahmen is None else ausnahmen
    text = unicodedata.normalize("NFC", str(roh)).strip().lower().lstrip("#")
    if not text or _gesperrt(text):
        return []
    text = ausnahmen.get(text, text)
    if _gesperrt(text.lower()):  # auch der Ersatzwert läuft durch die Sperre (SEC-F-40)
        return []
    segmente = [s for s in (_segment(teil) for teil in text.split("/")) if s]
    if not segmente:
        return []
    kandidaten = ["/".join(segmente[:2]), *segmente[2:]]
    return [tag for tag in kandidaten if _gueltig(tag)]


NOTFALL_TAG = "allgemein"
_STOPP_TEXT = (
        "aber alle allem allen aller alles also auch dass dann dazu dein deine dem den der des die dies diese "
        "diesem diesen dieser dieses doch dort durch eine einem einen einer eines einfach einmal erst etwas "
        "euch gibt habe haben hast hier ihre ihrem ihren ihrer immer jede jeden jeder jedes kann kannst kein "
        "keine man mehr mein meine mich mir mit nach nicht noch nur oder ohne sich sehr sein seine sind soll "
        "sollte über unter viel vom von vor wann war waren warum was weil wenn werden wie wieder wird wirst "
        "wollen worden würde zum zur zwischen ich du er sie es wir ihr nein ja gut ganz jetzt schon bitte "
        "danke gerne heute morgen gestern hallo "
)
_STOPPWOERTER = frozenset(_STOPP_TEXT.split())
_WORT = re.compile(r"[^\W\d_][\w-]{3,}", re.UNICODE)


def lokale_tags(thema: str, text: str, hoechstens: int = 4) -> list[str]:
    """Rückfall ohne Modell (T4): Thema und die häufigsten Schlüsselwörter der Antwort (Rohwerte, unnormalisiert)."""
    zaehler: dict[str, int] = {}
    for treffer in _WORT.finditer(text.lower()):
        wort = treffer.group(0).strip("-")
        if wort not in _STOPPWOERTER and len(wort) >= 4:
            zaehler[wort] = zaehler.get(wort, 0) + 1
    woerter = sorted(zaehler, key=lambda w: (-zaehler[w], list(zaehler).index(w)))[:hoechstens]
    return [*([thema] if thema.strip() else []), *woerter]


def bereich_ok(tag: str, bereiche: Iterable[str]) -> bool:
    """Tags mit Schrägstrich brauchen einen bekannten Bereich; Tags ohne Ebene haben keinen."""
    return "/" not in tag or tag.split("/", 1)[0] in set(bereiche)


def _bereiche_aus(daten: Mapping) -> tuple[str, ...]:
    bestaetigt = daten.get("bereiche")
    extra = [b for b in bestaetigt if isinstance(b, str)] if isinstance(bestaetigt, list) else []
    return tuple(dict.fromkeys([*START_BEREICHE, *extra]))


def _ganzzahl(wert: object) -> bool:
    return isinstance(wert, int) and not isinstance(wert, bool)


def _eintrag_ok(e: Mapping) -> bool:
    """Typprüfung je Feld; ein Eintrag mit falschen Typen wird beim Lesen verworfen (TASK-140)."""
    syn = e.get("synonyme")
    return (isinstance(e.get("status", ""), str)
            and (syn is None or (isinstance(syn, list) and all(isinstance(x, str) for x in syn)))
            and (e.get("anzahl") is None or _ganzzahl(e["anzahl"]))
            and all(e.get(f) is None or isinstance(e[f], str)
                    for f in ("erst", "zuletzt", "thema", "quelle", "bereich", "ersetzt_durch")))


_BEREICH = re.compile(r"[a-z0-9äöüß-]{1,40}")  # wie ``Schreiber._pruefe_bereich``
_THEMA = re.compile(r"memory_[a-z0-9äöüß_-]{1,80}")
SPALTEN = ("Tag", "Bereich", "Status", "Thema", "Synonyme", "Anzahl", "zuletzt", "Notiz")
NOTIZ_MAX = 200


def _zelle(wert: object) -> str:
    """Zelle der Übersicht: ein Text ohne Zeilenumbruch und Zellentrenner, Markierungen maskiert, begrenzt."""
    text = " ".join(str(wert or "").replace("|", "/").split())
    return text.replace("<", "‹").replace(">", "›").replace("[", "(").replace("]", ")")[:NOTIZ_MAX]


def lese_handaenderungen(text: str, bekannt: Iterable[str]) -> tuple[dict[str, str], set[str]]:
    """Was der Mensch in ``Tags.md`` ändern darf: ``({Tag: Notiz}, {Tags mit Status fest})``. Nur Zeilen zu Tags des
    Registers (``bekannt``) zählen; alles andere (erfundene Tags, andere Spalten) gilt nicht."""
    bekannt = set(bekannt)
    notizen: dict[str, str] = {}
    fest: set[str] = set()
    for zeile in text.splitlines():
        if not zeile.startswith("| ") or zeile.startswith("|---"):
            continue
        zellen = [z.strip() for z in zeile.strip().strip("|").split("|")]
        if len(zellen) < len(SPALTEN) or zellen[0] not in bekannt:
            continue
        if notiz := _zelle("/".join(zellen[len(SPALTEN) - 1:])):
            notizen[zellen[0]] = notiz
        if zellen[2].lower() == "fest":
            fest.add(zellen[0])
    return notizen, fest


def tabellenzellen(e: Mapping) -> tuple[str, str, str]:
    """Bereich, Synonyme und Anzahl eines Registereintrags, wie sie in ``Tags.md`` stehen (Spalten, die der Mensch nicht
    ändert; TASK-162)."""
    return (_zelle(e.get("bereich")), ", ".join(_zelle(s) for s in e.get("synonyme") or ()),
            str(e.get("anzahl", 0)))


def lese_tabellenzellen(text: str, bekannt: Iterable[str]) -> dict[str, tuple[str, str, str]]:
    """Bereich, Synonyme und Anzahl je Tag aus ``Tags.md`` (nur Tags des Registers, ``bekannt``)."""
    bekannt = set(bekannt)
    zellen_je_tag: dict[str, tuple[str, str, str]] = {}
    for zeile in text.splitlines():
        if not zeile.startswith("| ") or zeile.startswith("|---"):
            continue
        zellen = [z.strip() for z in zeile.strip().strip("|").split("|")]
        if len(zellen) >= len(SPALTEN) and zellen[0] in bekannt:
            zellen_je_tag[zellen[0]] = (zellen[1], zellen[4], zellen[5])
    return zellen_je_tag


def _normalname(name: str) -> bool:
    """Nur Namen in Normalform gelangen in Vorrat und Übersicht (nie Zeilenumbrüche oder Anweisungstext)."""
    return normalisiere_tag(name) == [name]


def _synonyme(daten: Mapping) -> dict[str, str]:
    zuordnung: dict[str, str] = {}
    for name, e in daten.get("tags", {}).items():
        for syn in e.get("synonyme") or ():
            zuordnung.setdefault(str(syn), name)
    return zuordnung


def _tag_tag(ts: str) -> str:
    try:
        return datetime.fromisoformat(ts).date().isoformat()
    except ValueError:
        return ts[:10]


def pflege_status(daten: Mapping, heute: date) -> dict:
    """Zeitabhängige Übergänge: Kandidat → aktiv, aktiv → ruhend; ``fest`` und ``ersetzt`` bleiben unberührt."""
    neu = copy.deepcopy(dict(daten))
    bereiche = _bereiche_aus(neu)
    for name, e in neu.get("tags", {}).items():
        status = e.get("status")
        if status == "kandidat":
            if bereich_ok(name, bereiche) and e.get("anzahl", 0) >= KANDIDAT_VORKOMMEN and e.get("erst") != e.get(
                    "zuletzt"):
                e["status"] = "aktiv"
        elif status == "aktiv":
            try:
                ungenutzt = (heute - date.fromisoformat(str(e.get("zuletzt")))).days
            except ValueError:
                continue
            if ungenutzt >= RUHEND_NACH_TAGEN:
                e["status"] = "ruhend"
    return neu


def wende_zugang_an(daten: Mapping, zeilen: Iterable[Mapping], heute: date) -> dict:
    """Führt Zugangszeilen (``ts``, ``tag``, ``quelle``) in ein Register zusammen (reine Funktion, für den Arbeiter)."""
    neu = copy.deepcopy(dict(daten))
    neu.setdefault("schema", 1)
    eintraege = neu.setdefault("tags", {})
    synonyme = _synonyme(neu)
    for zeile in sorted(zeilen, key=lambda z: str(z.get("ts", ""))):
        name = synonyme.get(str(zeile.get("tag")), str(zeile.get("tag")))
        tag_datum = _tag_tag(str(zeile.get("ts", "")))
        e = eintraege.get(name)
        if e is None:
            e = eintraege[name] = {"status": "kandidat", "synonyme": [], "thema": None, "erst": tag_datum,
                                   "zuletzt": tag_datum, "anzahl": 0, "quelle": zeile.get("quelle", "dialog")}
        if e.get("status") in ("fest", "ersetzt"):
            continue
        e["anzahl"] = e.get("anzahl", 0) + 1
        e["erst"] = min(str(e.get("erst") or tag_datum), tag_datum)
        e["zuletzt"] = max(str(e.get("zuletzt") or tag_datum), tag_datum)
        if e.get("status") == "ruhend":
            e["status"] = "aktiv"
    return pflege_status(neu, heute)


class TagRegister:
    """Kernseite des Tag-Registers (ARCH-055): lesen, normalisieren, zählen, Vorrat, Übersicht."""

    def __init__(self, brain: Path, uhr: Uhr, schwaerzer: Schwaerzer | None = None) -> None:
        self._brain = Path(brain)
        self._uhr = uhr
        self._schwaerzer = schwaerzer or Schwaerzer()
        self._eingefroren: dict[str, str] = {}

    @property
    def _gk(self) -> Path:
        return self._brain / ".gk"

    # ── Lesen ───────────────────────────────────────────────────

    def lese(self) -> dict:
        """Das Register ohne Sperre; fehlt es oder ist es unlesbar, ist es leer (Schema 1)."""
        try:
            daten = json.loads((self._gk / "tags.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            daten = None
        if not isinstance(daten, dict) or not isinstance(daten.get("tags"), dict):
            return {"schema": 1, "tags": {}}
        daten["tags"] = {str(k): v for k, v in daten["tags"].items() if isinstance(v, dict) and _eintrag_ok(v)}
        ausn = daten.get("ausnahmen")
        if "ausnahmen" in daten and not (isinstance(ausn, dict) and all(
                isinstance(k, str) and isinstance(v, str) for k, v in ausn.items())):
            del daten["ausnahmen"]  # falsch typisiert: verwerfen, Anfrage läuft (SEC-F-39)
        daten.setdefault("schema", 1)
        return daten

    def lese_zugang(self) -> list[dict]:
        try:
            zeilen = (self._gk / "tag-zugang.jsonl").read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        aus = []
        for zeile in zeilen:
            try:
                d = json.loads(zeile)
            except ValueError:
                continue
            if isinstance(d, dict):
                aus.append(d)
        return aus

    def bereiche(self) -> tuple[str, ...]:
        """Startvorrat plus die vom Menschen bestätigten Bereiche (nie Vorschläge)."""
        return _bereiche_aus(self.lese())

    def loese_auf(self, tag: str, daten: Mapping | None = None) -> str:
        return _synonyme(self.lese() if daten is None else daten).get(tag, tag)

    # ── Normalisieren ───────────────────────────────────────────

    def bereite_auf(self, rohe: Iterable[str]) -> list[str]:
        """Roh → Normalform, Synonyme aufgelöst, gesperrte Muster verworfen, höchstens 5 und 2 neue je Wortwechsel."""
        daten = self.lese()
        eigene = {k: v for k, v in (daten.get("ausnahmen") or {}).items() if self._schwaerzer.schwaerze(v) == v}
        ausnahmen = {**AUSNAHMEN, **eigene}
        synonyme, bekannt = _synonyme(daten), daten["tags"]
        ergebnis: list[str] = []
        neue = 0
        for roh in rohe:
            if not isinstance(roh, str) or self._schwaerzer.schwaerze(roh) != roh:
                continue
            for tag in normalisiere_tag(roh, ausnahmen):
                tag = synonyme.get(tag, tag)
                if tag in ergebnis:
                    continue
                if tag not in bekannt:
                    if neue >= NEUE_JE_WORTWECHSEL:
                        continue
                    neue += 1
                ergebnis.append(tag)
                if len(ergebnis) >= JE_WORTWECHSEL:
                    return ergebnis
        return ergebnis

    def bereite_lokal_auf(self, thema: str, text: str) -> list[str]:
        """Lokaler Rückfall: Tags aus Thema und Schlüsselwörtern; mindestens ein Tag (``allgemein``)."""
        return self.bereite_auf(lokale_tags(thema, text)) or [NOTFALL_TAG]

    # ── Zählen (nur Anhang) ─────────────────────────────────────

    def zaehle(self, tags: Iterable[str], quelle: str = "dialog") -> None:
        """Hängt je Tag eine Zeile an ``tag-zugang.jsonl`` an; das Register selbst schreibt der Kern nie."""
        jetzt = self._uhr.jetzt().isoformat()
        daten = "".join(json.dumps({"ts": jetzt, "tag": t, "quelle": quelle}, ensure_ascii=False) + "\n"
                        for t in tags).encode("utf-8")
        if not daten:
            return
        try:
            self._gk.mkdir(parents=True, exist_ok=True)
            fd = os.open(self._gk / "tag-zugang.jsonl", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(fd, daten)  # ein Aufruf: bei O_APPEND und kleinen Zeilen ohne Vermischung
            finally:
                os.close(fd)
        except OSError as exc:
            log.error("Tag-Zugang nicht gespeichert: %s", type(exc).__name__)

    # ── Vorrat für den Prompt ───────────────────────────────────

    def vorrat(self, abschnitt: str) -> str:
        """Die häufigsten 60 aktiven und festen Tags als eine Zeile; je Abschnitt eingefroren (Zwischenspeicher)."""
        if abschnitt not in self._eingefroren:
            while len(self._eingefroren) >= ZWISCHENSPEICHER_MAX:
                del self._eingefroren[next(iter(self._eingefroren))]  # ältester Abschnitt zuerst
            daten = self.lese()
            bereiche = _bereiche_aus(daten)
            wahl = [(-int(e.get("anzahl") or 0), name) for name, e in daten["tags"].items()
                    if e.get("status") in ("aktiv", "fest") and bereich_ok(name, bereiche) and _normalname(name)]
            self._eingefroren[abschnitt] = ", ".join(name for _, name in sorted(wahl)[:VORRAT_GROESSE])
        return self._eingefroren[abschnitt]

    # ── Übersicht Tags.md ───────────────────────────────────────

    def uebersicht(self, notizen: Mapping[str, str] | None = None) -> str:
        """Lesbare, deterministische Übersicht (kein Zeitstempel); Spalten Tag, Bereich, Status, Thema, Synonyme,
        Anzahl, zuletzt und Notiz. ``notizen`` (Tag → Text): Handnotizen des Menschen aus der letzten Fassung."""
        notizen = notizen or {}
        daten = self.lese()
        zeilen = ["---", "typ: tag-uebersicht", "verwaltet: jarvis", "schema: 1", "---", "# Tags", "",
                  "Diese Übersicht wird aus `.gk/tags.json` erzeugt und ist nicht von Hand zu pflegen, außer in der "
                  "Spalte „Notiz“ und mit dem Status `fest`; Änderungen anderer Spalten werden nicht "
                  "übernommen, sondern als Vorschlag in `_eingang/` abgelegt.", "",
                  "Bereiche: " + ", ".join(b for b in _bereiche_aus(daten) if _BEREICH.fullmatch(b)), ""]
        for status, titel in (("fest", "Feste Tags"), ("aktiv", "Aktive Tags"), ("kandidat", "Kandidaten"),
                              ("ruhend", "Ruhende Tags"), ("ersetzt", "Ersetzte Tags")):
            eintraege = sorted((n, e) for n, e in daten["tags"].items() if e.get("status") == status and _normalname(n))
            if not eintraege:
                continue
            zeilen += [f"## {titel}", "", "| " + " | ".join(SPALTEN) + " |", "|" + "---|" * len(SPALTEN)]
            for name, e in eintraege:
                thema = f"[[{e['thema']}]]" if isinstance(e.get("thema"), str) and _THEMA.fullmatch(e["thema"]) else ""
                ber, syn, anzahl = tabellenzellen(e)
                zeilen.append(f"| {name} | {ber} | {status} | {thema} | {syn} | "
                              f"{anzahl} | {_zelle(e.get('zuletzt'))} | {_zelle(notizen.get(name))} |")
            zeilen.append("")
        vorschlaege = daten.get("bereich_vorschlaege")
        if isinstance(vorschlaege, dict) and vorschlaege:
            zeilen += ["## Vorgeschlagene Bereiche (warten auf Bestätigung)", ""]
            zeilen += [f"- {name}" for name in sorted(vorschlaege) if _normalname(name)]
            zeilen.append("")
        return "\n".join(zeilen).rstrip("\n") + "\n"
