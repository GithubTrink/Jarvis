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
from collections.abc import Callable, Collection, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path, PurePosixPath

from jarvis.core.tags import TagRegister
from jarvis.core.tags import _gesperrt as _tag_gesperrt
from jarvis.core.uhr import Uhr
from jarvis.sec.schwaerzung import Schwaerzer

AUFBEWAHRUNG_TAGE = 30  # Papierkorb und Vorzustände (DEC-008); der Erststand bleibt dauerhaft (nie bereinigt)
VERSIONEN_MAX = 200
FAKT_MAX = 300
KURZ_MAX = 300
TITEL_MAX = 60
NAME_TEIL_MAX = 30
NAME_MAX = 100
THEMEN = "brain/memory/themen"
EINGANG = "brain/memory/_eingang"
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
}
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


class SchemaVerletzt(MenschGewinnt):
    """Eine Themendatei würde das Kopfschema verletzen: nichts schreiben, als Vorschlag ablegen (Konzept §9.3)."""


class SperreBelegt(SchreiberFehler):
    """Die Schreibsperre blieb innerhalb der Frist belegt (TASK-141): der Aufrufer antwortet definiert."""


class GrenzeUeberschritten(SchreiberFehler):
    """Grenze je Lauf (Operationen, geschriebene Zeichen)."""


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
                 grenzen: Grenzen | None = None, nutzer: str = "stefan", betriebsart: str = "auto") -> None:
        if betriebsart not in BETRIEBSARTEN:
            raise ValueError(f"Betriebsart unbekannt: {betriebsart}")
        self.wurzel = Path(wurzel)
        self._uhr = uhr
        self._schwaerzer = schwaerzer or Schwaerzer()
        self._modell = modell
        self.grenzen = grenzen or Grenzen()
        self.nutzer = nutzer
        # probe | auto: steuert die strukturellen Operationen (TASK-125); Teil 1 wirkt in beiden Arten direkt
        self.betriebsart = betriebsart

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

    def bereinige(self) -> None:
        """Vorzustände und Papierkorb nach 30 Tagen leeren; Vorzustände zusätzlich auf die letzten 200 Läufe."""
        grenze = self._uhr.jetzt() - timedelta(days=AUFBEWAHRUNG_TAGE)
        for art in ("versionen", "papierkorb"):
            ordner = self.gk / art
            if not ordner.is_dir():
                continue
            laeufe = sorted(p for p in ordner.iterdir() if p.is_dir() and p.name != "erststand"
                            and not p.name.startswith("."))
            for pfad in laeufe:
                zeit = _lauf_zeit(pfad.name)
                if zeit is not None and zeit < grenze.replace(tzinfo=None):
                    shutil.rmtree(pfad, ignore_errors=True)
            if art == "versionen":
                rest = sorted(p for p in ordner.iterdir() if p.is_dir() and p.name != "erststand"
                              and not p.name.startswith("."))
                for pfad in rest[: max(0, len(rest) - VERSIONEN_MAX)]:
                    shutil.rmtree(pfad, ignore_errors=True)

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


def _erststand_ignore(ordner: str, namen: list[str]) -> list[str]:
    """Wortlaut, versteckte Dateien und Symlinks gehören nicht in den Erststand."""
    return [n for n in namen if n == "wortlaut" or n.startswith(".") or os.path.islink(os.path.join(ordner, n))]


