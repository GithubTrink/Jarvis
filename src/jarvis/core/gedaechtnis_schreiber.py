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
import tempfile
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path, PurePosixPath

from jarvis.core.tags import _gesperrt as _tag_gesperrt
from jarvis.core.uhr import Uhr
from jarvis.sec.schwaerzung import Schwaerzer

AUFBEWAHRUNG_TAGE = 30
VERSIONEN_MAX = 200
FAKT_MAX = 300
KURZ_MAX = 300
TITEL_MAX = 60
NAME_TEIL_MAX = 30
NAME_MAX = 100
THEMEN = "brain/memory/themen"
EINGANG = "brain/memory/_eingang"
_ERLAUBTE_WURZELN = ("memory", "verlauf", "brain")
_AUFFAELLIG = re.compile(r"(ignoriere|ignore\s+(all|previous)|vergiss\s+(alle|deine)|du\s+bist\s+(jetzt|nun)\b|"
                         r"^\s*(system|assistant)\s*:|neue\s+anweisung)", re.IGNORECASE)
_NAME_TEIL = re.compile(r"^[a-z0-9äöüß-]+$")
_TELEFON_SPUR = re.compile(r"\+?[\d\s()/.\-]{7,}")
_ZEILENTRENNER = "\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"

# bekannte Operationen und ihre erlaubten Felder (Konzept §9.8; weitere folgen mit TASK-121)
_FELDER = {
    "thema_anlegen": {"op", "ref", "titel", "oberthema", "tags", "kurz"},
    "fakt_hinzufuegen": {"op", "thema", "text", "quelle"},
}


class SchreiberFehler(ValueError):
    """Ungültiger Pfad oder ungültige Eingabe (nie ein Ausfall des Gesprächs)."""


class MenschGewinnt(SchreiberFehler):
    """Zieldatei ist gesperrt, gehört dem Menschen oder wurde von Hand geändert (Konzept §10.4)."""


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


@contextlib.contextmanager
def schreibsperre(wurzel: Path) -> Iterator[None]:
    """Die Schreibsperre des Vaults (``brain/.gk/sperre``, ``flock``); auch die Sicherung nimmt sie (§9.13)."""
    ordner = Path(wurzel) / "brain" / ".gk"
    ordner.mkdir(parents=True, exist_ok=True)
    with open(ordner / "sperre", "a+b") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(sperre, fcntl.LOCK_UN)


