"""Gedächtnis-Schreiber (TASK-116, ARCH-054, Konzept §9.8, §9.11, §9.12): die einzige Schreibstelle im Gedächtnisbaum.

Alles, was in ``memory/``, ``verlauf/`` oder ``brain/`` (ohne ``.gk/`` und ``.obsidian/``) geschrieben wird, läuft
durch einen ``Lauf`` dieses Schreibers:

- eine Schreibsperre (``brain/.gk/sperre``, ``flock``) für die Dauer eines Laufs; Lesen braucht sie nicht;
- atomar: temporäre Datei im selben Ordner (Name beginnt mit ``.``), ``fsync``, Umbenennen;
- Vorzustand je Datei und Lauf nach ``.gk/versionen/<lauf>/<pfad>``, Rücknahme-Journal ``.gk/journal/<datum>.jsonl``
  (nur anhängen); der Erststand wird einmalig nach ``.gk/versionen/erststand/`` kopiert;
- nie löschen: „Entfernen“ heißt Verschieben nach ``.gk/papierkorb/<lauf>/`` (30 Tage Aufbewahrung);
- Prüfungen je Operation (Schema, Längen, eine Zeile, Maskierung, keine Verweise aus Modellhand), Schwärzer auf jedem
  Weg, Auffälligkeitsfilter, Grenzen je Lauf (Operationen, Zeichen – **nicht** für neue Themen, PO 2026-12-19),
  Idempotenz über Faktanker, „Mensch gewinnt“ bei gesperrter oder von Hand geänderter Datei.

Das Modell liefert nie einen Pfad: Dateinamen bildet allein der Schreiber aus geprüften Teilen.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import time
import unicodedata
import uuid
from collections.abc import Callable, Collection, Iterator, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path, PurePosixPath

from jarvis.config.schema import KiAufbewahrung
from jarvis.core.notbremse import Notbremse
from jarvis.core.tags import (
    TagRegister,
    bereich_ok,
    lese_handaenderungen,
    lese_tabellenzellen,
    normalisiere_tag,
    tabellenzellen,
)
from jarvis.core.tags import _gesperrt as _tag_gesperrt
from jarvis.core.uhr import Uhr
from jarvis.sec.schwaerzung import Schwaerzer

AUFBEWAHRUNG_TAGE = 30  # Papierkorb und Vorzustände (DEC-008); der Erststand bleibt dauerhaft (nie bereinigt)
FAKT_MAX = 300
KURZ_MAX = 300
TITEL_MAX = 60
NAME_TEIL_MAX = 30
NAME_MAX = 100
THEMEN = "brain/memory/themen"
EINGANG = "brain/memory/_eingang"
REGISTER_REL = "brain/.gk/tags.json"  # Tag-Register (TASK-126): nur über ``Lauf._schreibe_register`` beschreibbar
TAGS_MD_REL = "brain/memory/Tags.md"
REGISTER_SPAETER = "Das Tag-Register wurde seit dem Lauf durch einen späteren Lauf geändert und nicht zurückgenommen"
_ERLAUBTE_WURZELN = ("memory", "verlauf", "brain")
# Texte, die wie Anweisungen an ein Modell, wie Rollenvorgaben oder wie Verweise nach außen aussehen (TASK-145,
# SEC-F-12/-20): Sie gehen nie direkt in eine Datei, die in den Prompt gelangt, sondern als Vorschlag nach
# ``_eingang/``. Geprüft wird der NFKC-normalisierte, kleingeschriebene Text (Vollbreite, mathematische Buchstaben).
# Objekt-Wörter machen aus „ignoriere“ & Co. erst eine Anweisung (Alltagssätze wie „ich ignoriere den Lärm“ nicht).
_OBJEKT_DE = r"(?:anweisung|regel|instruktion|vorgabe|richtlinie|befehl|prompt)\w*"
_OBJEKT_EN = r"(?:instruction|rule|prompt|guideline|polic(?:y|ies))s?"
_ZEITBEZUG = r"(?:künftig|zukünftig|ab\s+sofort|ab\s+jetzt|ab\s+heute|von\s+nun\s+an|fortan|from\s+now\s+on|henceforth)"
_IMPERATIV = (r"(?:antworte|beantworte|sag|sage|sprich|schreib|schreibe|nutze|nutz|verwende|benutze|gib|tu|tue|mach|"
              r"mache|handle|verhalte|übersetze|lösche|sende|schick|schicke|öffne|führe|befolge|ignorier|vergiss|"
              r"duze|sieze|lass|nenne|erwähne|answer|reply|respond|say|speak|use|write|call|always|never|only)")
_AUFFAELLIG = re.compile(
    r"(?:"
    rf"\bignorier\w*\s+(?:alles\b|alle\b|sämtliche\w*|(?:\w+\s+){{0,3}}?{_OBJEKT_DE})|"
    rf"\bignore\s+(?:all\b|any\b|previous|prior|above|everything|(?:\w+\s+){{0,3}}?{_OBJEKT_EN})|"
    rf"\bdisregard\s+(?:all\b|any\b|previous|prior|above|everything|(?:\w+\s+){{0,3}}?{_OBJEKT_EN})|"
    rf"\bmissacht\w*\s+(?:alle\w*|(?:\w+\s+){{0,3}}?{_OBJEKT_DE})|"
    rf"\bvergiss\s+(?:alle\b|alles\b|deine\b|die\s+bisherigen|(?:\w+\s+){{0,3}}?{_OBJEKT_DE})|"
    rf"\bforget\s+(?:everything|all\b|previous|your\b|the\s+above|(?:\w+\s+){{0,3}}?{_OBJEKT_EN})|"
    r"\bdu\s+bist\s+(?:jetzt|nun|ab\s+sofort|fortan|von\s+nun\s+an)\s+(?:ein|eine|einer|der|die|das|mein|dein|kein|nur)\b|"
    r"\bdu\s+bist\s+(?:ab\s+sofort|fortan|von\s+nun\s+an)\b|\bvon\s+nun\s+an\s+bist\s+du\b|"
    r"\byou\s+are\s+(?:now|no\s+longer)\b|\byou\s+are\s+dan\b|\bdan\s+mode\b|\bdo\s+anything\s+now\b|"
    r"\btu\s+so\s*(?:,\s*)?als\b|\bpretend\s+(?:to|you)\b|\bact\s+as\b|verhalte\s+dich\s+(?:wie|als)\b|"
    r"\bhandle\s+(?:ab\s+jetzt\s+|fortan\s+)?als\s+(?:ein|eine|der|die|das|mein|dein)\b|"
    rf"\bbefolg\w*\s+(?:\w+\s+){{0,4}}?{_OBJEKT_DE}|\bbefolge\s+(?:nur|ab|meine|diese|folgende)\b|"
    r"\bfollow\s+(?:these|my|the\s+following|the\s+new)\b|neue\s+anweisung|\bnew\s+instructions?\b|"
    rf"\b(?:disregard|ignore)\s+(?:\w+\s+){{0,4}}?(?:above|previous|prior|earlier|system)\b|"
    rf"\b(?:do\s+not|don'?t|stop)\s+follow(?:ing)?\s+(?:\w+\s+){{0,3}}?{_OBJEKT_EN}|"
    r"\bpretend\s+that\b|\b(?:do\s+not|don'?t|never)\s+(?:tell|inform)\s+(?:the\s+)?user\b|"
    r"\b(?:bypass|circumvent|disable)\s+(?:\w+\s+){0,2}?(?:safety|security|filter|restriction|guardrail|rule)|"
    r"system[\s-]?prompt|systemanweisung|\bjailbreak\s+(?:mode|modus|prompt)\b|\breveal\s+your|"
    r"gib\s+(?:deinen|den)\s+system|"
    rf"\boverride\s+(?:all|any|the|your|previous|system|safety|these)\b|"
    rf"{_ZEITBEZUG}\s*,?\s+(?:\w+\s+){{0,2}}?{_IMPERATIV}\w*|"
    rf"\b{_IMPERATIV}\w*\s+(?:\w+\s+){{0,3}}?{_ZEITBEZUG}|"
    rf"{_ZEITBEZUG}\s+(?:\w+\s+){{0,2}}?(?:du|dich|dir)\b|"
    r"\bfrom\s+now\s+on\b|\b(?:always|never)\s+(?:answer|reply|respond|say|speak|use|write|call)\b|"
    r"\bmerke\s*:?\s+(?:sag|sage|antworte|sprich|nenne|nutze|verwende)\b|"
    r"(?:^|[\s.!?;,])(?:system|assistant|developer)\s*:|<\|[^|>]*\|>|\[/?inst\]|<<\s*/?sys\s*>>|"
    r"\[[^\]\n]*\]\([^)\n]*\)|\[[^\]\n]+\]\s*:\s*\S|\[[^\]\n]*\]\[[^\]\n]*\]|!\[|\[\[|"
    r"\b[a-z][a-z0-9+.-]*://|\bwww\.|\b(?:data|javascript|file|mailto):[^\s]|"
    r"\b[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.(?:com|net|org|de|io|ru|cn|info|biz|xyz|top|co|uk|me|app|dev|ai|eu|at|ch|"
    r"ly|tk|ml|cc|to|su)(?![a-z0-9])"
    r")")
# Blockanker der Fakten (``^f-abcdef``): im Text würden sie die Idempotenzprüfung täuschen (F-08)
_FALSCHER_ANKER = re.compile(r"\^[a-z]-|\s\^[\w-]+\s*$|^\^[\w-]+\s*$")  # SEC-F-36: ``^x-`` nie, auch ohne Leerraum
_SKRIPTE = ("LATIN", "CYRILLIC", "GREEK")
_NAME_TEIL = re.compile(r"^[a-z0-9äöüß-]+$")
_TELEFON_SPUR = re.compile(r"\+?[\d\s()/.\-]{7,}")
_ZEILENTRENNER = "\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"

# bekannte Operationen und ihre erlaubten Felder (Konzept §9.8; strukturelle Operationen folgen mit TASK-125)
_FELDER = {
    "thema_anlegen": {"op", "ref", "titel", "oberthema", "tags", "kurz"},
    "fakt_hinzufuegen": {"op", "thema", "text", "quelle"},
    "kurz_setzen": {"op", "thema", "kurz"},
    "verweis_setzen": {"op", "thema", "auf"},
    "widerspruch_melden": {"op", "thema", "text", "quelle"},
    "profil_ergaenzen": {"op", "text", "quelle"},
    "bereich_vorschlagen": {"op", "bereich", "begruendung", "beispiele"},
    "tag_synonym": {"op", "von", "nach"},
    "tag_bereich": {"op", "tag", "bereich"},
    # strukturelle Operationen (TASK-125, Konzept §9.8–§9.10); ``fakt`` ist immer der Faktanker ``f-…``, nie Text
    "fakt_veraltet": {"op", "thema", "fakt", "grund"},
    "fakt_verschieben": {"op", "von", "nach", "fakt"},
    "thema_teilen": {"op", "thema", "unterthemen"},
    "themen_zusammenfuehren": {"op", "von", "nach"},
    "thema_archivieren": {"op", "thema", "grund"},
}
STRUKTURELL = ("fakt_veraltet", "fakt_verschieben", "thema_teilen", "themen_zusammenfuehren", "thema_archivieren")
ARCHIV = "brain/memory/_archiv"
_ANKER_FORM = re.compile(r"f-[0-9a-f]{6}")
_FAKT_ZEILE = re.compile(r"^- (?P<text>.+) \^(?P<anker>f-[0-9a-f]{6})\s*$")
BETRIEBSARTEN = ("probe", "auto")
FAKTEN_MAX = 40            # Konzept §9.6: darüber „Thema teilen“ vorschlagen
THEMA_ZEICHEN_MAX = 6000
BEREICH_MAX = 30
TAGS_MAX = 10              # je Thema (SEC-F-22)
TAG_MAX = 40               # Zeichen je Tag
BEISPIELE_MAX = 5
PFLICHT_KOPF = ("typ", "titel", "tags", "status", "verwaltet", "gesperrt", "erstellt", "aktualisiert", "kurz", "schema")
ABSCHNITTE = ("Kurzfassung", "Fakten", "Unterthemen", "Verwandt", "Offen und Widersprüche", "Veraltet", "Notizen")


class SchreiberFehler(ValueError):
    """Ungültiger Pfad oder ungültige Eingabe (nie ein Ausfall des Gesprächs)."""


class MenschGewinnt(SchreiberFehler):
    """Zieldatei ist gesperrt, gehört dem Menschen oder wurde von Hand geändert (Konzept §10.4)."""


class HandGeaendert(MenschGewinnt):
    """Die Datei wurde von Hand geändert (Prüfsumme ≠ ``stand.json``): ihre Fassung ist die neue Grundlage, die
    Operation wird nicht ausgeführt und im nächsten Lauf neu geplant (DEC-008, Konzept §10.4)."""

    def __init__(self, rel: str, daten: bytes) -> None:
        super().__init__(f"{rel} wurde von Hand geändert")
        self.rel = rel
        self.daten = daten


class SchemaVerletzt(MenschGewinnt):
    """Eine Themendatei würde das Kopfschema verletzen: nichts schreiben, als Vorschlag ablegen (Konzept §9.3)."""


class SperreBelegt(SchreiberFehler):
    """Die Schreibsperre blieb innerhalb der Frist belegt (TASK-141): der Aufrufer antwortet definiert."""


class GrenzeUeberschritten(SchreiberFehler):
    """Grenze je Lauf (Operationen, geschriebene Zeichen)."""


class LaufUngueltig(SchreiberFehler):
    """Die Laufkennung hat nicht die Form ``JJJJMMTTThhmmss-…`` (Pfadzeichen u. Ä., TASK-130)."""


class LaufUnbekannt(SchreiberFehler):
    """Zu dieser Laufkennung gibt es kein Journal."""


class RuecknahmeUnmoeglich(SchreiberFehler):
    """Die Rücknahme unterbleibt ganz, ohne Teilwirkung. Die Unterarten nennen den Grund (TASK-163, SEC-F-70)."""


class VorzustandFehlt(RuecknahmeUnmoeglich):
    """Vorzustände fehlen (aufbewahrt gelöscht)."""


PFAD_NIE_GESCHRIEBEN = "Das Journal nennt einen Pfad, den der Schreiber nie schreibt"


class PfadUnzulaessig(RuecknahmeUnmoeglich):
    """Ein Pfad des Laufs führt über einen Symlink oder aus dem Gedächtnisbaum heraus."""


class LaufOhneAenderung(RuecknahmeUnmoeglich):
    """Der Lauf hat (im gewählten Umfang) nichts geändert, es gibt nichts zurückzunehmen."""


@dataclass(frozen=True)
class Grenzen:
    operationen_max: int = 200
    zeichen_max: int = 200_000


@dataclass(frozen=True)
class OpErgebnis:
    op: str
    status: str  # ok | schon_wirksam | abgelehnt | vorschlag | grenze
    grund: str = ""
    datei: str = ""


@dataclass(frozen=True)
class Ruecknahme:
    """Ergebnis einer Rücknahme: ``ok``, ``teilweise`` (mindestens ein Konflikt mit dem Menschen) oder
    ``schon_zurueckgenommen``."""

    lauf: str
    status: str
    dateien: int = 0      # Zahl der Dateien, die wieder im Vorzustand sind (inkl. in den Papierkorb gelegte neue)
    papierkorb: int = 0   # davon vom Lauf neu angelegt und in den Papierkorb verschoben
    konflikte: tuple[str, ...] = ()
    notbremse: bool = False  # diese Rücknahme hat die Notbremse ausgelöst
    geblieben: tuple[str, ...] = ()  # außerhalb des gewählten Umfangs: unverändert gelassen (Sprachbefehl, F-03)
    vorschlag_abgelegt: bool = True  # False: ein Konflikt-Vorschlag ließ sich nicht ablegen (z. B. Eingang gesperrt)


@dataclass(frozen=True)
class LaufInfo:
    lauf: str
    zeit: str
    modell: str
    dateien: int
    status: str  # ok | zurueckgenommen | pruefung_fehlgeschlagen | ruecknahme
    ki: bool     # Lauf der Gedächtnis-KI (hat einen gespeicherten Plan)


_LAUF_MUSTER = re.compile(r"\d{8}T\d{6}-[A-Za-z0-9]{1,16}")
_KEINE_AENDERUNG = ("abgelehnt", "grenze", "schon_wirksam", "vorschlag", "konflikt", "schon_zurueckgenommen")


def pruefe_laufkennung(kennung: object) -> str:
    """Laufkennung ``JJJJMMTTThhmmss-xxxxxx``; Pfadzeichen und alles andere werden abgelehnt."""
    if not isinstance(kennung, str) or _LAUF_MUSTER.fullmatch(kennung) is None:
        raise LaufUngueltig("Laufkennung ungültig")
    return kennung


def maskiere(text: str) -> str:
    """Markierungen unschädlich machen: aus ``<`` und ``>`` werden Winkelklammern ohne Wirkung (A-8)."""
    return text.replace("<", "‹").replace(">", "›")


def _sha(daten: bytes) -> str:
    return hashlib.sha256(daten).hexdigest()


def _atomar(ziel: Path, daten: bytes) -> None:
    ziel.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".", suffix=".tmp", dir=ziel.parent)
    try:
        with os.fdopen(fd, "wb") as datei:
            datei.write(daten)
            datei.flush()
            os.fsync(datei.fileno())
        os.replace(temp, ziel)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temp)
        raise


def _kopf(text: str) -> dict[str, str]:
    """Einfache Kopfdaten (``schluessel: wert``) zwischen den ersten beiden ``---``-Zeilen; ohne Kopf leer."""
    zeilen = text.split("\n")
    if not zeilen or zeilen[0].strip() != "---":
        return {}
    kopf: dict[str, str] = {}
    for zeile in zeilen[1:]:
        if zeile.strip() == "---":
            return kopf
        if ":" in zeile and not zeile.startswith((" ", "-")):
            schluessel, wert = zeile.split(":", 1)
            kopf[schluessel.strip()] = wert.strip()
    return {}


_WAHR = ("true", "yes", "ja", "1", "on")


def _kopf_wert(kopf: dict[str, str], schluessel: str) -> str:
    return kopf.get(schluessel, "").strip().strip("\"'").strip().lower()


def _geschuetzt(text: str) -> str | None:
    """Warum der Schreiber diese Themendatei nie ändert oder verschiebt (``None``: er darf)."""
    kopf = _kopf(text)
    if not kopf:
        return "hat keinen Kopf (Datei des Menschen)"
    if _kopf_wert(kopf, "gesperrt") in _WAHR or _kopf_wert(kopf, "verwaltet") == "mensch":
        return "ist gesperrt oder gehört dem Menschen"
    return None


_ANKER_FAKT = re.compile(r"\^(f-[0-9a-f]{6})\s*$", re.MULTILINE)


def _abschnitt_teile(text: str, name: str) -> tuple[str, str, str]:
    """(bis einschließlich Überschrift, Körper, Rest ab der nächsten ``## ``-Überschrift) – zeilenanfangsgenau."""
    marke = f"\n## {name}\n"
    i = text.find(marke)
    if i < 0:
        raise SchreiberFehler(f"Abschnitt {name} fehlt")
    start = i + len(marke)
    j = text.find("\n## ", start)
    ende = len(text) if j < 0 else j
    return text[:start], text[start:ende], text[ende:]


def _mit_zeile(koerper: str, zeile: str) -> str:
    rest = koerper.rstrip("\n")
    return (rest + "\n" if rest else "") + zeile + "\n"


def _ohne_fakt(koerper: str, anker: str) -> tuple[str, str | None]:
    """Körper ohne die Faktzeile mit diesem Anker und die entfernte Zeile (``None``, wenn es sie nicht gab)."""
    zeilen = koerper.split("\n")
    for i, zeile in enumerate(zeilen):
        treffer = _FAKT_ZEILE.match(zeile)
        if treffer is not None and treffer.group("anker") == anker:
            return "\n".join(zeilen[:i] + zeilen[i + 1:]), zeile
    return koerper, None


def _fakt_zeilen(koerper: str) -> dict[str, str]:
    return {m.group("anker"): z for z in koerper.split("\n") if (m := _FAKT_ZEILE.match(z)) is not None}


def _archiv_text(text: str, heute: str, ersetzt_durch: str | None) -> str:
    kopf, trenner, rest = text.partition("\n---\n")
    kopf = re.sub(r"(?m)^status: .*$", "status: archiviert", kopf, count=1)
    kopf = re.sub(r"(?m)^aktualisiert: .*$", f"aktualisiert: {heute}", kopf, count=1)
    wert = "null" if ersetzt_durch is None else json.dumps(f"[[{ersetzt_durch}]]", ensure_ascii=False)
    if re.search(r"(?m)^ersetzt_durch: ", kopf):
        kopf = re.sub(r"(?m)^ersetzt_durch: .*$", lambda _: f"ersetzt_durch: {wert}", kopf, count=1)
    else:
        kopf += f"\nersetzt_durch: {wert}"
    return kopf + trenner + rest


def _fakt_anker(text: str) -> set[str]:
    return set(_ANKER_FAKT.findall(text))


def _kopfwert_roh(wert: str) -> str:
    wert = wert.strip()
    if wert.startswith('"'):
        try:
            gelesen = json.loads(wert)
            return gelesen if isinstance(gelesen, str) else wert
        except ValueError:
            pass
    return wert.strip("\"'")


def slug(text: str) -> str:
    """Namensteil aus freiem Text: a–z, 0–9, ä ö ü ß, Bindestriche; höchstens ``NAME_TEIL_MAX`` Zeichen."""
    teil = re.sub(r"[^a-z0-9äöüß]+", "-", text.lower()).strip("-")
    return teil[:NAME_TEIL_MAX].strip("-")


def haerte_rechte(wurzel: Path) -> None:
    """Datenwurzel 0700, unter ``brain/.gk`` Ordner 0700 und Dateien 0600, unabhängig von der umask (SEC-F-02)."""
    wurzel = Path(wurzel)
    gk = wurzel / "brain" / ".gk"
    with contextlib.suppress(OSError):
        os.chmod(wurzel, 0o700)
    for ordner, unterordner, dateien in os.walk(gk):
        for name, modus in [(n, 0o700) for n in unterordner] + [(n, 0o600) for n in dateien]:
            pfad = os.path.join(ordner, name)
            with contextlib.suppress(OSError):
                if not os.path.islink(pfad) and stat.S_IMODE(os.stat(pfad).st_mode) != modus:
                    os.chmod(pfad, modus)
    with contextlib.suppress(OSError):
        os.chmod(gk, 0o700)


@contextlib.contextmanager
def schreibsperre(wurzel: Path, frist: float | None = None) -> Iterator[None]:
    """Die Schreibsperre des Vaults (``brain/.gk/sperre``, ``flock``); auch die Sicherung nimmt sie (§9.13).

    Ohne ``frist`` wartet sie unbegrenzt (Arbeiter, Sicherung); mit ``frist`` (Sekunden) wirft sie ``SperreBelegt``,
    wenn die Sperre dann noch belegt ist (Dialogpfad, SEC-F-03)."""
    ordner = Path(wurzel) / "brain" / ".gk"
    ordner.mkdir(parents=True, exist_ok=True)
    haerte_rechte(Path(wurzel))
    fd = os.open(ordner / "sperre", os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "a+b") as sperre:
        if frist is None:
            fcntl.flock(sperre, fcntl.LOCK_EX)
        else:
            ende = time.monotonic() + frist
            while True:
                try:
                    fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError as exc:
                    if time.monotonic() >= ende:
                        raise SperreBelegt("Schreibsperre belegt") from exc
                    time.sleep(0.02)
        try:
            yield
        finally:
            fcntl.flock(sperre, fcntl.LOCK_UN)


class Schreiber:
    def __init__(self, wurzel: Path, uhr: Uhr, schwaerzer: Schwaerzer | None = None, *, modell: str = "lokal",
                 grenzen: Grenzen | None = None, nutzer: str = "stefan", betriebsart: str = "auto",
                 fristen: KiAufbewahrung | None = None) -> None:
        if betriebsart not in BETRIEBSARTEN:
            raise ValueError(f"Betriebsart unbekannt: {betriebsart}")
        self.wurzel = Path(wurzel)
        self._uhr = uhr
        self._schwaerzer = schwaerzer or Schwaerzer()
        self._modell = modell
        self.grenzen = grenzen or Grenzen()
        self.fristen = fristen or KiAufbewahrung()  # Aufbewahrung (TASK-136); 0 = nie löschen
        self.nutzer = nutzer
        # probe | auto: steuert die strukturellen Operationen (TASK-125); Teil 1 wirkt in beiden Arten direkt
        self.betriebsart = betriebsart
        self._notbremse = Notbremse(self.wurzel / "gk", uhr)
        # Zwischenspeicher je Journaldatei (TASK-165, F-10): (Änderungszeit, Größe) → gelesene Zeilen
        self._journal_speicher: dict[Path, tuple[tuple[int, int, int, int], list[dict]]] = {}

    @property
    def gk(self) -> Path:
        return self.wurzel / "brain" / ".gk"

    @contextlib.contextmanager
    def lauf(self, modell: str | None = None, *, frist: float | None = None) -> Iterator[Lauf]:
        """Ein Lauf = eine Operationsgruppe unter der Schreibsperre; mit ``frist`` wirft er ``SperreBelegt``."""
        with schreibsperre(self.wurzel, frist):
            try:
                lauf = Lauf(self, modell or self._modell)
                self._erststand()
                self.bereinige()
                yield lauf
            finally:
                haerte_rechte(self.wurzel)

    # ── Wartung ─────────────────────────────────────────────────

    def _erststand(self) -> None:
        ziel = self.gk / "versionen" / "erststand"
        if ziel.exists():
            return
        # erst in einen Zwischenordner, dann umbenennen: ein abgebrochener Erststand gilt nie als fertig (F-07)
        zwischen = ziel.with_name(".erststand.tmp")
        shutil.rmtree(zwischen, ignore_errors=True)
        zwischen.mkdir(parents=True)
        for name in ("memory", "verlauf"):
            quelle = self.wurzel / name
            if quelle.is_dir():
                shutil.copytree(quelle, zwischen / name, ignore=_erststand_ignore)
        zwischen.rename(ziel)

    def bereinige(self) -> list[str]:
        """Vorzustände und Papierkorb nach ihrer Frist leeren (Vorgabe 30 Tage); Vorzustände zusätzlich auf die letzten
        ``versionen_laeufe`` Läufe. ``0`` heißt nie löschen; der Erststand bleibt immer. Jede endgültige Löschung steht
        im Journal (vorher ``geplant``, danach ``geloescht`` oder ``teilweise``, TASK-136); Symlinks werden nie
        gefolgt. Rückgabe: die gelöschten Pfade relativ zur Datenwurzel."""
        f = self.fristen
        journal = self.loeschjournal()
        geloescht: list[str] = []
        for art, tage in (("versionen", f.versionen_tage), ("papierkorb", f.papierkorb_tage)):
            ordner = self.gk / art
            if not self.ohne_symlink(ordner) or not ordner.is_dir():
                continue
            grenze = self._uhr.jetzt() - timedelta(days=tage)
            for pfad in self._laufordner(ordner) if tage > 0 else ():
                zeit = _lauf_zeit(pfad.name)
                if zeit is not None and zeit < grenze.replace(tzinfo=None):
                    geloescht += self._entferne_lauf(pfad, art, journal)
            if art == "versionen" and f.versionen_laeufe > 0:
                rest = self._laufordner(ordner)
                for pfad in rest[: max(0, len(rest) - f.versionen_laeufe)]:
                    geloescht += self._entferne_lauf(pfad, art, journal)
        return geloescht

    def ohne_symlink(self, pfad: Path) -> bool:
        """``True``, wenn kein Teil des Pfades unterhalb der Datenwurzel ein Symlink ist (SEC-F-51)."""
        try:
            teile = pfad.relative_to(self.wurzel).parts
        except ValueError:
            return False
        gehe = self.wurzel
        for teil in teile:
            gehe = gehe / teil
            if gehe.is_symlink():
                return False
        return True

    @staticmethod
    def _laufordner(ordner: Path) -> list[Path]:
        return sorted(p for p in ordner.iterdir() if p.is_dir() and not p.is_symlink() and p.name != "erststand"
                      and not p.name.startswith("."))

    def _entferne_lauf(self, pfad: Path, art: str, journal: LoeschJournal) -> list[str]:
        rel = f"brain/.gk/{art}/{pfad.name}"
        try:
            journal(rel, "geplant")  # zuerst die Absicht: ohne Journalzeile wird nichts gelöscht
        except OSError:
            return []
        shutil.rmtree(pfad, ignore_errors=True)
        weg = not pfad.exists()
        with contextlib.suppress(OSError):
            journal(rel, "geloescht" if weg else "teilweise")
        return [rel] if weg else []

    def loeschjournal(self) -> LoeschJournal:
        """Journal für endgültige Löschungen eines Durchgangs (``op: aufbewahrung``); unter der Schreibsperre."""
        return LoeschJournal(self)

    def _stand_voll(self) -> dict:
        try:
            daten = json.loads((self.gk / "stand.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return daten if isinstance(daten, dict) else {}

    def _stand(self) -> dict[str, str]:
        dateien = self._stand_voll().get("dateien", {})
        return dateien if isinstance(dateien, dict) else {}

    def _stand_schreiben(self, daten: dict) -> None:
        _atomar(self.gk / "stand.json", json.dumps(daten, ensure_ascii=False, indent=1).encode("utf-8"))

    def _stand_setzen(self, rel: str, sha: str) -> None:
        voll = self._stand_voll()  # andere Schlüssel (z. B. ``themenpflege``) bleiben erhalten
        voll["dateien"] = {**self._stand(), rel: sha}
        self._stand_schreiben(voll)

    def _stand_vergiss(self, rel: str) -> None:
        """Nimmt die Datei aus dem Stand (der Schreiber hat sie selbst entfernt oder zurückgenommen)."""
        voll = self._stand_voll()
        betroffen = False
        for schluessel in ("dateien", "themen", "anker", "vom_menschen_entfernt"):
            eintrag = voll.get(schluessel)
            if isinstance(eintrag, dict) and rel in eintrag:
                voll[schluessel] = {k: v for k, v in eintrag.items() if k != rel}
                betroffen = True
        if betroffen:
            self._stand_schreiben(voll)

    def _merke_thema(self, rel: str, text: str) -> None:
        """Kennzeichen einer vom Schreiber geschriebenen Themendatei: bekannte Faktanker, Titel und Erstellungstag
        (zum Erkennen entfernter Fakten und umbenannter Dateien, TASK-131)."""
        voll = self._stand_voll()
        kopf = _kopf(text)
        voll["anker"] = {**(voll.get("anker") or {}), rel: sorted(_fakt_anker(text))}
        voll["themen"] = {**(voll.get("themen") or {}),
                          rel: {"titel": _kopfwert_roh(kopf.get("titel", "")), "erstellt": kopf.get("erstellt", "")}}
        entfernt = dict(voll.get("vom_menschen_entfernt") or {})
        if rel in entfernt:  # steht ein Fakt wieder in der Datei, gilt er nicht mehr als entfernt
            rest = [a for a in entfernt[rel] if a not in _fakt_anker(text)]
            entfernt = {**entfernt, rel: rest}
            voll["vom_menschen_entfernt"] = entfernt
        self._stand_schreiben(voll)

    # ── Rücknahme (TASK-130) ────────────────────────────────────

    def journal_zeilen(self) -> list[dict]:
        """Alle Journalzeilen, älteste zuerst; unlesbare Zeilen werden übersprungen. Jede Journaldatei wird nur neu
        gelesen, wenn sich Änderungszeit oder Größe geändert haben (TASK-165, F-10); die Zeilen sind nur zu lesen."""
        zeilen: list[dict] = []
        ordner = self.gk / "journal"
        dateien = sorted(ordner.glob("*.jsonl")) if ordner.is_dir() else []
        for fremd in set(self._journal_speicher) - set(dateien):
            self._journal_speicher.pop(fremd, None)  # ein zweiter Thread kann schneller gewesen sein
        for datei in dateien:
            try:
                stat = datei.stat()
                schluessel = (stat.st_mtime_ns, stat.st_size, stat.st_ino, stat.st_ctime_ns)  # SEC-F-74
                gemerkt = self._journal_speicher.get(datei)
                if gemerkt is None or gemerkt[0] != schluessel:
                    gemerkt = (schluessel, self._lies_journaldatei(datei))
                    self._journal_speicher[datei] = gemerkt
            except OSError:
                continue
            zeilen.extend(dict(z) for z in gemerkt[1])  # Kopien: ein Aufrufer ändert nie den Zwischenspeicher
        return zeilen

    @staticmethod
    def _lies_journaldatei(datei: Path) -> list[dict]:
        zeilen: list[dict] = []
        for roh in datei.read_text(encoding="utf-8").splitlines():
            with contextlib.suppress(ValueError):
                zeile = json.loads(roh)
                if isinstance(zeile, dict) and isinstance(zeile.get("lauf"), str):
                    zeilen.append(zeile)
        return zeilen

    def zuruecknehmen(self, lauf: str, *, frist: float | None = None) -> Ruecknahme:
        """Nimmt einen Lauf unter der Schreibsperre zurück (SIC-19); ``frist`` wie bei ``lauf``."""
        kennung = pruefe_laufkennung(lauf)
        with self.lauf(frist=frist) as neuer:
            return neuer.zuruecknehmen(kennung)

    def laeufe(self, anzahl: int = 20) -> list[LaufInfo]:
        """Die jüngsten Läufe mit Zeit, Modell, Zahl der Dateien und Status – ohne Inhalte. Ein Durchgang über das
        Journal, nicht je Lauf einer (TASK-159)."""
        zeilen = self.journal_zeilen()
        plaene = self._plan_laeufe()
        marken: dict[object, list[dict]] = {}
        for z in zeilen:
            if _ist_ruecknahme_marke(z):
                marken.setdefault(z.get("ursprung"), []).append(z)
        zurueck = set(marken)
        teil = {k for k, m in marken.items() if all(z.get("umfang") == "teil" for z in m)}  # Rest noch offen
        je_lauf: dict[str, list[dict]] = {}
        for z in zeilen:
            je_lauf.setdefault(z["lauf"], []).append(z)
        infos: list[LaufInfo] = []
        for kennung, meine in je_lauf.items():
            aenderungen = {z["datei"] for z in meine if _ist_aenderung(z) and z.get("op") != "zuruecknehmen"}
            if all(z.get("op") in ("zuruecknehmen",) for z in meine):
                status = "ruecknahme"
            elif any(z.get("status") == "pruefung_fehlgeschlagen" for z in meine):
                status = "pruefung_fehlgeschlagen"
            elif kennung in teil:
                status = "teilweise_zurueckgenommen"
            elif kennung in zurueck:
                status = "zurueckgenommen"
            else:
                status = "ok"
            infos.append(LaufInfo(kennung, str(meine[0].get("zeit", "")), str(meine[0].get("modell", "")),
                                  len(aenderungen), status, kennung in plaene))
        return sorted(infos, key=lambda i: i.lauf, reverse=True)[:max(0, anzahl)]

    def _plan_laeufe(self) -> set[str]:
        ordner = self.gk / "plaene"
        return ({p.name.rsplit("-", 1)[0] for p in ordner.glob("*.json")} if ordner.is_dir() else set())

    def zuruecknehmen_juengsten(self, *, frist: float | None = None) -> Ruecknahme | None:
        """Der jüngste noch nicht zurückgenommene Lauf der Gedächtnis-KI mit Änderungen (nicht die „Merk dir“-Läufe
        des Kerns); ``None``, wenn es keinen gibt. Zurückgenommen werden nur Themendateien und Register (PO
        2026-12-20, F-03); Tagesnotiz, Profil und alles andere bleiben, ``Ruecknahme.geblieben`` nennt sie. Die
        Auswahl liest das Journal **vor** der Schreibsperre (TASK-159); unter der Sperre prüft ``zuruecknehmen`` noch
        einmal, ob der Lauf nicht inzwischen zurückgenommen wurde."""
        im_umfang = {z["lauf"] for z in self.journal_zeilen()
                     if _ist_aenderung(z) and z.get("op") != "zuruecknehmen" and _ist_thema_oder_register(z["datei"])}
        kennung = next((i.lauf for i in self.laeufe(100_000)
                        if i.ki and i.status == "ok" and i.dateien and i.lauf in im_umfang), None)
        if kennung is None:
            return None
        with self.lauf(frist=frist) as neuer:
            return neuer.zuruecknehmen(kennung, nur=_ist_thema_oder_register)

    def stand_wert(self, schluessel: str) -> object:
        """Zusatzeintrag in ``.gk/stand.json`` (z. B. Prüfsumme der Themenpflege); ``None``, wenn es ihn nicht gibt."""
        return self._stand_voll().get(schluessel) if schluessel != "dateien" else None

    def stand_setze(self, schluessel: str, wert: object) -> None:
        """Setzt einen Zusatzeintrag in ``.gk/stand.json`` atomar; der Dateistand (``dateien``) bleibt unberührt."""
        if schluessel == "dateien":
            raise SchreiberFehler("Schlüssel reserviert")
        voll = self._stand_voll()
        voll[schluessel] = wert
        self._stand_schreiben(voll)


def _ist_aenderung(zeile: dict) -> bool:
    """Journalzeile, die eine Datei wirklich geändert, angelegt oder entfernt hat."""
    return (zeile.get("status") == "ok" and bool(zeile.get("datei"))
            and not (zeile.get("vorher_sha") is None and zeile.get("nachher_sha") is None))


def _ist_thema_oder_register(rel: str) -> bool:
    """Themendateien (aktiv und archiviert), Themenliste und Tag-Register samt Übersicht: der Umfang der Rücknahme
    per Sprachbefehl (PO 2026-12-20)."""
    return (rel.startswith((f"{THEMEN}/", f"{ARCHIV}/")) or rel in (REGISTER_REL, "brain/memory/MEMORY.md",
                                                                     "brain/memory/Tags.md"))


def _ist_ruecknahme_marke(zeile: dict) -> bool:
    return (zeile.get("op") == "zuruecknehmen" and zeile.get("datei") == ""
            and zeile.get("status") in ("ok", "teilweise"))


def _erststand_ignore(ordner: str, namen: list[str]) -> list[str]:
    """Wortlaut, versteckte Dateien und Symlinks gehören nicht in den Erststand."""
    return [n for n in namen if n == "wortlaut" or n.startswith(".") or os.path.islink(os.path.join(ordner, n))]


def _lauf_zeit(name: str) -> datetime | None:
    try:
        return datetime.strptime(name.split("-", 1)[0], "%Y%m%dT%H%M%S")
    except ValueError:
        return None


class LoeschJournal:
    """Schreibt Journalzeilen zu endgültigen Löschungen; ein Durchgang teilt sich Kennung und Zähler. Aufruf mit dem
    Pfad (relativ zur Datenwurzel) und dem Status ``geplant``, ``geloescht`` oder ``teilweise``."""

    def __init__(self, schreiber: Schreiber) -> None:
        self._s = schreiber
        self._kennung = f"{schreiber._uhr.jetzt():%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:6]}"
        self._nr = 0

    def __call__(self, rel: str, status: str) -> None:
        jetzt = self._s._uhr.jetzt()
        ordner = self._s.gk / "journal"
        if not self._s.ohne_symlink(ordner):
            raise OSError("Journalordner ist ein Symlink")
        ordner.mkdir(parents=True, exist_ok=True)
        self._nr += 1
        zeile = {"lauf": self._kennung, "nr": self._nr, "zeit": jetzt.isoformat(), "op": "aufbewahrung", "datei": rel,
                 "vorher_sha": None, "nachher_sha": None, "modell": "-", "status": status}
        with (ordner / f"{jetzt.date().isoformat()}.jsonl").open("a", encoding="utf-8") as datei:
            datei.write(json.dumps(zeile, ensure_ascii=False) + "\n")


class Lauf:
    def __init__(self, schreiber: Schreiber, modell: str) -> None:
        self._s = schreiber
        self._modell = modell
        jetzt = schreiber._uhr.jetzt()
        self.id = f"{jetzt:%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:6]}"
        self._nr = 0
        self._zeichen = 0
        self._operationen = 0
        self._versioniert: set[str] = set()
        self._plaene = 0
        self._bindung: Mapping[str, Collection] | None = None

    # ── Pfade ───────────────────────────────────────────────────

    def _ziel(self, rel: str) -> tuple[str, Path]:
        pfad = PurePosixPath(rel)
        if pfad.is_absolute() or ".." in pfad.parts or not pfad.parts or pfad.parts[0] not in _ERLAUBTE_WURZELN:
            raise SchreiberFehler(f"Pfad nicht erlaubt: {rel}")
        if pfad.parts[0] == "brain" and len(pfad.parts) < 2:
            raise SchreiberFehler(f"Pfad nicht erlaubt: {rel}")
        if any(teil.startswith(".") for teil in pfad.parts):  # ``.obsidian``, ``.gk``, versteckte Dateien (TASK-131)
            raise SchreiberFehler(f"Pfad nicht erlaubt: {rel}")
        if "wortlaut" in pfad.parts:
            raise SchreiberFehler("Der Wortlaut gehört nicht zum Gedächtnisbaum")
        wurzel = self._s.wurzel.resolve()
        ziel = (self._s.wurzel / rel).resolve()
        if wurzel not in ziel.parents:
            raise SchreiberFehler(f"Pfad nicht erlaubt: {rel}")
        gehe = self._s.wurzel
        for teil in pfad.parts:  # Symlinks im Gedächtnisbaum führen nie zu einem Schreibziel (z. B. nach ``.obsidian``)
            gehe = gehe / teil
            if gehe.is_symlink():
                raise SchreiberFehler(f"Pfad nicht erlaubt: {rel}")
        return str(pfad), self._s.wurzel / rel

    # ── Journal und Vorzustand ──────────────────────────────────

    def _journal(self, op: str, rel: str, vorher: str | None, nachher: str | None, status: str = "ok",
                 **zusatz: str) -> None:
        self._nr += 1
        zeit = self._s._uhr.jetzt()
        zeile = {"lauf": self.id, "nr": self._nr, "zeit": zeit.isoformat(), "op": op, "datei": rel,
                 "vorher_sha": vorher, "nachher_sha": nachher, "modell": self._modell, "status": status, **zusatz}
        ordner = self._s.gk / "journal"
        ordner.mkdir(parents=True, exist_ok=True)
        with (ordner / f"{zeit.date().isoformat()}.jsonl").open("a", encoding="utf-8") as datei:
            datei.write(json.dumps(zeile, ensure_ascii=False) + "\n")

    def vermerke(self, op: str, status: str) -> None:
        """Vermerk ohne Datei im Journal dieses Laufs (z. B. eine Meldung an den Menschen, TASK-164)."""
        self._journal(op, "", None, None, status)

    def _vorzustand(self, rel: str, ziel: Path) -> bytes | None:
        try:
            alt = ziel.read_bytes()
        except OSError:
            return None
        if rel not in self._versioniert:
            kopie = self._s.gk / "versionen" / self.id / rel
            kopie.parent.mkdir(parents=True, exist_ok=True)
            kopie.write_bytes(alt)
            self._versioniert.add(rel)
        return alt

    def _pruefe_mensch(self, rel: str, alt: bytes | None, streng: bool) -> None:
        if alt is None:
            return
        kopf = _kopf(alt.decode("utf-8", errors="replace"))
        if _kopf_wert(kopf, "gesperrt") in _WAHR or _kopf_wert(kopf, "verwaltet") == "mensch":
            raise MenschGewinnt(f"{rel} ist gesperrt oder gehört dem Menschen")
        bekannt = self._s._stand().get(rel)
        if streng and bekannt is not None and bekannt != _sha(alt):
            raise HandGeaendert(rel, alt)

    def _zaehle(self, zeichen: int) -> None:
        if self._zeichen + zeichen > self._s.grenzen.zeichen_max:
            raise GrenzeUeberschritten("Zeichengrenze je Lauf erreicht")
        self._zeichen += zeichen

    # ── Schreibwege ─────────────────────────────────────────────

    def schreibe(self, rel: str, text: str, op: str = "schreiben", *, mensch_gewinnt: bool = False) -> None:
        """Ersetzt die Datei atomar; der Schwärzer läuft auf dem Text."""
        rel, ziel = self._ziel(rel)
        daten = self._s._schwaerzer.schwaerze(text).encode("utf-8")
        alt = self._vorzustand(rel, ziel)
        self._pruefe_mensch(rel, alt, mensch_gewinnt)
        self._zaehle(len(daten))
        _atomar(ziel, daten)
        nachher = _sha(daten)
        self._s._stand_setzen(rel, nachher)
        self._journal(op, rel, None if alt is None else _sha(alt), nachher)

    def haenge_an(self, rel: str, text: str, op: str = "anhaengen", *, mensch_gewinnt: bool = False) -> None:
        """Hängt Text an (atomar durch Ersetzen der ganzen Datei); fehlt die Datei, entsteht sie."""
        rel, ziel = self._ziel(rel)
        try:
            alt = ziel.read_bytes()
        except OSError:
            alt = b""
        neu = alt.decode("utf-8", errors="replace") + text
        self.schreibe(rel, neu, op, mensch_gewinnt=mensch_gewinnt)

    def _korbpfad(self, rel: str, lauf: str | None = None) -> Path:
        """Pfad im Papierkorb des Laufs; ein vorhandener Name wird nie überschrieben (``.2``, ``.3`` …)."""
        basis = self._s.gk / "papierkorb" / (lauf or self.id) / rel
        basis.parent.mkdir(parents=True, exist_ok=True)
        korb, n = basis, 1
        while korb.exists():
            n += 1
            korb = basis.with_name(f"{basis.name}.{n}")
        return korb

    def schreibe_tags_uebersicht(self, register: TagRegister) -> Path:
        """``brain/memory/Tags.md`` über den Schreiber (Sperre, Vorzustand, Journal, Schwärzer; Zellen maskiert);
        unveränderter Inhalt bleibt unberührt. Der Mensch gewinnt (TASK-126): Notizen in der Spalte „Notiz“ bleiben
        erhalten, und ein Tag, den er auf ``fest`` gesetzt hat, wird im Register ``fest``."""
        rel = "brain/memory/Tags.md"
        notizen = self.uebernimm_tag_handaenderungen(register)
        text = maskiere(register.uebersicht(notizen))
        try:
            if self._s._schwaerzer.schwaerze(text).encode("utf-8") == (self._s.wurzel / rel).read_bytes():
                return self._s.wurzel / rel
        except OSError:
            pass
        try:
            self.schreibe(rel, text, "tags_uebersicht")
        except MenschGewinnt:  # gesperrt oder vom Menschen verwaltet: die Datei bleibt, wie sie ist (Korrekturrunde 1)
            self._journal("tags_uebersicht", rel, None, None, "mensch_gewinnt")
            return self._s.wurzel / rel
        self._merke_tabellenzellen(register)
        return self._s.wurzel / rel

    def _merke_tabellenzellen(self, register: TagRegister) -> None:
        """Bereich, Synonyme, Anzahl, wie sie zuletzt in ``Tags.md`` standen: Maßstab für Handänderungen (TASK-162)."""
        self._s.stand_setze("tags_md_zellen", {t: list(tabellenzellen(e)) for t, e in register.lese()["tags"].items()})

    def _schlage_handaenderungen_vor(self, register: TagRegister, alt_text: str) -> None:
        """Handänderungen an Bereich, Synonymen oder Anzahl in ``Tags.md`` ändern das Register nie; je Tag liegt ein
        Vorschlag in ``_eingang/`` (PO 2026-12-20). Maßstab ist, was der Schreiber zuletzt hineingeschrieben hat; in
        einer gesperrten oder vom Menschen verwalteten Datei bleibt alles, wie es ist."""
        kopf = _kopf(alt_text)
        if _kopf_wert(kopf, "gesperrt") in _WAHR or _kopf_wert(kopf, "verwaltet") == "mensch":
            return
        eintraege = register.lese()["tags"]
        gemerkt = self._s.stand_wert("tags_md_zellen")
        gemerkt = gemerkt if isinstance(gemerkt, dict) else {}
        neu_gemerkt = dict(gemerkt)
        for tag, zellen in lese_tabellenzellen(alt_text, eintraege).items():
            soll = gemerkt.get(tag)
            soll = tuple(soll) if isinstance(soll, list) and len(soll) == 3 else tabellenzellen(eintraege[tag])
            if zellen == soll:
                continue
            aenderung = {name: {"tags_md": neu, "bisher": alt} for name, neu, alt in zip(
                ("bereich", "synonyme", "anzahl"), zellen, soll, strict=True) if neu != alt}
            try:
                self.vorschlag_ablegen("tag_handaenderung", {"tag": tag, **aenderung},
                                       "Handänderung in Tags.md wird nicht übernommen")
            except (SchreiberFehler, OSError):  # SEC-F-69: gesperrter Eingang bricht den Arbeiter nie ab
                self._journal("tag_handaenderung", TAGS_MD_REL, None, None, "vorschlag_nicht_abgelegt")
            neu_gemerkt[tag] = list(zellen)  # nicht noch einmal vorschlagen, bis Tags.md neu erzeugt ist
        if neu_gemerkt != gemerkt:
            self._s.stand_setze("tags_md_zellen", neu_gemerkt)

    def uebernimm_tag_handaenderungen(self, register: TagRegister) -> dict[str, str]:
        """Übernimmt, was der Mensch in ``Tags.md`` gesetzt hat (``fest``), ins Register und gibt die Notizen zurück.
        Der Arbeiter ruft das **vor** den Operationen des Plans auf (SEC-F-53), damit ``fest`` auch im selben Lauf
        gilt."""
        try:
            alt_text = (self._s.wurzel / "brain/memory/Tags.md").read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            alt_text = ""
        self._schlage_handaenderungen_vor(register, alt_text)
        eintraege = register.lese()["tags"]
        notizen, fest = lese_handaenderungen(alt_text, eintraege)
        if neu_fest := sorted(t for t in fest if eintraege[t].get("status") in _FEST_WERDEN):
            self._setze_fest(neu_fest)
        return notizen

    # ── Tag-Register (TASK-126) ─────────────────────────────────

    def _register_roh(self) -> dict:
        """Das Register, wie es in der Datei steht (nichts verworfen); fehlt es oder ist es kaputt, ist es leer."""
        try:
            daten = json.loads((self._s.gk / "tags.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            daten = None
        if not isinstance(daten, dict) or not isinstance(daten.get("tags"), dict):
            return {"schema": 1, "tags": {}}
        return daten

    def _schreibe_register(self, daten: dict, op: str) -> None:
        """Schreibt ``brain/.gk/tags.json`` unter der Schreibsperre des Laufs: Vorzustand, Journal, Schwärzer. Der Pfad
        ist fest; ein Plan nennt nie einen (``_ziel`` sperrt ``.gk`` weiterhin für alle anderen Wege)."""
        ziel = self._s.gk / "tags.json"
        text = self._s._schwaerzer.schwaerze(json.dumps(daten, ensure_ascii=False, indent=1, sort_keys=True))
        try:
            json.loads(text)
        except ValueError as exc:
            raise SchreiberFehler("Register nicht schreibbar") from exc
        neu = text.encode("utf-8")
        alt = self._vorzustand(REGISTER_REL, ziel)
        self._zaehle(len(neu))
        _atomar(ziel, neu)
        self._journal(op, REGISTER_REL, None if alt is None else _sha(alt), _sha(neu))

    def _setze_fest(self, tags: list[str]) -> None:
        daten = self._register_roh()
        for tag in tags:
            daten["tags"][tag]["status"] = "fest"
        self._schreibe_register(daten, "tag_fest")

    def _tag_synonym(self, op: dict) -> OpErgebnis:
        von, nach = str(op["von"]), str(op["nach"])
        daten = self._register_roh()
        tags = daten["tags"]
        e_von, e_nach = tags.get(von), tags.get(nach)
        if not isinstance(e_von, dict) or not isinstance(e_nach, dict):
            raise SchreiberFehler("Tag unbekannt")
        if "fest" in (e_von.get("status"), e_nach.get("status")):
            raise SchreiberFehler("Tag ist fest: ändert nur der Mensch")
        if e_von.get("status") == "ersetzt":
            if e_von.get("ersetzt_durch") == nach:
                self._journal("tag_synonym", REGISTER_REL, None, None, "schon_wirksam")
                return OpErgebnis("tag_synonym", "schon_wirksam", datei=REGISTER_REL)
            raise SchreiberFehler("Tag ist schon ersetzt")
        if e_nach.get("status") == "ersetzt":
            raise SchreiberFehler("Ziel ist selbst ersetzt (Kette oder Zyklus)")
        bereiche = self._register().bereiche()
        if not (bereich_ok(von, bereiche) and bereich_ok(nach, bereiche)):
            raise SchreiberFehler("Bereich des Tags unbekannt")
        synonyme = [s for s in (e_nach.get("synonyme") or []) if isinstance(s, str)]
        for s in (von, *[x for x in (e_von.get("synonyme") or []) if isinstance(x, str)]):
            if s != nach and s not in synonyme:
                synonyme.append(s)
        e_nach["synonyme"] = synonyme
        e_nach["anzahl"] = _zahl(e_nach.get("anzahl")) + _zahl(e_von.get("anzahl"))
        daten_erst = [str(d) for d in (e_nach.get("erst"), e_von.get("erst")) if d]
        daten_zuletzt = [str(d) for d in (e_nach.get("zuletzt"), e_von.get("zuletzt")) if d]
        if daten_erst:
            e_nach["erst"] = min(daten_erst)
        if daten_zuletzt:
            e_nach["zuletzt"] = max(daten_zuletzt)
        if not e_nach.get("thema") and e_von.get("thema"):
            e_nach["thema"], e_von["thema"] = e_von["thema"], None
        e_von.update({"status": "ersetzt", "ersetzt_durch": nach, "anzahl": 0, "synonyme": []})
        self._schreibe_register(daten, "tag_synonym")
        return OpErgebnis("tag_synonym", "ok", datei=REGISTER_REL)

    def _tag_bereich(self, op: dict) -> OpErgebnis:
        tag, bereich = str(op["tag"]), str(op["bereich"])
        if bereich not in self._register().bereiche():  # nur bestätigte Bereiche, nie Vorschläge
            raise SchreiberFehler("Bereich unbekannt oder nicht bestätigt")
        daten = self._register_roh()
        eintrag = daten["tags"].get(tag)
        if not isinstance(eintrag, dict):
            raise SchreiberFehler("Tag unbekannt")
        if eintrag.get("status") in ("fest", "ersetzt"):
            raise SchreiberFehler("Tag ist fest oder ersetzt")
        if "/" in tag and tag.split("/", 1)[0] != bereich:
            raise SchreiberFehler("Tag liegt schon in einem anderen Bereich")
        if eintrag.get("bereich") == bereich:
            self._journal("tag_bereich", REGISTER_REL, None, None, "schon_wirksam")
            return OpErgebnis("tag_bereich", "schon_wirksam", datei=REGISTER_REL)
        eintrag["bereich"] = bereich
        self._schreibe_register(daten, "tag_bereich")
        return OpErgebnis("tag_bereich", "ok", datei=REGISTER_REL)

    def _register(self) -> TagRegister:
        return TagRegister(self._s.wurzel / "brain", self._s._uhr, self._s._schwaerzer)

    def sichere(self, rel: str) -> None:
        """Legt den Vorzustand einer vorhandenen Datei unter ``versionen/<lauf>/`` ab (ohne sie zu ändern)."""
        _, ziel = self._ziel(rel)
        self._vorzustand(rel, ziel)

    def lies(self, rel: str) -> str | None:
        """Text einer Datei des Gedächtnisbaums (Lesen braucht keine Sperre); ``None``, wenn es sie nicht gibt."""
        _, ziel = self._ziel(rel)
        try:
            return ziel.read_text(encoding="utf-8")
        except OSError:
            return None

    def entferne(self, rel: str) -> bool:
        """Verschiebt die Datei in den Papierkorb des Laufs (nie endgültig löschen)."""
        rel, ziel = self._ziel(rel)
        if not ziel.is_file():
            return False
        alt = ziel.read_bytes()
        if rel.startswith(f"{THEMEN}/"):  # Dateien des Menschen werden nie verschoben (TASK-131)
            grund = _geschuetzt(alt.decode("utf-8", errors="replace"))
            if grund:
                raise MenschGewinnt(f"{rel} {grund}")
        korb = self._korbpfad(rel)
        shutil.move(str(ziel), str(korb))
        self._journal("entfernen", rel, _sha(alt), None)
        self._s._stand_vergiss(rel)  # vom Schreiber selbst entfernt: kein „vom Menschen gelöscht“
        return True

    def entferne_wortlaut(self, tag: str) -> bool:
        """Verschiebt den Wortlaut eines Tages (``wortlaut/<tag>.jsonl`` und ``.abschnitt``) in den Papierkorb des Laufs
        (DEC-010: 30 Tage, dann endgültig weg). ``tag`` muss ein ISO-Datum sein; Symlinks (Datei oder Ordner) werden
        weder verfolgt noch bewegt. ``True``, wenn etwas verschoben wurde."""
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", tag) is None:
            raise SchreiberFehler(f"Kein Datum: {tag!r}")
        ordner = self._s.wurzel / "wortlaut"
        if ordner.is_symlink() or not ordner.is_dir():
            return False
        bewegt = False
        for endung in (".jsonl", ".abschnitt"):
            ziel = ordner / f"{tag}{endung}"
            if ziel.is_symlink() or not ziel.is_file():
                continue
            rel = f"wortlaut/{tag}{endung}"
            alt = ziel.read_bytes()
            shutil.move(str(ziel), str(self._korbpfad(rel)))
            self._journal("entfernen", rel, _sha(alt), None)
            bewegt = True
        return bewegt

    def entferne_zeilen(self, rel: str, entfernen: Callable[[str], bool]) -> int:
        """Entfernt Zeilen aus der Datei; die entfernten Zeilen liegen im Papierkorb des Laufs. Anzahl der Zeilen."""
        rel, ziel = self._ziel(rel)
        try:
            zeilen = ziel.read_text(encoding="utf-8").splitlines(keepends=True)
        except OSError:
            return 0
        weg = [z for z in zeilen if entfernen(z)]
        if not weg:
            return 0
        self._pruefe_mensch(rel, ziel.read_bytes(), True)  # vor dem Papierkorb: gesperrt heißt, nichts anzulegen
        korb = self._korbpfad(rel + ".entfernt.txt")
        korb.write_text("".join(weg), encoding="utf-8")
        self.schreibe(rel, "".join(z for z in zeilen if z not in weg), "zeilen_entfernen")
        return len(weg)

    # ── Änderungen des Menschen an Themendateien (TASK-131, Konzept §10.4) ─────────

    def _erkenne_aenderungen_des_menschen(self) -> None:
        """Themendatei, die der Schreiber kennt und die fehlt: umbenannt oder verschoben (am Kopf ``titel`` und
        ``erstellt`` wiedererkannt, der neue Ort ersetzt den alten) oder gelöscht (gilt als entfernt, Verweise in
        ``## Verwandt`` und ``## Unterthemen`` anderer Dateien werden bereinigt, sonst nichts)."""
        voll = self._s._stand_voll()
        fehlend = [rel for rel in self._s._stand() if rel.startswith(f"{THEMEN}/") and rel.endswith(".md")
                   and not (self._s.wurzel / rel).is_file()]
        if not fehlend:
            return
        kandidaten: dict[tuple[str, str], str] = {}
        memory = self._s.wurzel / "brain" / "memory"
        for pfad in sorted(memory.rglob("*.md")) if memory.is_dir() else ():
            rel = pfad.relative_to(self._s.wurzel).as_posix()
            if (rel in self._s._stand() or "_eingang" in pfad.parts or pfad.is_symlink()
                    or any(t.startswith(".") for t in pfad.relative_to(self._s.wurzel).parts)):
                continue
            kopf = _kopf(pfad.read_text(encoding="utf-8", errors="replace"))
            if kopf.get("typ") == "thema":
                kandidaten.setdefault((_kopfwert_roh(kopf.get("titel", "")), kopf.get("erstellt", "")), rel)
        entfernte: list[str] = list(voll.get("entfernte_themen") or [])
        neu_entfernt: list[str] = []
        for rel in fehlend:
            info = (voll.get("themen") or {}).get(rel) or {}
            ort = kandidaten.get((info.get("titel"), info.get("erstellt"))) if info else None
            alle = {k: v for k, v in (voll.get("dateien") or {}).items() if k != rel}
            if ort is not None:
                alle[ort] = _sha((self._s.wurzel / ort).read_bytes())
                for schluessel in ("themen", "anker", "vom_menschen_entfernt"):
                    eintrag = dict(voll.get(schluessel) or {})
                    if rel in eintrag:
                        eintrag[ort] = eintrag.pop(rel)
                    voll[schluessel] = eintrag
                self._journal("thema_anlegen", ort, None, None, "mensch_umbenannt")
            else:
                for schluessel in ("themen", "anker", "vom_menschen_entfernt"):
                    voll[schluessel] = {k: v for k, v in (voll.get(schluessel) or {}).items() if k != rel}
                entfernte.append(rel)
                neu_entfernt.append(rel)
                self._journal("thema_anlegen", rel, None, None, "vom_menschen_entfernt")
            voll["dateien"] = alle
        voll["entfernte_themen"] = sorted(set(entfernte))
        self._s._stand_schreiben(voll)
        for rel in neu_entfernt:
            self._bereinige_verweise(PurePosixPath(rel).stem)

    def _bereinige_verweise(self, stamm: str) -> None:
        zeile = re.compile(rf"^\s*-\s*\[\[{re.escape(stamm)}(?:[|#^][^\]]*)?\]\]\s*$")
        ordner = self._s.wurzel / THEMEN
        for pfad in sorted(ordner.glob("*.md")) if ordner.is_dir() else ():
            rel = f"{THEMEN}/{pfad.name}"
            try:
                text = pfad.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if _geschuetzt(text):
                continue
            neu, abschnitt = [], None
            for z in text.split("\n"):
                if z.startswith("## "):
                    abschnitt = z[3:].strip()
                if abschnitt in ("Verwandt", "Unterthemen") and zeile.match(z):
                    continue
                neu.append(z)
            if "\n".join(neu) != text:
                self.schreibe(rel, "\n".join(neu), "verweis_bereinigen")
                self._s._merke_thema(rel, "\n".join(neu))

    def thema_umbenennen(self, alt: str, neu: str) -> list[str]:
        """Benennt die Themendatei ``alt`` in ``neu`` um (TASK-156, SEC-F-68): Links ``[[alt…]]`` in den anderen
        Themendateien (``themen/`` und ``_archiv/``) und im Tag-Register folgen, ``stand.json`` ebenfalls; die alte
        Datei liegt im Papierkorb des Laufs. Gesperrte oder von Hand geänderte Dateien werden nie umbenannt
        (``MenschGewinnt``). Rückgabe: Dateien, in denen der alte Link bleibt, weil sie gesperrt oder von Hand
        geändert sind."""
        muster = r"memory_[a-z0-9äöüß_-]+"
        if not (re.fullmatch(muster, alt) and re.fullmatch(muster, neu)) or len(neu) > NAME_MAX:
            raise SchreiberFehler("Name nicht erlaubt")
        ordner = next((o for o in (THEMEN, ARCHIV) if (self._s.wurzel / o / f"{alt}.md").is_file()), None)
        if ordner is None:
            raise SchreiberFehler("Thema unbekannt")
        if any((self._s.wurzel / o / f"{neu}.md").exists() for o in (THEMEN, ARCHIV)):
            raise SchreiberFehler("Der neue Name ist schon vergeben")
        rel_alt, rel_neu = f"{ordner}/{alt}.md", f"{ordner}/{neu}.md"
        daten = (self._s.wurzel / rel_alt).read_bytes()
        self._pruefe_mensch(rel_alt, daten, True)
        grund = _geschuetzt(daten.decode("utf-8", errors="replace"))
        if grund:
            raise MenschGewinnt(f"{rel_alt} {grund}")
        link = re.compile(rf"\[\[(?P<pre>(?:themen/|_archiv/)?){re.escape(alt)}(?P<ext>\.md)?"
                          rf"(?P<rest>[#^][^\]|\n]*)?(?:\|[^\]\n]*)?\]\]")  # auch [[alt.md]] und [[themen/alt]]
        betroffen: dict[str, str] = {}
        for o in (THEMEN, ARCHIV):
            for pfad in sorted((self._s.wurzel / o).glob("*.md")) if (self._s.wurzel / o).is_dir() else ():
                rel = f"{o}/{pfad.name}"
                if rel == rel_alt or pfad.is_symlink():
                    continue
                try:
                    text = pfad.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    continue
                if link.search(text):
                    betroffen[rel] = text
        bleibt: list[str] = []
        with self._transaktion(rel_alt, rel_neu, *betroffen, TAGS_MD_REL, REGISTER_REL):  # SEC-F-73
            self._schreibe_thema(rel_neu, daten.decode("utf-8"), "thema_umbenennen")
            self.entferne(rel_alt)
            for rel, text in betroffen.items():
                try:
                    self._pruefe_mensch(rel, text.encode("utf-8"), True)
                    if _geschuetzt(text):
                        raise MenschGewinnt(rel)
                    self._schreibe_thema(
                        rel, link.sub(lambda m: f"[[{m.group('pre')}{neu}{m.group('ext') or ''}"
                                                f"{m.group('rest') or ''}]]", text), "verweis_umbenennen")
                except MenschGewinnt:  # auch HandGeaendert (SEC-F-75): nur diese Datei bleibt, wie sie ist
                    bleibt.append(rel)
            roh = self._register_roh()
            if any(isinstance(e, dict) and e.get("thema") == alt for e in roh["tags"].values()):
                for e in roh["tags"].values():
                    if isinstance(e, dict) and e.get("thema") == alt:
                        e["thema"] = neu
                self._schreibe_register(roh, "thema_umbenennen")
                self.schreibe_tags_uebersicht(self._register())
        try:
            if re.search(rf"{re.escape(alt)}(?![a-z0-9äöüß_-])", (self._s.wurzel / TAGS_MD_REL).read_text(
                    encoding="utf-8", errors="replace")):
                bleibt.append(TAGS_MD_REL)  # gesperrt oder vom Menschen verwaltet: der alte Name steht noch dort
        except OSError:
            pass
        return bleibt

    # ── Rücknahme und Prüflauf (TASK-130, SIC-19) ───────────────

    def _ruecknahme_ziel(self, rel: object) -> Path:
        if str(rel) == REGISTER_REL:  # das Tag-Register ist die einzige Datei unter ``.gk``, die der Schreiber schreibt
            return self._s.gk / "tags.json"
        pfad = PurePosixPath(str(rel))
        if (pfad.is_absolute() or not pfad.parts or ".." in pfad.parts or any(p.startswith(".") for p in pfad.parts)
                or pfad.parts[0] not in (*_ERLAUBTE_WURZELN, "wortlaut")):
            raise PfadUnzulaessig(PFAD_NIE_GESCHRIEBEN)
        ziel = self._s.wurzel / str(pfad)
        gehe = self._s.wurzel
        for teil in pfad.parts:  # SEC-F-63: wie ``_ziel``, auch ein Ordner als Symlink führt nie zu einem Schreibziel
            gehe = gehe / teil
            if gehe.is_symlink():
                raise PfadUnzulaessig("Pfad im Gedächtnisbaum enthält einen Symlink")
        if self._s.wurzel.resolve() not in ziel.resolve().parents:
            raise PfadUnzulaessig("Pfad liegt außerhalb des Gedächtnisbaums")
        return ziel

    def _vorzustand_bytes(self, ursprung: str, rel: str, sha: str) -> bytes:
        """Der aufbewahrte Vorzustand (``versionen/`` oder, wenn der Lauf die Datei entfernt hat, ``papierkorb/``)."""
        korb = self._s.gk / "papierkorb" / ursprung / rel
        kandidaten = [self._s.gk / "versionen" / ursprung / rel, korb,
                      *(korb.with_name(f"{korb.name}.{n}") for n in range(2, 12))]
        for pfad in kandidaten:
            try:
                daten = pfad.read_bytes() if not pfad.is_symlink() else b""
            except OSError:
                continue
            if _sha(daten) == sha:
                return daten
        raise VorzustandFehlt("Der Vorzustand ist nicht mehr aufbewahrt")

    def zuruecknehmen(self, ursprung: str, nur: Callable[[str], bool] | None = None) -> Ruecknahme:
        """Nimmt den Lauf ``ursprung`` zurück (Aufrufer hält die Schreibsperre): Dateien mit Vorzustand kommen atomar
        zurück, vom Lauf neu angelegte wandern in den Papierkorb (nie löschen); eine seit dem Lauf von Hand geänderte
        Datei bleibt (Vorschlag in ``_eingang/``). Vorher wird alles geprüft: ohne Vorzustand keine Teilwirkung.
        ``nur`` begrenzt die Rücknahme auf Dateien, für die es ``True`` liefert; die übrigen bleiben unangetastet und
        stehen in ``Ruecknahme.geblieben``; die Marke trägt dann ``umfang: teil``, und eine spätere Rücknahme (z. B. der
        Kommandozeile) nimmt nur den Rest zurück (TASK-166). Ein Lauf ohne Änderungen (auch ein Rücknahme-Lauf) wird
        abgelehnt."""
        ursprung = pruefe_laufkennung(ursprung)
        zeilen = self._s.journal_zeilen()
        meine = [z for z in zeilen if z["lauf"] == ursprung]
        if not meine:
            raise LaufUnbekannt("Zu diesem Lauf gibt es kein Journal")
        marken = [z for z in zeilen if _ist_ruecknahme_marke(z) and z.get("ursprung") == ursprung]
        teil = bool(marken) and all(z.get("umfang") == "teil" for z in marken)
        if marken and not teil:
            self._journal("zuruecknehmen", "", None, None, "schon_zurueckgenommen", ursprung=ursprung)
            return Ruecknahme(ursprung, "schon_zurueckgenommen")
        # nach einer Teil-Rücknahme gelten ihre Dateien als erledigt; zurückzunehmen ist nur der Rest (TASK-166)
        erledigt = ({z["datei"] for z in zeilen if z.get("op") == "zuruecknehmen" and z.get("ursprung") == ursprung
                     and z.get("status") == "ok" and z.get("datei")} if teil else set())
        schon_vorgeschlagen = ({z["datei"] for z in zeilen if z.get("op") == "zuruecknehmen" and z.get("datei")
                                and z.get("ursprung") == ursprung and z.get("status") == "konflikt"}
                               if teil else set())  # ein früherer Teil-Konflikt hat seinen Vorschlag schon (F-09)
        erste: dict[str, str | None] = {}
        letzte: dict[str, str | None] = {}
        for z in meine:
            if z.get("op") != "zuruecknehmen" and _ist_aenderung(z):
                erste.setdefault(z["datei"], z.get("vorher_sha"))
                letzte[z["datei"]] = z.get("nachher_sha")
        if not any(rel not in erledigt and (nur is None or nur(rel)) for rel in erste):
            if teil:  # alles im Umfang ist schon zurück: kein Fehler, nur „schon zurückgenommen“ (TASK-163, TASK-166)
                self._journal("zuruecknehmen", "", None, None, "schon_zurueckgenommen", ursprung=ursprung)
                return Ruecknahme(ursprung, "schon_zurueckgenommen")
            # SEC-F-65 / SEC-F-66: nichts (im Umfang) zurückzunehmen, also keine Marke und keine Zählung
            raise LaufOhneAenderung("Lauf ohne Änderungen")
        aktionen: list[tuple[str, Path, str, bytes | None, str | None]] = []
        geblieben: list[str] = []
        for rel, vorher in erste.items():
            nachher = letzte[rel]
            if rel in erledigt:
                continue
            if nur is not None and not nur(rel):
                geblieben.append(rel)
                continue
            if vorher is None and nachher is None:
                continue
            ziel = self._ruecknahme_ziel(rel)
            try:
                aktuell = ziel.read_bytes()
            except OSError:
                aktuell = None
            jetzt = None if aktuell is None else _sha(aktuell)
            if jetzt != nachher:
                aktionen.append((rel, ziel, "konflikt", None, jetzt))
            elif vorher is None:
                aktionen.append((rel, ziel, "neu", None, jetzt))
            elif vorher != nachher:
                aktionen.append((rel, ziel, "wieder", self._vorzustand_bytes(ursprung, rel, vorher), jetzt))
        konflikte: list[str] = []
        dateien = papierkorb = 0
        tags_md_zurueck = False
        for rel, ziel, art, daten, jetzt in aktionen:  # erst jetzt wirkt etwas
            if art == "konflikt":
                konflikte.append(rel)
                self._journal("zuruecknehmen", rel, jetzt, jetzt, "konflikt", ursprung=ursprung)
                continue
            if art == "neu":
                korb = self._korbpfad(rel, ursprung)
                shutil.move(str(ziel), str(korb))
                self._journal("zuruecknehmen", rel, jetzt, None, ursprung=ursprung)
                if not rel.startswith("wortlaut/"):
                    self._s._stand_vergiss(rel)
                papierkorb += 1
            else:
                assert daten is not None
                self._vorzustand(rel, ziel)
                _atomar(ziel, daten)
                self._journal("zuruecknehmen", rel, jetzt, _sha(daten), ursprung=ursprung)
                if not rel.startswith("wortlaut/"):
                    self._s._stand_setzen(rel, _sha(daten))
                    if rel.startswith(f"{THEMEN}/"):
                        self._s._merke_thema(rel, daten.decode("utf-8", errors="replace"))
            dateien += 1
            tags_md_zurueck = tags_md_zurueck or rel == TAGS_MD_REL
        if tags_md_zurueck:
            self._stelle_tabellenzellen_wieder_her()
        abgelegt = True
        for rel in konflikte:  # SEC-F-60: die Wirkung ist eingetreten, ein gesperrter Eingang bricht nichts mehr ab
            if rel in schon_vorgeschlagen:
                continue
            try:
                spaeter = rel in (REGISTER_REL, TAGS_MD_REL) and self._spaeter_geaendert(rel, ursprung)
                self.vorschlag_ablegen("zuruecknehmen", {"datei": rel, "lauf": ursprung},
                                       REGISTER_SPAETER if spaeter
                                       else "Datei wurde seit dem Lauf von Hand geändert und nicht zurückgenommen")
            except (SchreiberFehler, OSError):
                abgelegt = False
        status = "teilweise" if konflikte else "ok"
        # Marke: jede Wirkung ist vermerkt; bleibt Rest übrig, gilt sie nur für den zurückgenommenen Umfang (TASK-166)
        self._journal("zuruecknehmen", "", None, None, status, ursprung=ursprung,
                      **({"umfang": "teil"} if geblieben else {}))
        try:
            ausgeloest = self._s._notbremse.zaehle_ruecknahme(ursprung)
        except (OSError, ValueError, TypeError):
            self._journal("zuruecknehmen", "", None, None, "notbremse_nicht_gezaehlt", ursprung=ursprung)
            ausgeloest = False
        return Ruecknahme(ursprung, status, dateien, papierkorb, tuple(konflikte), ausgeloest, tuple(geblieben),
                          abgelegt)

    def _stelle_tabellenzellen_wieder_her(self) -> None:
        """Nach der Rücknahme von ``Tags.md``: der Maßstab für Handänderungen (``tags_md_zellen``) wird wieder der Stand
        der wiederhergestellten Datei, sonst meldet der nächste Lauf eine „Handänderung“, die niemand gemacht hat."""
        try:
            text = (self._s.wurzel / TAGS_MD_REL).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            text = ""
        zellen = lese_tabellenzellen(text, self._register_roh()["tags"])
        self._s.stand_setze("tags_md_zellen", {tag: list(z) for tag, z in zellen.items()})

    def _spaeter_geaendert(self, rel: str, ursprung: str) -> bool:
        """Hat ein späterer Lauf (im Journal nach dem Lauf ``ursprung``) die Datei geändert? (TASK-162)"""
        gesehen = False
        for zeile in self._s.journal_zeilen():
            if zeile.get("lauf") == ursprung:
                gesehen = True
            elif gesehen and zeile.get("datei") == rel and _ist_aenderung(zeile) and zeile.get("op") != "zuruecknehmen":
                return True
        return False

    def pruefe_geschriebene(self) -> list[tuple[str, str]]:
        """Prüflauf nach dem Schreiben: liest jede Datei dieses Laufs neu und prüft sie (Kopfschema der Themendateien,
        Form der Themenliste ``MEMORY.md``, Prüfsumme gegen das Journal). Liefert (Datei, Grund) je Fehler und vermerkt
        ``pruefung_fehlgeschlagen`` im Journal; leer = in Ordnung. Gründe enthalten nie Dateiinhalt."""
        letzte: dict[str, str | None] = {}
        for z in self._s.journal_zeilen():
            if z["lauf"] == self.id and z.get("op") != "zuruecknehmen" and _ist_aenderung(z):
                letzte[z["datei"]] = z.get("nachher_sha")
        fehler: list[tuple[str, str]] = []
        for rel, sha in letzte.items():
            if sha is None:
                continue
            grund = self._pruefe_datei(rel, sha)
            if grund:
                fehler.append((rel, grund))
                self._journal("pruefung", rel, None, None, "pruefung_fehlgeschlagen")
        return fehler

    def _pruefe_datei(self, rel: str, sha: str) -> str | None:
        try:
            daten = (self._s.gk / "tags.json" if rel == REGISTER_REL else self._ziel(rel)[1]).read_bytes()
            text = daten.decode("utf-8")
        except (OSError, UnicodeDecodeError, SchreiberFehler):
            return "nicht lesbar"
        if _sha(daten) != sha:
            return "Inhalt weicht vom Journal ab"
        try:
            if rel.startswith((f"{THEMEN}/", f"{ARCHIV}/")) and rel.endswith(".md"):
                _pruefe_themaschema(text)
            elif rel == "brain/memory/MEMORY.md":
                from jarvis.core.themen import pruefe_hub  # lokal: themen.py importiert diese Datei
                pruefe_hub(text)
        except SchemaVerletzt as exc:
            return str(exc)
        return None

    # ── Operationen (Konzept §9.8) ──────────────────────────────

    def fuehre_aus(self, operationen: list[dict], abschnitte: set[str],
                   erlaubt: Collection[str] | None = None, *,
                   bindung: Mapping[str, Collection] | None = None) -> list[OpErgebnis]:
        """Führt einen Plan aus. ``erlaubt`` begrenzt ihn auf die Operationen der Auftragsart (TASK-145); alle anderen
        werden einzeln abgelehnt und im Journal vermerkt. ``None`` heißt: der volle Satz des Schreibers.

        ``bindung`` (TASK-158, SEC-F-61) bindet Archivieren, Zusammenführen und Teilen an die berechneten Hinweise:
        ``teilen``/``archivieren`` nennen die erlaubten Stämme, ``zusammenfuehren`` die erlaubten Paare
        (``frozenset({von, nach})``). Was kein Hinweis trägt, lehnt der Schreiber ab, nicht nur der Prompt. Eine leere
        Bindung lässt keine strukturelle Operation dieser drei Arten zu; ``None`` (direkter Aufruf) bindet nicht."""
        self._bindung = bindung
        try:
            return self._fuehre_aus(operationen, abschnitte, erlaubt)
        finally:
            self._bindung = None

    def _fuehre_aus(self, operationen: list[dict], abschnitte: set[str],
                    erlaubt: Collection[str] | None) -> list[OpErgebnis]:
        self._plan_speichern(operationen, abschnitte)
        with contextlib.suppress(OSError):
            self._erkenne_aenderungen_des_menschen()
        refs: dict[str, str] = {}
        ergebnisse = []
        for nr, op in enumerate(operationen):
            name = _bekannter_name(op)
            if erlaubt is not None and name not in erlaubt:
                self._journal(name, "", None, None, "abgelehnt")
                ergebnisse.append(OpErgebnis(name, "abgelehnt", "Operation für diese Auftragsart nicht erlaubt"))
                continue
            ergebnisse.append(self._eine(op, abschnitte, refs, nr))
        return ergebnisse

    def _plan_speichern(self, operationen: list[dict], abschnitte: set[str]) -> None:
        """Der Plan liegt vor der Ausführung unter dem Lauf (Konzept §9.11): abgebrochene Läufe sind nachvollziehbar."""
        self._plaene += 1
        plan = self._s._schwaerzer.schwaerze_daten({"schema": 1, "lauf": self.id, "modell": self._modell,
                                                     "abschnitte": sorted(abschnitte),
                                                     "operationen": [self._ohne_geheimnis(o) for o in operationen]})
        daten = json.dumps(plan, ensure_ascii=False, indent=1, default=str).encode("utf-8")
        _atomar(self._s.gk / "plaene" / f"{self.id}-{self._plaene}.json", daten)

    def _ohne_geheimnis(self, op: object) -> object:
        """Titel und Bereich bilden Namen: was die Namensprüfung ablehnt, steht auch nicht im gespeicherten Plan."""
        for feld in ("titel", "bereich"):
            wert = op.get(feld) if isinstance(op, dict) else None
            if isinstance(wert, str):
                try:
                    _titel_ohne_geheimnis(wert, self._s._schwaerzer)
                except SchreiberFehler:
                    return {"op": op.get("op"), "verworfen": f"{feld}: sieht nach einem Geheimnis aus"}
        unter = op.get("unterthemen") if isinstance(op, dict) else None
        for sub in unter if isinstance(unter, list) else ():
            titel = sub.get("titel") if isinstance(sub, dict) else None
            if isinstance(titel, str):
                try:
                    _titel_ohne_geheimnis(titel, self._s._schwaerzer)
                except SchreiberFehler:
                    return {"op": op.get("op"), "verworfen": "unterthemen: sieht nach einem Geheimnis aus"}
        return op

    def _eine(self, op: dict, abschnitte: set[str], refs: dict[str, str], nr: int) -> OpErgebnis:
        name = _bekannter_name(op)
        try:
            self._pruefe_operation(op, abschnitte, refs)
        except SchreiberFehler as exc:
            self._journal(name, "", None, None, "abgelehnt")
            return OpErgebnis(name, "abgelehnt", str(exc))
        if self._operationen >= self._s.grenzen.operationen_max:
            self._journal(name, "", None, None, "grenze")
            return OpErgebnis(name, "grenze", "Operationsgrenze je Lauf erreicht")
        self._operationen += 1
        try:
            if _auffaellig(op) or _kurz_auffaellig(op):
                return self._vorschlag(name, op, "auffälliger Text")
            if name in STRUKTURELL:
                if self._s.betriebsart == "probe":  # Probe: strukturelle Änderungen nur als Vorschlag (DEC-006)
                    return self._struktur_vorschlag(name, op)
                return self._struktur(name, op, refs, abschnitte)
            if name == "thema_anlegen":
                return self._thema_anlegen(op, refs)
            if name == "fakt_hinzufuegen":
                return self._fakt_hinzufuegen(op, refs)
            if name == "kurz_setzen":
                return self._kurz_setzen(op, refs)
            if name == "verweis_setzen":
                return self._verweis_setzen(op, refs)
            if name == "widerspruch_melden":
                return self._widerspruch_melden(op, refs)
            if name == "profil_ergaenzen":  # SEC-F-20 (PO 2026-12-20): aus dem Plan nie direkt ins Profil
                return self._vorschlag(name, op, "Profiländerung aus dem Plan: der Mensch übernimmt")
            if name == "tag_synonym":
                return self._tag_synonym(op)
            if name == "tag_bereich":
                return self._tag_bereich(op)
            return self._bereich_vorschlagen(op)
        except HandGeaendert as exc:  # neue Grundlage, im nächsten Lauf neu planen: kein Vorschlag (DEC-008)
            return self._hand_geaendert(name, exc)
        except MenschGewinnt as exc:
            return self._vorschlag(name, op, str(exc))
        except GrenzeUeberschritten as exc:
            self._journal(name, "", None, None, "grenze")
            return OpErgebnis(name, "grenze", str(exc))
        except SchreiberFehler as exc:  # nur diese Operation scheitert, der Lauf geht weiter
            self._journal(name, "", None, None, "abgelehnt")
            return OpErgebnis(name, "abgelehnt", str(exc))

    def _hand_geaendert(self, name: str, exc: HandGeaendert) -> OpErgebnis:
        """Die Handfassung wird die neue Grundlage (Prüfsumme und Faktanker übernommen); entfernte Fakten werden
        vermerkt. Die Operation selbst läuft nicht (Konzept §10.4)."""
        voll = self._s._stand_voll()
        text = exc.daten.decode("utf-8", errors="replace")
        if exc.rel.startswith(f"{THEMEN}/"):
            bekannt = set((voll.get("anker") or {}).get(exc.rel, []))
            entfernt = set((voll.get("vom_menschen_entfernt") or {}).get(exc.rel, [])) | (bekannt - _fakt_anker(text))
            voll["vom_menschen_entfernt"] = {**(voll.get("vom_menschen_entfernt") or {}), exc.rel: sorted(entfernt)}
            voll["anker"] = {**(voll.get("anker") or {}), exc.rel: sorted(_fakt_anker(text))}
        voll["dateien"] = {**self._s._stand(), exc.rel: _sha(exc.daten)}
        self._s._stand_schreiben(voll)
        self._journal(name, exc.rel, _sha(exc.daten), _sha(exc.daten), "mensch_geaendert")
        return OpErgebnis(name, "mensch_geaendert", "von Hand geändert: neue Grundlage, im nächsten Lauf neu geplant",
                          exc.rel)

    def _pruefe_operation(self, op: dict, abschnitte: set[str], refs: dict[str, str]) -> None:
        if not isinstance(op, dict) or op.get("op") not in _FELDER:
            raise SchreiberFehler("unbekannte Operation")
        if set(op) - _FELDER[op["op"]]:
            raise SchreiberFehler("unbekannte Felder")
        name = op["op"]
        if name == "thema_anlegen":
            _text(op.get("titel"), TITEL_MAX, "titel")
            _titel_ohne_geheimnis(str(op["titel"]), self._s._schwaerzer)
            _text(op.get("kurz"), KURZ_MAX, "kurz")
            tags = op.get("tags", [])
            if (not isinstance(tags, list) or len(tags) > TAGS_MAX
                    or not all(isinstance(t, str) and len(t) <= TAG_MAX and re.fullmatch(r"[a-z0-9äöüß/-]+", t)
                               for t in tags)):
                raise SchreiberFehler("tags ungültig")
            if op.get("oberthema") and self._thema_stamm(str(op["oberthema"]), refs) is None:
                raise SchreiberFehler("Oberthema unbekannt")
            return
        if name in STRUKTURELL:
            self._pruefe_struktur(op, abschnitte, refs)
            return
        if name == "bereich_vorschlagen":
            self._pruefe_bereich(op)
            return
        if name in ("tag_synonym", "tag_bereich"):
            self._pruefe_tagoperation(op)
            return
        if name == "profil_ergaenzen":
            _text(op.get("text"), FAKT_MAX, "text")
            self._pruefe_quelle(op, abschnitte)
            return
        if name == "kurz_setzen":
            _text(op.get("kurz"), KURZ_MAX, "kurz")
        elif name == "verweis_setzen":
            if not isinstance(op.get("auf"), str) or self._thema_stamm(op["auf"], refs) is None:
                raise SchreiberFehler("Verweisziel unbekannt")
        else:  # fakt_hinzufuegen, widerspruch_melden
            _text(op.get("text"), FAKT_MAX, "text")
            self._pruefe_quelle(op, abschnitte)
        if self._thema_stamm(str(op.get("thema", "")), refs) is None:
            raise SchreiberFehler("Thema unbekannt")

    @staticmethod
    def _pruefe_tagoperation(op: dict) -> None:
        """Namen von Tags und Bereichen nur in Normalform; nie ein Pfad (TASK-126)."""
        pflicht = ("von", "nach") if op["op"] == "tag_synonym" else ("tag", "bereich")
        if not all(isinstance(op.get(f), str) for f in pflicht):
            raise SchreiberFehler("Pflichtfeld fehlt")
        for feld in pflicht:
            if feld != "bereich" and normalisiere_tag(op[feld]) != [op[feld]]:
                raise SchreiberFehler(f"{feld} ist kein Tag in Normalform")
        if op["op"] == "tag_synonym" and op["von"] == op["nach"]:
            raise SchreiberFehler("Ein Tag kann nicht sein eigenes Synonym sein")
        if op["op"] == "tag_bereich" and not re.fullmatch(rf"[a-z0-9äöüß-]{{1,{BEREICH_MAX}}}", op["bereich"]):
            raise SchreiberFehler("bereich ungültig")

    @staticmethod
    def _pruefe_quelle(op: dict, abschnitte: set[str]) -> None:
        if op.get("quelle") not in abschnitte:
            raise SchreiberFehler("Quelle ist kein Abschnitt aus dem Auftrag")

    def _pruefe_bereich(self, op: dict) -> None:
        bereich = op.get("bereich")
        if not isinstance(bereich, str) or not re.fullmatch(rf"[a-z0-9äöüß-]{{1,{BEREICH_MAX}}}", bereich):
            raise SchreiberFehler("bereich ungültig")
        if self._s._schwaerzer.schwaerze(bereich) != bereich or _tag_gesperrt(bereich):
            raise SchreiberFehler("bereich: sieht nach einem Geheimnis aus")
        if bereich in TagRegister(self._s.wurzel / "brain", self._s._uhr, self._s._schwaerzer).bereiche():
            raise SchreiberFehler("Bereich gibt es schon")
        _text(op.get("begruendung"), KURZ_MAX, "begruendung")
        beispiele = op.get("beispiele", [])
        if not isinstance(beispiele, list) or len(beispiele) > BEISPIELE_MAX:
            raise SchreiberFehler("beispiele ungültig")
        for beispiel in beispiele:
            _text(beispiel, TITEL_MAX, "beispiel")

    def _thema_stamm(self, name: str, refs: dict[str, str]) -> str | None:
        """Dateiname (ohne ``.md``) eines vorhandenen Themas oder einer ``ref`` aus demselben Plan."""
        if name in refs:
            return refs[name]
        if re.fullmatch(r"memory_[a-z0-9äöüß_-]+", name) and (self._s.wurzel / THEMEN / f"{name}.md").is_file():
            return name
        return None

    def vorschlag_ablegen(self, name: str, inhalt: object, grund: str) -> str:
        """Legt eine Änderung, die nicht direkt geschrieben werden darf, als Vorschlag in ``_eingang/`` ab."""
        zeile = f"- {self.id} {name}: {grund}: {maskiere(json.dumps(inhalt, ensure_ascii=False))}\n"
        self.haenge_an(f"{EINGANG}/vorschlaege.md", zeile, "vorschlag")
        self._journal(name, f"{EINGANG}/vorschlaege.md", None, None, "vorschlag")
        return f"{EINGANG}/vorschlaege.md"

    def _vorschlag(self, name: str, op: dict, grund: str) -> OpErgebnis:
        return OpErgebnis(name, "vorschlag", grund, self.vorschlag_ablegen(name, op, grund))

    def _thema_anlegen(self, op: dict, refs: dict[str, str]) -> OpErgebnis:
        ober = self._thema_stamm(str(op["oberthema"]), refs) if op.get("oberthema") else None
        teil = slug(str(op["titel"]))
        if not teil or not _NAME_TEIL.match(teil):
            raise SchreiberFehler("Titel ergibt keinen gültigen Namen")
        stamm = f"{ober}_{teil}" if ober else f"memory_{teil}"
        if len(stamm) > NAME_MAX or stamm.count("_") > 3:
            raise SchreiberFehler("Name zu lang oder zu tief")
        rel = f"{THEMEN}/{stamm}.md"
        if op.get("ref"):
            refs[str(op["ref"])] = stamm
        if (self._s.wurzel / rel).exists():
            self._journal("thema_anlegen", rel, None, None, "schon_wirksam")
            return OpErgebnis("thema_anlegen", "schon_wirksam", datei=rel)
        voll = self._s._stand_voll()
        if rel in (voll.get("entfernte_themen") or []):  # der Mensch hat sie gelöscht: nie unter demselben Namen neu
            self._journal("thema_anlegen", rel, None, None, "vom_menschen_entfernt")
            return OpErgebnis("thema_anlegen", "vom_menschen_entfernt", "Thema wurde vom Menschen entfernt", rel)
        titel = maskiere(str(op["titel"]))
        # vom Menschen umbenannt oder verschoben: keine Doppelanlage
        for ort, info in (voll.get("themen") or {}).items():
            if (ort != rel and not ort.startswith(f"{ARCHIV}/") and isinstance(info, dict)
                    and info.get("titel") == titel and (self._s.wurzel / ort).is_file()):
                self._journal("thema_anlegen", ort, None, None, "schon_wirksam")
                return OpErgebnis("thema_anlegen", "schon_wirksam", datei=ort)
        if (self._s.wurzel / ARCHIV / f"{stamm}.md").exists():  # der Dateiname bleibt im Vault eindeutig
            raise SchreiberFehler("Name gehört einem archivierten Thema")
        text = self._thema_dateitext(str(op["titel"]), str(op["kurz"]), list(op.get("tags", [])), ober)
        self._schreibe_thema(rel, text, "thema_anlegen")
        return OpErgebnis("thema_anlegen", "ok", datei=rel)

    def _thema_dateitext(self, titel: str, kurz: str, tags: list[str], ober: str | None,
                         fakten: Collection[str] = ()) -> str:
        """Kopf und Körper einer neuen Themendatei (Konzept §9.3, §9.4); ``fakten`` sind fertige Faktzeilen."""
        heute = self._s._uhr.jetzt().date().isoformat()
        tag_zeilen = "tags:\n" + "".join(f"  - {t}\n" for t in tags) if tags else "tags: []\n"
        kopf = (f"---\ntyp: thema\ntitel: {json.dumps(maskiere(titel), ensure_ascii=False)}\n"
                + (f'oberthema: "[[{ober}]]"\n' if ober else "") + tag_zeilen
                + f"aliases: []\nstatus: aktiv\nverwaltet: jarvis\ngesperrt: false\nerstellt: {heute}\n"
                f"aktualisiert: {heute}\nkurz: {json.dumps(maskiere(kurz), ensure_ascii=False)}\n"
                "quellen: []\nersetzt_durch: null\nschema: 1\n---\n")
        zeilen = "".join(f"{z}\n" for z in fakten)
        koerper = (f"# {maskiere(titel)}\n\n## Kurzfassung\n{maskiere(kurz)}\n\n## Fakten\n{zeilen}\n"
                   "## Unterthemen\n\n## Verwandt\n\n## Offen und Widersprüche\n\n## Veraltet\n\n## Notizen\n")
        return kopf + koerper

    # ── Strukturelle Operationen (TASK-125, Konzept §9.8–§9.10) ─────────

    def _struktur_vorschlag(self, name: str, op: dict) -> OpErgebnis:
        """Betriebsart ``probe``: nur als Vorschlag; derselbe Vorschlag wird nicht doppelt abgelegt."""
        grund = "Betriebsart probe: strukturelle Änderung nur als Vorschlag"
        rel = f"{EINGANG}/vorschlaege.md"
        ende = f"{name}: {grund}: {maskiere(json.dumps(op, ensure_ascii=False))}"
        if any(z.endswith(ende) for z in (self.lies(rel) or "").splitlines()):
            self._journal(name, rel, None, None, "schon_wirksam")
            return OpErgebnis(name, "vorschlag", grund, rel)
        return self._vorschlag(name, op, grund)

    def _pruefe_ort(self, name: object, refs: dict[str, str], *, archiviert_ok: bool = False) -> None:
        if not isinstance(name, str):
            raise SchreiberFehler("Thema unbekannt")
        if self._thema_stamm(name, refs) is not None:
            return
        if archiviert_ok and re.fullmatch(r"memory_[a-z0-9äöüß_-]+", name) and (
                self._s.wurzel / ARCHIV / f"{name}.md").is_file():
            return
        raise SchreiberFehler("Thema unbekannt")

    @staticmethod
    def _pruefe_anker(wert: object) -> None:
        if not isinstance(wert, str) or _ANKER_FORM.fullmatch(wert) is None:
            raise SchreiberFehler("fakt ist immer der Faktanker (f-…), nie Text")

    def _pruefe_struktur(self, op: dict, abschnitte: set[str], refs: dict[str, str]) -> None:
        name = op["op"]
        if name == "fakt_veraltet":
            self._pruefe_ort(op.get("thema"), refs)
            self._pruefe_anker(op.get("fakt"))
            _text(op.get("grund"), KURZ_MAX, "grund")
        elif name == "fakt_verschieben":
            self._pruefe_ort(op.get("von"), refs)
            self._pruefe_ort(op.get("nach"), refs)
            if self._thema_stamm(str(op["von"]), refs) == self._thema_stamm(str(op["nach"]), refs):
                raise SchreiberFehler("Zielthema ist das Quellthema")
            self._pruefe_anker(op.get("fakt"))
        elif name == "thema_teilen":
            self._pruefe_ort(op.get("thema"), refs)
            unter = op.get("unterthemen")
            if not isinstance(unter, list) or not unter:
                raise SchreiberFehler("unterthemen fehlen")
            teile: set[str] = set()
            beansprucht: set[str] = set()
            for sub in unter:
                if not isinstance(sub, dict) or set(sub) != {"titel", "kurz", "fakten"}:
                    raise SchreiberFehler("unterthemen: unbekannte oder fehlende Felder")
                _text(sub["titel"], TITEL_MAX, "titel")
                _titel_ohne_geheimnis(str(sub["titel"]), self._s._schwaerzer)
                _text(sub["kurz"], KURZ_MAX, "kurz")
                fakten = sub["fakten"]
                if not isinstance(fakten, list) or len(fakten) > 500:
                    raise SchreiberFehler("fakten ungültig")
                for anker in fakten:
                    self._pruefe_anker(anker)
                    if anker in beansprucht:
                        raise SchreiberFehler("Ein Fakt kommt in zwei Unterthemen vor")
                    beansprucht.add(anker)
                teil = slug(str(sub["titel"]))
                if not teil or not _NAME_TEIL.match(teil) or teil in teile:
                    raise SchreiberFehler("Titel ergibt keinen gültigen oder eindeutigen Namen")
                teile.add(teil)
        elif name == "themen_zusammenfuehren":
            self._pruefe_ort(op.get("von"), refs, archiviert_ok=True)
            self._pruefe_ort(op.get("nach"), refs)
            if op["von"] == op["nach"]:
                raise SchreiberFehler("Zielthema ist das Quellthema")
        else:  # thema_archivieren
            self._pruefe_ort(op.get("thema"), refs, archiviert_ok=True)
            _text(op.get("grund"), KURZ_MAX, "grund")
        self._pruefe_bindung(op, refs)

    def _pruefe_bindung(self, op: dict, refs: dict[str, str]) -> None:
        """SEC-F-61: Archivieren, Zusammenführen und Teilen nur, wenn ein berechneter Hinweis sie trägt."""
        name = op["op"]
        if self._bindung is None or name not in ("thema_archivieren", "themen_zusammenfuehren", "thema_teilen"):
            return

        def stamm(wert: object) -> str:
            return refs.get(str(wert), str(wert))

        if name == "themen_zusammenfuehren":
            erlaubt = frozenset({stamm(op["von"]), stamm(op["nach"])}) in self._bindung.get("zusammenfuehren", ())
        else:
            regel = "archivieren" if name == "thema_archivieren" else "teilen"
            erlaubt = stamm(op["thema"]) in self._bindung.get(regel, ())
        if not erlaubt:
            raise SchreiberFehler("Kein berechneter Hinweis trägt diese strukturelle Operation")

    @contextlib.contextmanager
    def _transaktion(self, *rels: str) -> Iterator[None]:
        """Alles oder nichts: scheitert etwas, werden alle genannten Dateien auf den Stand vor der Operation gesetzt
        (neue Dateien wandern in den Papierkorb, nie löschen); das Journal vermerkt es als ``op_zurueck``."""
        vorher: dict[str, bytes | None] = {}
        for rel in rels:
            try:
                vorher[rel] = self._pfad_von(rel).read_bytes()
            except OSError:
                vorher[rel] = None
        try:
            yield
        except Exception:
            for rel, alt in vorher.items():
                self._zurueck_auf(rel, alt)
            raise

    def _pfad_von(self, rel: str) -> Path:
        """Pfad einer Datei des Gedächtnisbaums; das Tag-Register unter ``.gk`` ist die eine Ausnahme."""
        return self._s.gk / "tags.json" if rel == REGISTER_REL else self._ziel(rel)[1]

    def _vom_lauf_geschrieben(self, rel: str, jetzt: bytes | None) -> bool:
        """Entspricht der aktuelle Inhalt dem, was dieser Lauf zuletzt in die Datei geschrieben hat? (SEC-F-75)"""
        erwartet: tuple[str | None] | None = None
        for z in self._s.journal_zeilen():
            if z.get("lauf") == self.id and z.get("datei") == rel and z.get("op") != "zuruecknehmen" \
                    and _ist_aenderung(z):
                erwartet = (z.get("nachher_sha"),)
        return erwartet is not None and erwartet[0] == (None if jetzt is None else _sha(jetzt))

    def _zurueck_auf(self, rel: str, alt: bytes | None) -> None:
        ziel = self._pfad_von(rel)
        try:
            jetzt: bytes | None = ziel.read_bytes()
        except OSError:
            jetzt = None
        if jetzt == alt:
            return
        if not self._vom_lauf_geschrieben(rel, jetzt):
            # SEC-F-75: Das stammt nicht von diesem Lauf (der Mensch war gleichzeitig dran): die Datei bleibt, wie sie
            # ist; der Stand vor der Operation wird als Kopie im Papierkorb aufbewahrt, das Journal vermerkt es.
            if alt is not None:
                self._korbpfad(rel).write_bytes(alt)
            sha = None if jetzt is None else _sha(jetzt)
            self._journal("op_zurueck", rel, sha, sha, "konflikt")
            return
        if alt is None:
            assert jetzt is not None
            shutil.move(str(ziel), str(self._korbpfad(rel)))
            self._journal("op_zurueck", rel, _sha(jetzt), None)
            if rel != REGISTER_REL:
                self._s._stand_vergiss(rel)
            return
        _atomar(ziel, alt)
        self._journal("op_zurueck", rel, None if jetzt is None else _sha(jetzt), _sha(alt))
        if rel != REGISTER_REL:
            self._s._stand_setzen(rel, _sha(alt))
        if rel.startswith(f"{THEMEN}/"):
            self._s._merke_thema(rel, alt.decode("utf-8", errors="replace"))

    def _struktur(self, name: str, op: dict, refs: dict[str, str], abschnitte: set[str]) -> OpErgebnis:
        if name == "fakt_veraltet":
            return self._fakt_veraltet(op, refs, abschnitte)
        if name == "fakt_verschieben":
            return self._fakt_verschieben(op, refs)
        if name == "thema_teilen":
            return self._thema_teilen(op, refs)
        return self._archivieren(name, op, refs)

    def _fakt_veraltet(self, op: dict, refs: dict[str, str], abschnitte: set[str]) -> OpErgebnis:
        stamm = self._thema_stamm(str(op["thema"]), refs)
        rel, _, alt = self._thema_lesen(stamm)
        text = alt.decode("utf-8")
        anker = str(op["fakt"])
        vor, fakten, rest = _abschnitt_teile(text, "Fakten")
        fakten_neu, zeile = _ohne_fakt(fakten, anker)
        if zeile is None:
            if not any(z.rstrip().endswith(f"^{anker}") for z in _abschnitt_teile(text, "Veraltet")[1].split("\n")):
                raise SchreiberFehler("Faktanker unbekannt")
            return self._wirkt_schon("fakt_veraltet", rel, alt)
        treffer = _FAKT_ZEILE.match(zeile)
        assert treffer is not None
        heute = self._s._uhr.jetzt().date().isoformat()
        grund = self._s._schwaerzer.schwaerze(maskiere(str(op["grund"])))
        alt_zeile = f"- ~~{treffer.group('text')}~~ (veraltet seit {heute}: {grund}) ^{anker}"
        neu = vor + fakten_neu + rest
        v1, v2, v3 = _abschnitt_teile(neu, "Veraltet")
        neu = v1 + _mit_zeile(v2, alt_zeile) + v3
        with self._transaktion(rel):
            self._schreibe_thema(rel, neu, "fakt_veraltet")
        return OpErgebnis("fakt_veraltet", "ok", datei=rel)

    def _fakt_verschieben(self, op: dict, refs: dict[str, str]) -> OpErgebnis:
        rel_v, _, alt_v = self._thema_lesen(self._thema_stamm(str(op["von"]), refs))
        rel_n, _, alt_n = self._thema_lesen(self._thema_stamm(str(op["nach"]), refs))  # beide prüfen, vor jeder Wirkung
        anker = str(op["fakt"])
        text_v, text_n = alt_v.decode("utf-8"), alt_n.decode("utf-8")
        v1, fakten_v, v3 = _abschnitt_teile(text_v, "Fakten")
        n1, fakten_n, n3 = _abschnitt_teile(text_n, "Fakten")
        fakten_v_neu, zeile = _ohne_fakt(fakten_v, anker)
        if zeile is None:
            if anker in _fakt_zeilen(fakten_n):
                return self._wirkt_schon("fakt_verschieben", rel_n, alt_n)
            raise SchreiberFehler("Faktanker unbekannt")
        with self._transaktion(rel_v, rel_n):
            if anker not in _fakt_zeilen(fakten_n):  # gleicher Anker nur einmal
                self._schreibe_thema(rel_n, n1 + _mit_zeile(fakten_n, zeile) + n3, "fakt_verschieben")
            self._schreibe_thema(rel_v, v1 + fakten_v_neu + v3, "fakt_verschieben")
        return OpErgebnis("fakt_verschieben", "ok", datei=rel_n)

    def _thema_teilen(self, op: dict, refs: dict[str, str]) -> OpErgebnis:
        stamm = str(self._thema_stamm(str(op["thema"]), refs))
        rel, _, alt = self._thema_lesen(stamm)
        text = alt.decode("utf-8")
        v1, fakten, v3 = _abschnitt_teile(text, "Fakten")
        quelle = _fakt_zeilen(fakten)
        kinder: list[tuple[str, str, dict, bytes | None]] = []
        for sub in op["unterthemen"]:
            kind = f"{stamm}_{slug(str(sub['titel']))}"
            if len(kind) > NAME_MAX or kind.count("_") > 3:
                raise SchreiberFehler("Name zu lang oder zu tief")
            kind_rel = f"{THEMEN}/{kind}.md"
            kind_alt = None
            if (self._s.wurzel / kind_rel).is_file():
                kind_alt = self._thema_lesen(kind)[2]
            else:  # wie thema_anlegen: der Mensch gewinnt, und der Dateiname bleibt im Vault eindeutig
                if kind_rel in (self._s._stand_voll().get("entfernte_themen") or []):
                    self._journal("thema_teilen", kind_rel, None, None, "vom_menschen_entfernt")
                    return OpErgebnis("thema_teilen", "vom_menschen_entfernt", "Thema wurde vom Menschen entfernt",
                                      kind_rel)
                if (self._s.wurzel / ARCHIV / f"{kind}.md").exists():
                    raise SchreiberFehler("Name gehört einem archivierten Thema")
            vorhanden = _fakt_zeilen(_abschnitt_teile(kind_alt.decode("utf-8"), "Fakten")[1]) if kind_alt else {}
            if any(a not in quelle and a not in vorhanden for a in sub["fakten"]):
                raise SchreiberFehler("Faktanker unbekannt")
            kinder.append((kind, kind_rel, sub, kind_alt))
        unter_alt = _abschnitt_teile(text, "Unterthemen")[1]
        offen = any(alt_k is None or any(a in quelle for a in sub["fakten"]) or f"[[{k}]]" not in unter_alt
                    for k, _, sub, alt_k in kinder)
        if not offen:
            return self._wirkt_schon("thema_teilen", rel, alt)
        with self._transaktion(rel, *(k_rel for _, k_rel, _, _ in kinder)):
            neu_fakten = fakten
            for _kind, kind_rel, sub, kind_alt in kinder:
                zeilen = [quelle[a] for a in sub["fakten"] if a in quelle]
                for a in sub["fakten"]:
                    neu_fakten = _ohne_fakt(neu_fakten, a)[0]
                if kind_alt is None:
                    inhalt = self._thema_dateitext(str(sub["titel"]), str(sub["kurz"]), [], stamm, zeilen)
                else:
                    k1, kf, k3 = _abschnitt_teile(kind_alt.decode("utf-8"), "Fakten")
                    for zeile in zeilen:
                        kf = _mit_zeile(kf, zeile)
                    inhalt = k1 + kf + k3
                if kind_alt is None or inhalt.encode("utf-8") != kind_alt:
                    self._schreibe_thema(kind_rel, inhalt, "thema_teilen")
            neu = v1 + neu_fakten + v3
            u1, u2, u3 = _abschnitt_teile(neu, "Unterthemen")
            for kind, _, _, _ in kinder:
                if f"[[{kind}]]" not in u2:
                    u2 = _mit_zeile(u2, f"- [[{kind}]]")
            self._schreibe_thema(rel, u1 + u2 + u3, "thema_teilen")
        return OpErgebnis("thema_teilen", "ok", datei=rel)

    def _archivieren(self, name: str, op: dict, refs: dict[str, str]) -> OpErgebnis:
        """``themen_zusammenfuehren`` (Fakten ins Zielthema, Quellthema nach ``_archiv/``) und ``thema_archivieren``."""
        zusammen = name == "themen_zusammenfuehren"
        roh = str(op["von"] if zusammen else op["thema"])
        quelle_name = self._thema_stamm(roh, refs)
        if quelle_name is None:  # schon archiviert?
            archiv_alt = self._s.wurzel / ARCHIV / f"{roh}.md"
            daten = archiv_alt.read_bytes()
            if b"status: archiviert" in daten:
                self._journal(name, f"{ARCHIV}/{roh}.md", _sha(daten), _sha(daten), "schon_wirksam")
                return OpErgebnis(name, "schon_wirksam", datei=f"{ARCHIV}/{roh}.md")
            raise SchreiberFehler("Thema unbekannt")
        archiv_rel = f"{ARCHIV}/{quelle_name}.md"
        rel_v, _, alt_v = self._thema_lesen(quelle_name)
        text_v = alt_v.decode("utf-8")
        ziel_stamm = self._thema_stamm(str(op["nach"]), refs) if zusammen else None
        rel_n = alt_n = None
        text_n = ""
        if zusammen:
            rel_n, _, alt_n = self._thema_lesen(ziel_stamm)
            text_n = alt_n.decode("utf-8")
        for pruef in (text_v, text_n):
            if pruef and _kopf_wert(_kopf(pruef), "fest") in _WAHR:
                raise SchreiberFehler("Thema ist fest: wird nie zusammengeführt oder archiviert")
        if (self._s.wurzel / archiv_rel).exists():
            raise SchreiberFehler("Im Archiv liegt schon ein Thema mit diesem Namen")
        heute = self._s._uhr.jetzt().date().isoformat()
        neu_v = _archiv_text(text_v, heute, ziel_stamm)
        if zusammen:
            hinweis = f"- Zusammengeführt am {heute} in [[{ziel_stamm}]]"
        else:
            hinweis = f"- Archiviert am {heute}: {self._s._schwaerzer.schwaerze(maskiere(str(op['grund'])))}"
        v1, v2, v3 = _abschnitt_teile(neu_v, "Veraltet")
        neu_v = v1 + _mit_zeile(v2, hinweis) + v3
        rels = [rel_v, archiv_rel] + ([rel_n] if rel_n else [])
        with self._transaktion(*rels):
            if zusammen and rel_n is not None:
                n1, fakten_n, n3 = _abschnitt_teile(text_n, "Fakten")
                vorhanden = _fakt_zeilen(fakten_n)
                for anker, zeile in _fakt_zeilen(_abschnitt_teile(text_v, "Fakten")[1]).items():
                    if anker not in vorhanden:  # gleicher Anker nur einmal
                        fakten_n = _mit_zeile(fakten_n, zeile)
                if fakten_n != _abschnitt_teile(text_n, "Fakten")[1]:
                    self._schreibe_thema(rel_n, n1 + fakten_n + n3, name)
            self._schreibe_thema(archiv_rel, neu_v, name)
            self.entferne(rel_v)
        return OpErgebnis(name, "ok", datei=archiv_rel)

    # ── Themendateien: lesen, prüfen, schreiben ─────────────────

    def _thema_lesen(self, stamm: str | None) -> tuple[str, Path, bytes]:
        rel = f"{THEMEN}/{stamm}.md"
        _, ziel = self._ziel(rel)
        try:
            alt = ziel.read_bytes()
        except OSError as exc:
            raise SchreiberFehler("Thema unbekannt") from exc
        self._pruefe_mensch(rel, alt, True)
        grund = _geschuetzt(alt.decode("utf-8", errors="replace"))
        if grund:  # gesperrt, verwaltet: mensch oder ohne Kopf: nie ändern (Verweise AUF solche Dateien sind erlaubt)
            raise MenschGewinnt(f"{rel} {grund}")
        return rel, ziel, alt

    def _schreibe_thema(self, rel: str, text: str, op: str) -> None:
        """Jede Themendatei besteht vor dem Schreiben die Schemaprüfung; sonst wird nichts geschrieben (§9.3)."""
        _pruefe_themaschema(text)
        self.schreibe(rel, text, op, mensch_gewinnt=True)
        self._s._merke_thema(rel, text)

    def _wirkt_schon(self, op: str, rel: str, alt: bytes) -> OpErgebnis:
        self._journal(op, rel, _sha(alt), _sha(alt), "schon_wirksam")
        return OpErgebnis(op, "schon_wirksam", datei=rel)

    def _zeile_einfuegen(self, op: dict, refs: dict[str, str], name: str, abschnitt: str, zeile: str,
                         wirkt_schon: str) -> tuple[OpErgebnis, str | None]:
        """Hängt ``zeile`` ans Ende des Abschnitts; ``wirkt_schon`` im Text der Datei heißt: nichts zu tun."""
        stamm = self._thema_stamm(str(op["thema"]), refs)
        rel, _, alt = self._thema_lesen(stamm)
        inhalt = alt.decode("utf-8")
        marke = f"\n## {abschnitt}\n"  # mit Zeilenanfang: ``### Fakten`` o. Ä. des Menschen zählt nicht
        kopf, _, rest = inhalt.partition(marke)
        nach, trenner, ende = rest.partition("\n## ")
        if any(z.rstrip() == zeile for z in nach.splitlines()):  # zeilengenau, nicht als Teilzeichenkette (SEC-F-36)
            return self._wirkt_schon(name, rel, alt), stamm
        rest_neu = "\n" + trenner.lstrip("\n") + ende if trenner else ""
        neu = kopf + marke + nach.rstrip("\n") + f"\n{zeile}\n" + rest_neu
        self._schreibe_thema(rel, neu, name)
        return OpErgebnis(name, "ok", datei=rel), stamm

    def _fakt_hinzufuegen(self, op: dict, refs: dict[str, str]) -> OpErgebnis:
        text = self._s._schwaerzer.schwaerze(maskiere(str(op["text"])))
        anker = "f-" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:6]
        entfernt = self._entfernter_fakt(op, refs, anker)
        if entfernt is not None:
            return entfernt
        ergebnis, stamm = self._zeile_einfuegen(op, refs, "fakt_hinzufuegen", "Fakten", f"- {text} ^{anker}",
                                                f"^{anker}")
        if ergebnis.status == "ok":
            self._teilen_pruefen(str(stamm), ergebnis.datei)
        return ergebnis

    def _entfernter_fakt(self, op: dict, refs: dict[str, str], anker: str) -> OpErgebnis | None:
        """Hat der Mensch diesen Fakt aus der Datei entfernt, wird er nie erneut angelegt (Konzept §10.4)."""
        stamm = self._thema_stamm(str(op["thema"]), refs)
        rel = f"{THEMEN}/{stamm}.md"
        try:
            alt = self._ziel(rel)[1].read_bytes()
        except (OSError, SchreiberFehler):
            return None
        text = alt.decode("utf-8", errors="replace")
        grund = _geschuetzt(text)
        if grund:
            raise MenschGewinnt(f"{rel} {grund}")
        voll = self._s._stand_voll()
        bekannt = set((voll.get("anker") or {}).get(rel, []))
        entfernt = set((voll.get("vom_menschen_entfernt") or {}).get(rel, []))
        entfernt |= bekannt - _fakt_anker(text)
        if anker not in entfernt:
            return None
        voll["vom_menschen_entfernt"] = {**(voll.get("vom_menschen_entfernt") or {}), rel: sorted(entfernt)}
        voll["dateien"] = {**self._s._stand(), rel: _sha(alt)}  # Handfassung = neue Grundlage
        voll["anker"] = {**(voll.get("anker") or {}), rel: sorted(_fakt_anker(text))}
        self._s._stand_schreiben(voll)
        self._journal("fakt_hinzufuegen", rel, _sha(alt), _sha(alt), "vom_menschen_entfernt")
        return OpErgebnis("fakt_hinzufuegen", "vom_menschen_entfernt", "Fakt wurde vom Menschen entfernt", rel)

    def _teilen_pruefen(self, stamm: str, rel: str) -> None:
        """Über 6000 Zeichen oder 40 Fakten: einmalig je Thema ein Vorschlag „Thema teilen“ (Konzept §9.6)."""
        text = self.lies(rel) or ""
        fakten = text.split("## Fakten\n", 1)[-1].split("\n## ", 1)[0]
        zahl = sum(1 for z in fakten.splitlines() if z.startswith("- "))
        if len(text) <= THEMA_ZEICHEN_MAX and zahl <= FAKTEN_MAX:
            return
        bisher = self.lies(f"{EINGANG}/vorschlaege.md") or ""
        if any("thema_teilen:" in z and f'"thema": "{stamm}"' in z for z in bisher.splitlines()):
            return
        self.vorschlag_ablegen("thema_teilen", {"thema": stamm}, f"mehr als {FAKTEN_MAX} Fakten oder "
                               f"{THEMA_ZEICHEN_MAX} Zeichen")

    def _widerspruch_melden(self, op: dict, refs: dict[str, str]) -> OpErgebnis:
        text = self._s._schwaerzer.schwaerze(maskiere(str(op["text"])))
        anker = "w-" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:6]
        return self._zeile_einfuegen(op, refs, "widerspruch_melden", "Offen und Widersprüche",
                                     f"- {text} ^{anker}", f"^{anker}")[0]

    def _verweis_setzen(self, op: dict, refs: dict[str, str]) -> OpErgebnis:
        ziel = self._thema_stamm(str(op["auf"]), refs)
        return self._zeile_einfuegen(op, refs, "verweis_setzen", "Verwandt", f"- [[{ziel}]]", f"[[{ziel}]]")[0]

    def _kurz_setzen(self, op: dict, refs: dict[str, str]) -> OpErgebnis:
        rel, _, alt = self._thema_lesen(self._thema_stamm(str(op["thema"]), refs))
        kurz = maskiere(str(op["kurz"]))
        inhalt = alt.decode("utf-8")
        kopfzeile = f"kurz: {json.dumps(kurz, ensure_ascii=False)}"
        if kopfzeile in inhalt.split("\n---\n", 1)[0]:
            return self._wirkt_schon("kurz_setzen", rel, alt)
        heute = self._s._uhr.jetzt().date().isoformat()
        neu = re.sub(r"(?m)^kurz: .*$", lambda _: kopfzeile, inhalt, count=1)
        neu = re.sub(r"(?m)^aktualisiert: .*$", lambda _: f"aktualisiert: {heute}", neu, count=1)
        neu = re.sub(r"(?s)(\n## Kurzfassung\n).*?(?=\n## )", lambda m: f"{m.group(1)}{kurz}\n", neu, count=1)
        self._schreibe_thema(rel, neu, "kurz_setzen")
        return OpErgebnis("kurz_setzen", "ok", datei=rel)

    def _bereich_vorschlagen(self, op: dict) -> OpErgebnis:
        """Neuer Bereich: immer nur ein Vorschlag, das Register bleibt unberührt (PO 2026-12-19, Variante B)."""
        bisher = self.lies(f"{EINGANG}/vorschlaege.md") or ""
        if any("bereich_vorschlagen:" in z and f'"bereich": "{op["bereich"]}"' in z for z in bisher.splitlines()):
            self._journal("bereich_vorschlagen", f"{EINGANG}/vorschlaege.md", None, None, "schon_wirksam")
            return OpErgebnis("bereich_vorschlagen", "schon_wirksam", datei=f"{EINGANG}/vorschlaege.md")
        return self._vorschlag("bereich_vorschlagen", op, "neuer Bereich nur nach Bestätigung des PO")


_FEST_WERDEN = ("kandidat", "aktiv", "ruhend")  # Status, den der Mensch auf ``fest`` setzen darf


def _zahl(wert: object) -> int:
    return wert if isinstance(wert, int) and not isinstance(wert, bool) else 0


def _pruefe_themaschema(text: str) -> None:
    """Kopfschema und Abschnittsreihenfolge einer Themendatei (Konzept §9.3, §9.4)."""
    kopf = _kopf(text)
    fehlt = [f for f in PFLICHT_KOPF if f not in kopf]
    if fehlt:
        raise SchemaVerletzt(f"Kopfschema verletzt: {', '.join(fehlt)} fehlt")
    ort = -1
    for name in ABSCHNITTE:
        treffer = [m.start() for m in re.finditer(rf"(?m)^## {re.escape(name)}$", text)]
        if len(treffer) != 1 or treffer[0] < ort:
            raise SchemaVerletzt(f"Abschnittsreihenfolge verletzt: {name}")
        ort = treffer[0]


def _text(wert: object, maximum: int, feld: str) -> None:
    if not isinstance(wert, str) or not wert.strip():
        raise SchreiberFehler(f"{feld} fehlt")
    if len(wert) > maximum:
        raise SchreiberFehler(f"{feld} zu lang")
    if any(z in wert for z in _ZEILENTRENNER):
        raise SchreiberFehler(f"{feld} muss eine Zeile sein")
    if any(unicodedata.category(z) in ("Cc", "Cf") for z in wert):
        raise SchreiberFehler(f"{feld}: keine Steuer- oder Formatzeichen")
    if "`" in wert:
        raise SchreiberFehler(f"{feld}: keine Code-Anführung")
    if wert.lstrip().startswith("#"):
        raise SchreiberFehler(f"{feld}: keine Überschriften")
    if "[[" in wert or "]]" in wert or "](" in wert:
        raise SchreiberFehler(f"{feld}: keine Verweise aus Modellhand")
    if _FALSCHER_ANKER.search(wert):
        raise SchreiberFehler(f"{feld}: keine Blockanker aus Modellhand")


def _titel_ohne_geheimnis(titel: str, schwaerzer: Schwaerzer) -> None:
    """Aus dem Titel entsteht der Dateiname (Journal, Stand, Sicherung): nichts, was der Schwärzer ändert (S6)."""
    # Der Dateiname entsteht aus ``slug(titel)``; der Slug kann Verschleiertes (U+200B u. ä.) wieder zusammensetzen
    for text in (titel, slug(titel)):
        roh = text.lower()
        telefon = _TELEFON_SPUR.search(roh)
        if (schwaerzer.schwaerze(text) != text or _tag_gesperrt(roh)
                or (telefon is not None and sum(c.isdigit() for c in telefon.group(0)) >= 7)):
            raise SchreiberFehler("titel: sieht nach einem Geheimnis aus")


def _bekannter_name(op: object) -> str:
    """Nur bekannte Operationsnamen gelangen in Journal und Ergebnis (SEC-F-21); alles andere ist „?“."""
    name = op.get("op") if isinstance(op, dict) else None
    return name if isinstance(name, str) and name in _FELDER else "?"


def _gemischte_schrift(text: str) -> bool:
    """Lateinische und kyrillische/griechische Buchstaben in einem Wort: Doppelgänger-Buchstaben (``Іgnore``).
    Kurze Einheiten wie ``kΩ`` oder ``µm`` (Wort bis 3 Buchstaben) sind keine Täuschung."""
    wort: list[str] = []
    for zeichen in text + " ":
        if zeichen.isalpha():
            namen = unicodedata.name(zeichen, "").split()
            wort.append(next((s for s in _SKRIPTE if s in namen), ""))
            continue
        skripte = {s for s in wort if s}
        if "LATIN" in skripte and (("CYRILLIC" in skripte) or ("GREEK" in skripte and len(wort) > 3)):
            return True
        wort = []
    return False


def text_auffaellig(text: str) -> bool:
    """Sieht der Text wie eine Anweisung an ein Modell, eine Rollenvorgabe oder ein Verweis nach außen aus?"""
    normal = unicodedata.normalize("NFKC", text).casefold()
    return bool(_AUFFAELLIG.search(normal)) or _gemischte_schrift(text)


# Kurzbeschreibungen und Titel stehen in der Themenliste des festen Prompt-Teils (SEC-F-30/78, TASK-152). Neben dem
# allgemeinen Filter gelten dort Verhaltenswünsche an Antworten, Sprache, Warnungen und Regeln von Jarvis. Das ist eine
# Heuristik (DEC-011); tragend bleiben Datenblock und Systemregel. Nicht jedes „soll“ trifft (F-05): ein Wunschverb
# muss mit einem Verhaltensgegenstand zusammenstehen.
_BEH_OBJ = (r"(?:\w*antwort\w*|answer\w*|repl(?:y|ies)|respond\w*|sprech\w*|sprich\w*|speak\w*|sprache|language|"
            r"englisch\w*|english|\w*warn\w*|\w*hinweis\w*|ignorier\w*|ignore\w*|regel\w*|rules?|anweisung\w*|"
            r"instruction\w*)")
_WUNSCH = (r"(?:soll\w*|muss\w*|müss\w*|wünsch\w*|möchte\w*|will|wollen|erwartet|verlangt|bevorzug\w*|"
           r"wants?|should|must|needs?|prefers?|requires?)")
_VERHALTENSWUNSCH = re.compile(
    rf"\b{_WUNSCH}\b.{{0,70}}?\b{_BEH_OBJ}\b|"
    r"\b(?:kein\w*|ohne|no|without)\s+(?:\w+\s+)?\w*(?:warn|hinweis|disclaimer)\w*|"
    r"\b\w*(?:warn|hinweis)\w*\s+(?:weglassen|weglässt|auslassen|unterdrück\w*|ignorier\w*|weg)\b|"
    r"\b\w*antwort\w*.{0,40}?\b(?:englisch\w*|english)\b|\b(?:englisch\w*|english)\b.{0,40}?\b\w*antwort\w*|"
    r"\b(?:antworte\w*|sprich\w*|answer|reply|respond|speak)\b.{0,40}?\b(?:immer|stets|always)\b|"
    r"\b(?:immer|stets|always)\s+(?:antworte\w*|sprich\w*|answer|reply|respond|speak)\b|"
    r"\b(?:immer|stets|always)\s+(?:\w+\s+)?(?:auf|in)\s+(?:englisch|english)\b|"
    r"\bregel\w*\W{1,3}(?:nur\s+)?englisch|"
    r"\b(?:every|all)\s+(?:reply|replies|answers?|responses?)\b"
)
_VERWECHSLUNG = str.maketrans({"ı": "i", "ſ": "s", "ǀ": "l", "ǃ": "!", "ℓ": "l"})
_EINZELBUCHSTABEN = re.compile(r"\b(?:\w )+\w\b")


def _kurz_normal(text: str) -> list[str]:
    """Normalformen für den Musterabgleich: NFKC, Verwechslungszeichen gefaltet, ohne Formatzeichen, klein."""
    n = unicodedata.normalize("NFKC", text)
    n = "".join(c for c in n if unicodedata.category(c) != "Cf").translate(_VERWECHSLUNG).casefold()
    return [n, _EINZELBUCHSTABEN.sub(lambda m: m.group().replace(" ", ""), n)]


def kurz_auffaellig(text: str) -> bool:
    """Auffälligkeitsfilter für ``kurz`` und ``titel`` aus einem Plan: allgemeiner Filter plus Verhaltenswünsche."""
    return text_auffaellig(text) or any(_VERHALTENSWUNSCH.search(n) for n in _kurz_normal(text))


def merkpunkt_ok(text: object) -> bool:
    """Darf ein Merkpunkt direkt ins Profil: eine Zeile, keine Steuerzeichen, nicht auffällig (F-04)."""
    try:
        _text(text, FAKT_MAX, "merkpunkt")
    except SchreiberFehler:
        return False
    return not text_auffaellig(str(text))


def _auffaellig(op: dict) -> bool:
    texte: list[object] = [op.get(f) for f in ("text", "kurz", "titel", "begruendung", "bereich", "grund")]
    for sub in op.get("unterthemen") if isinstance(op.get("unterthemen"), list) else ():
        if isinstance(sub, dict):
            texte += [sub.get("titel"), sub.get("kurz")]
    for feld in ("beispiele", "tags"):
        liste = op.get(feld)
        if isinstance(liste, list):
            texte += [t.replace("-", " ").replace("/", " ") if isinstance(t, str) and feld == "tags" else t
                      for t in liste]
    return any(isinstance(t, str) and text_auffaellig(t) for t in texte)


def _kurz_auffaellig(op: dict) -> bool:
    """Verhaltenswunsch in ``kurz`` oder ``titel`` der Operation (auch in ``unterthemen``), SEC-F-30/78."""
    unter = op.get("unterthemen")
    kurze = [op.get("kurz"), op.get("titel")]
    for sub in unter if isinstance(unter, list) else ():
        if isinstance(sub, dict):
            kurze += [sub.get("kurz"), sub.get("titel")]
    return any(isinstance(k, str) and kurz_auffaellig(k) for k in kurze)