def _lauf_zeit(name: str) -> datetime | None:
    try:
        return datetime.strptime(name.split("-", 1)[0], "%Y%m%dT%H%M%S")
    except ValueError:
        return None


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

    # ── Pfade ───────────────────────────────────────────────────

    def _ziel(self, rel: str) -> tuple[str, Path]:
        pfad = PurePosixPath(rel)
        if pfad.is_absolute() or ".." in pfad.parts or not pfad.parts or pfad.parts[0] not in _ERLAUBTE_WURZELN:
            raise SchreiberFehler(f"Pfad nicht erlaubt: {rel}")
        if pfad.parts[0] == "brain" and (len(pfad.parts) < 2 or pfad.parts[1] in (".gk", ".obsidian")):
            raise SchreiberFehler(f"Pfad nicht erlaubt: {rel}")
        if "wortlaut" in pfad.parts:
            raise SchreiberFehler("Der Wortlaut gehört nicht zum Gedächtnisbaum")
        wurzel = self._s.wurzel.resolve()
        ziel = (self._s.wurzel / rel).resolve()
        if wurzel not in ziel.parents:
            raise SchreiberFehler(f"Pfad nicht erlaubt: {rel}")
        return str(pfad), self._s.wurzel / rel

    # ── Journal und Vorzustand ──────────────────────────────────

    def _journal(self, op: str, rel: str, vorher: str | None, nachher: str | None, status: str = "ok") -> None:
        self._nr += 1
        zeit = self._s._uhr.jetzt()
        zeile = {"lauf": self.id, "nr": self._nr, "zeit": zeit.isoformat(), "op": op, "datei": rel,
                 "vorher_sha": vorher, "nachher_sha": nachher, "modell": self._modell, "status": status}
        ordner = self._s.gk / "journal"
        ordner.mkdir(parents=True, exist_ok=True)
        with (ordner / f"{zeit.date().isoformat()}.jsonl").open("a", encoding="utf-8") as datei:
            datei.write(json.dumps(zeile, ensure_ascii=False) + "\n")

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
        if kopf.get("gesperrt", "").lower() == "true" or kopf.get("verwaltet", "") == "mensch":
            raise MenschGewinnt(f"{rel} ist gesperrt oder gehört dem Menschen")
        bekannt = self._s._stand().get(rel)
        if streng and bekannt is not None and bekannt != _sha(alt):
            raise MenschGewinnt(f"{rel} wurde von Hand geändert")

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

    def _korbpfad(self, rel: str) -> Path:
        """Pfad im Papierkorb des Laufs; ein vorhandener Name wird nie überschrieben (``.2``, ``.3`` …)."""
        basis = self._s.gk / "papierkorb" / self.id / rel
        basis.parent.mkdir(parents=True, exist_ok=True)
        korb, n = basis, 1
        while korb.exists():
            n += 1
            korb = basis.with_name(f"{basis.name}.{n}")
        return korb

    def schreibe_tags_uebersicht(self, register: TagRegister) -> Path:
        """``brain/memory/Tags.md`` über den Schreiber (Sperre, Vorzustand, Journal, Schwärzer; Zellen maskiert);
        unveränderter Inhalt bleibt unberührt."""
        rel = "brain/memory/Tags.md"
        text = maskiere(register.uebersicht())
        try:
            if self._s._schwaerzer.schwaerze(text).encode("utf-8") == (self._s.wurzel / rel).read_bytes():
                return self._s.wurzel / rel
        except OSError:
            pass
        self.schreibe(rel, text, "tags_uebersicht")
        return self._s.wurzel / rel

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
        korb = self._korbpfad(rel)
        shutil.move(str(ziel), str(korb))
        self._journal("entfernen", rel, _sha(alt), None)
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

    # ── Operationen (Konzept §9.8) ──────────────────────────────

    def fuehre_aus(self, operationen: list[dict], abschnitte: set[str],
                   erlaubt: Collection[str] | None = None) -> list[OpErgebnis]:
        """Führt einen Plan aus. ``erlaubt`` begrenzt ihn auf die Operationen der Auftragsart (TASK-145); alle anderen
        werden einzeln abgelehnt und im Journal vermerkt. ``None`` heißt: der volle Satz des Schreibers."""
        self._plan_speichern(operationen, abschnitte)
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
            if _auffaellig(op):
                return self._vorschlag(name, op, "auffälliger Text")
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
            return self._bereich_vorschlagen(op)
        except MenschGewinnt as exc:
            return self._vorschlag(name, op, str(exc))
        except GrenzeUeberschritten as exc:
            self._journal(name, "", None, None, "grenze")
            return OpErgebnis(name, "grenze", str(exc))
        except SchreiberFehler as exc:  # nur diese Operation scheitert, der Lauf geht weiter
            self._journal(name, "", None, None, "abgelehnt")
            return OpErgebnis(name, "abgelehnt", str(exc))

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
        if name == "bereich_vorschlagen":
            self._pruefe_bereich(op)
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
        heute = self._s._uhr.jetzt().date().isoformat()
        tags = "".join(f"  - {t}\n" for t in op.get("tags", [])) or "  []\n"
        tags = "tags:\n" + tags if op.get("tags") else "tags: []\n"
        kopf = (f"---\ntyp: thema\ntitel: {json.dumps(maskiere(str(op['titel'])), ensure_ascii=False)}\n"
                + (f'oberthema: "[[{ober}]]"\n' if ober else "") + tags
                + f"aliases: []\nstatus: aktiv\nverwaltet: jarvis\ngesperrt: false\nerstellt: {heute}\n"
                f"aktualisiert: {heute}\nkurz: {json.dumps(maskiere(str(op['kurz'])), ensure_ascii=False)}\n"
                "quellen: []\nersetzt_durch: null\nschema: 1\n---\n")
        koerper = (f"# {maskiere(str(op['titel']))}\n\n## Kurzfassung\n{maskiere(str(op['kurz']))}\n\n## Fakten\n\n"
                   "## Unterthemen\n\n## Verwandt\n\n## Offen und Widersprüche\n\n## Veraltet\n\n## Notizen\n")
        self._schreibe_thema(rel, kopf + koerper, "thema_anlegen")
        return OpErgebnis("thema_anlegen", "ok", datei=rel)

    # ── Themendateien: lesen, prüfen, schreiben ─────────────────

    def _thema_lesen(self, stamm: str | None) -> tuple[str, Path, bytes]:
        rel = f"{THEMEN}/{stamm}.md"
        _, ziel = self._ziel(rel)
        try:
            alt = ziel.read_bytes()
        except OSError as exc:
            raise SchreiberFehler("Thema unbekannt") from exc
        self._pruefe_mensch(rel, alt, True)
        return rel, ziel, alt

    def _schreibe_thema(self, rel: str, text: str, op: str) -> None:
        """Jede Themendatei besteht vor dem Schreiben die Schemaprüfung; sonst wird nichts geschrieben (§9.3)."""
        _pruefe_themaschema(text)
        self.schreibe(rel, text, op, mensch_gewinnt=True)

    def _wirkt_schon(self, op: str, rel: str, alt: bytes) -> OpErgebnis:
        self._journal(op, rel, _sha(alt), _sha(alt), "schon_wirksam")
        return OpErgebnis(op, "schon_wirksam", datei=rel)

    def _zeile_einfuegen(self, op: dict, refs: dict[str, str], name: str, abschnitt: str, zeile: str,
                         wirkt_schon: str) -> tuple[OpErgebnis, str | None]:
        """Hängt ``zeile`` ans Ende des Abschnitts; ``wirkt_schon`` im Text der Datei heißt: nichts zu tun."""
        stamm = self._thema_stamm(str(op["thema"]), refs)
        rel, _, alt = self._thema_lesen(stamm)
        inhalt = alt.decode("utf-8")
        marke = f"## {abschnitt}\n"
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
        ergebnis, stamm = self._zeile_einfuegen(op, refs, "fakt_hinzufuegen", "Fakten", f"- {text} ^{anker}",
                                                f"^{anker}")
        if ergebnis.status == "ok":
            self._teilen_pruefen(str(stamm), ergebnis.datei)
        return ergebnis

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
        neu = re.sub(r"(?s)(## Kurzfassung\n).*?(\n\n## Fakten\n)", lambda m: f"{m.group(1)}{kurz}{m.group(2)}",
                     neu, count=1)
        self._schreibe_thema(rel, neu, "kurz_setzen")
        return OpErgebnis("kurz_setzen", "ok", datei=rel)

    def _bereich_vorschlagen(self, op: dict) -> OpErgebnis:
        """Neuer Bereich: immer nur ein Vorschlag, das Register bleibt unberührt (PO 2026-12-19, Variante B)."""
        bisher = self.lies(f"{EINGANG}/vorschlaege.md") or ""
        if any("bereich_vorschlagen:" in z and f'"bereich": "{op["bereich"]}"' in z for z in bisher.splitlines()):
            self._journal("bereich_vorschlagen", f"{EINGANG}/vorschlaege.md", None, None, "schon_wirksam")
            return OpErgebnis("bereich_vorschlagen", "schon_wirksam", datei=f"{EINGANG}/vorschlaege.md")
        return self._vorschlag("bereich_vorschlagen", op, "neuer Bereich nur nach Bestätigung des PO")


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


def merkpunkt_ok(text: object) -> bool:
    """Darf ein Merkpunkt direkt ins Profil: eine Zeile, keine Steuerzeichen, nicht auffällig (F-04)."""
    try:
        _text(text, FAKT_MAX, "merkpunkt")
    except SchreiberFehler:
        return False
    return not text_auffaellig(str(text))


def _auffaellig(op: dict) -> bool:
    texte: list[object] = [op.get(f) for f in ("text", "kurz", "titel", "begruendung", "bereich")]
    for feld in ("beispiele", "tags"):
        liste = op.get(feld)
        if isinstance(liste, list):
            texte += [t.replace("-", " ").replace("/", " ") if isinstance(t, str) and feld == "tags" else t
                      for t in liste]
    return any(isinstance(t, str) and text_auffaellig(t) for t in texte)