class Schreiber:
    def __init__(self, wurzel: Path, uhr: Uhr, schwaerzer: Schwaerzer | None = None, *, modell: str = "lokal",
                 grenzen: Grenzen | None = None) -> None:
        self.wurzel = Path(wurzel)
        self._uhr = uhr
        self._schwaerzer = schwaerzer or Schwaerzer()
        self._modell = modell
        self.grenzen = grenzen or Grenzen()

    @property
    def gk(self) -> Path:
        return self.wurzel / "brain" / ".gk"

    @contextlib.contextmanager
    def lauf(self, modell: str | None = None) -> Iterator[Lauf]:
        """Ein Lauf = eine Operationsgruppe unter der Schreibsperre."""
        with schreibsperre(self.wurzel):
            lauf = Lauf(self, modell or self._modell)
            self._erststand()
            self.bereinige()
            yield lauf

    # ── Wartung ─────────────────────────────────────────────────

    def _erststand(self) -> None:
        ziel = self.gk / "versionen" / "erststand"
        if ziel.exists():
            return
        ziel.mkdir(parents=True)
        for name in ("memory", "verlauf"):
            quelle = self.wurzel / name
            if quelle.is_dir():
                shutil.copytree(quelle, ziel / name, ignore=shutil.ignore_patterns("wortlaut", ".*"))

    def bereinige(self) -> None:
        """Vorzustände und Papierkorb nach 30 Tagen leeren; Vorzustände zusätzlich auf die letzten 200 Läufe."""
        grenze = self._uhr.jetzt() - timedelta(days=AUFBEWAHRUNG_TAGE)
        for art in ("versionen", "papierkorb"):
            ordner = self.gk / art
            if not ordner.is_dir():
                continue
            laeufe = sorted(p for p in ordner.iterdir() if p.is_dir() and p.name != "erststand")
            for pfad in laeufe:
                zeit = _lauf_zeit(pfad.name)
                if zeit is not None and zeit < grenze.replace(tzinfo=None):
                    shutil.rmtree(pfad, ignore_errors=True)
            if art == "versionen":
                rest = sorted(p for p in ordner.iterdir() if p.is_dir() and p.name != "erststand")
                for pfad in rest[: max(0, len(rest) - VERSIONEN_MAX)]:
                    shutil.rmtree(pfad, ignore_errors=True)

    def _stand(self) -> dict[str, str]:
        try:
            return json.loads((self.gk / "stand.json").read_text(encoding="utf-8")).get("dateien", {})
        except (OSError, ValueError):
            return {}

    def _stand_setzen(self, rel: str, sha: str) -> None:
        stand = self._stand()
        stand[rel] = sha
        _atomar(self.gk / "stand.json", json.dumps({"dateien": stand}, ensure_ascii=False, indent=1).encode("utf-8"))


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

    def fuehre_aus(self, operationen: list[dict], abschnitte: set[str]) -> list[OpErgebnis]:
        refs: dict[str, str] = {}
        ergebnisse = []
        for nr, op in enumerate(operationen):
            ergebnisse.append(self._eine(op, abschnitte, refs, nr))
        return ergebnisse

    def _eine(self, op: dict, abschnitte: set[str], refs: dict[str, str], nr: int) -> OpErgebnis:
        name = str(op.get("op", "")) if isinstance(op, dict) else ""
        try:
            self._pruefe_operation(op, abschnitte, refs)
        except SchreiberFehler as exc:
            self._journal(name or "?", "", None, None, "abgelehnt")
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
            return self._fakt_hinzufuegen(op, refs)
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
        if op["op"] == "thema_anlegen":
            _text(op.get("titel"), TITEL_MAX, "titel")
            _titel_ohne_geheimnis(str(op["titel"]), self._s._schwaerzer)
            _text(op.get("kurz"), KURZ_MAX, "kurz")
            tags = op.get("tags", [])
            if not isinstance(tags, list) or not all(isinstance(t, str) and re.fullmatch(r"[a-z0-9äöüß/-]+", t)
                                                    for t in tags):
                raise SchreiberFehler("tags ungültig")
            if op.get("oberthema") and self._thema_stamm(str(op["oberthema"]), refs) is None:
                raise SchreiberFehler("Oberthema unbekannt")
        else:
            _text(op.get("text"), FAKT_MAX, "text")
            if op.get("quelle") not in abschnitte:
                raise SchreiberFehler("Quelle ist kein Abschnitt aus dem Auftrag")
            if self._thema_stamm(str(op.get("thema", "")), refs) is None:
                raise SchreiberFehler("Thema unbekannt")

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
        self.schreibe(rel, kopf + koerper, "thema_anlegen", mensch_gewinnt=True)
        return OpErgebnis("thema_anlegen", "ok", datei=rel)

    def _fakt_hinzufuegen(self, op: dict, refs: dict[str, str]) -> OpErgebnis:
        stamm = self._thema_stamm(str(op["thema"]), refs)
        rel = f"{THEMEN}/{stamm}.md"
        _, ziel = self._ziel(rel)
        alt = ziel.read_bytes()
        self._pruefe_mensch(rel, alt, True)
        text = self._s._schwaerzer.schwaerze(maskiere(str(op["text"])))
        anker = "f-" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:6]
        inhalt = alt.decode("utf-8")
        if f"^{anker}" in inhalt:
            self._journal("fakt_hinzufuegen", rel, _sha(alt), _sha(alt), "schon_wirksam")
            return OpErgebnis("fakt_hinzufuegen", "schon_wirksam", datei=rel)
        marke = "## Fakten\n"
        kopf, _, rest = inhalt.partition(marke)
        nach, trenner, ende = rest.partition("\n## ")
        neu = kopf + marke + nach.rstrip("\n") + f"\n- {text} ^{anker}\n" + ("\n" + trenner.lstrip("\n") + ende
                                                                            if trenner else "")
        self.schreibe(rel, neu, "fakt_hinzufuegen", mensch_gewinnt=True)
        return OpErgebnis("fakt_hinzufuegen", "ok", datei=rel)


def _text(wert: object, maximum: int, feld: str) -> None:
    if not isinstance(wert, str) or not wert.strip():
        raise SchreiberFehler(f"{feld} fehlt")
    if len(wert) > maximum:
        raise SchreiberFehler(f"{feld} zu lang")
    if any(z in wert for z in _ZEILENTRENNER):
        raise SchreiberFehler(f"{feld} muss eine Zeile sein")
    if wert.lstrip().startswith("#"):
        raise SchreiberFehler(f"{feld}: keine Überschriften")
    if "[[" in wert or "]]" in wert:
        raise SchreiberFehler(f"{feld}: keine Verweise aus Modellhand")


def _titel_ohne_geheimnis(titel: str, schwaerzer: Schwaerzer) -> None:
    """Aus dem Titel entsteht der Dateiname (Journal, Stand, Sicherung): nichts, was der Schwärzer ändert (S6)."""
    # Der Dateiname entsteht aus ``slug(titel)``; der Slug kann Verschleiertes (U+200B u. ä.) wieder zusammensetzen
    for text in (titel, slug(titel)):
        roh = text.lower()
        telefon = _TELEFON_SPUR.search(roh)
        if (schwaerzer.schwaerze(text) != text or _tag_gesperrt(roh)
                or (telefon is not None and sum(c.isdigit() for c in telefon.group(0)) >= 7)):
            raise SchreiberFehler("titel: sieht nach einem Geheimnis aus")


def _auffaellig(op: dict) -> bool:
    return any(isinstance(op.get(f), str) and _AUFFAELLIG.search(op[f]) for f in ("text", "kurz", "titel"))
