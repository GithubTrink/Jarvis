"""Verlauf und Suche (TASK-030, ARCH-020): Wortlaut je Tag, Tageszusammenfassungen, Volltextsuche (SQLite FTS5).

Ablage unter ``<wurzel>``: ``wortlaut/<datum>.jsonl`` (7 Tage, außerhalb des Vaults, nie gesichert; TASK-113, DEC-006),
``verlauf/<datum>.md`` (dauerhaft, schreibt das Gedächtnis), ``index.sqlite`` (Suchindex, jederzeit aus den Dateien neu
aufbaubar). Zeilen des Wortlauts tragen ``id``, ``abschnitt`` und bei Antworten ``zu``, ``art``, ``tags``,
``tags_quelle`` (Konzept §8.5); sie werden nur angehängt, nie umgeschrieben, und Anzeige und Suche geben sie nicht aus.

Sicherheit (A-3): Dateinamen entstehen nur aus Daten, die der Kern selbst berechnet (``date`` → ISO-Datum), nie aus
Eingaben des Modells; der Suchtext wird in Wörter zerlegt und jedes Wort als Zeichenkette gequotet (kein FTS5-Operator
kommt durch). Alles Geschriebene läuft durch den Schwärzer (A-9).
"""

from __future__ import annotations

import contextlib
import json
import logging
import re
import shutil
import sqlite3
import threading
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

from jarvis.core.antwortmodus import saetze
from jarvis.core.gedaechtnis import maskiere
from jarvis.core.tags import TagRegister
from jarvis.core.text import normalisiere
from jarvis.core.themen import Themenverzeichnis
from jarvis.core.uhr import Uhr
from jarvis.sec.schwaerzung import Schwaerzer

log = logging.getLogger("jarvis.verlauf")

WORTLAUT_TAGE = 7
TREFFER_MAX = 10
KEIN_VERLAUF = "Dazu gibt es keinen Verlauf."
_ZEITRAEUME = ("heute", "gestern", "woche")
_DATEI = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TAGS_QUELLEN = ("modell", "lokal", "befehl")
_ANKER = re.compile(r"\s+\^[a-z]-[0-9a-f]+\s*$")
# Themendateien (TASK-132): Quellenart ``t`` (Thema), ``ta`` (``_archiv/``), ``te`` (``_eingang/``)
_THEMEN_ORDNER = (("t", "brain/memory/themen"), ("ta", "brain/memory/_archiv"), ("te", "brain/memory/_eingang"))
_ART = {"z": "Tagesnotiz", "w": "Wortlaut", "t": "Thema", "ta": "Thema im Archiv",
        "te": "Eingang (noch nicht eingeordnet)"}


def _notiztext(text: str) -> str:
    """Tagesnotiz ohne Kopfdaten, ``Tags:``-Zeilen und Blockanker (Fließtext für Anzeige und Suche, §9.13)."""
    text = text.removeprefix("\ufeff")
    if text.startswith("---\n") and "\n---\n" in text[4:]:
        text = text[4:].partition("\n---\n")[2]
    zeilen = [z for z in text.splitlines() if not z.startswith("Tags: ") and not re.fullmatch(r"\^a-[\d-]+", z)]
    return "\n".join(zeilen).strip()


def _thementext(text: str) -> list[str]:
    """Fließtext einer Themendatei: ohne Kopfdaten und Blockanker, eine Zeile je Eintrag (§9.13)."""
    text = text.removeprefix("\ufeff")  # SEC-F-58: ein BOM darf die Kopferkennung nicht aushebeln
    if text.startswith("---\n") and "\n---\n" in text[4:]:
        text = text[4:].partition("\n---\n")[2]
    zeilen = (_ANKER.sub("", z).strip().removeprefix("- ").strip() for z in text.splitlines())
    return [z for z in zeilen if z]


def _tag(name: str) -> date | None:
    if not _DATEI.match(name):
        return None
    try:
        return date.fromisoformat(name)
    except ValueError:
        return None


class Verlauf:
    def __init__(self, wurzel: Path, uhr: Uhr, schwaerzer: Schwaerzer | None = None, *,
                 wortlaut_tage: int = WORTLAUT_TAGE) -> None:
        self._wurzel = Path(wurzel)
        self._wortlaut_tage = wortlaut_tage  # 0 = nie löschen (TASK-136)
        self._uhr = uhr
        self._schwaerzer = schwaerzer or Schwaerzer()
        self._verlauf = self._wurzel / "verlauf"
        self._wortlaut = self._wurzel / "wortlaut"
        self._index = self._wurzel / "index.sqlite"
        self._sperre = threading.Lock()
        self.gelesen = 0  # gelesene Quelldateien beim Abgleich des Index (Nachweis für den inkrementellen Abgleich)
        self._themen = Themenverzeichnis(self._wurzel)  # hält den Cache über Suchen hinweg (F-01)
        self._wortlaut_tags: dict[str, tuple[tuple[int, int], frozenset[str]]] = {}  # Tage → Tags, je Datei-Stand
        self._stand: dict[str, list[int]] = {}  # Datum → [letzte Nummer, aktueller Abschnitt, Zeilen im Abschnitt]
        self._uebernehme_alten_wortlaut()

    def _uebernehme_alten_wortlaut(self) -> None:
        """Einmalig: Dateien aus ``verlauf/wortlaut/`` nach ``wortlaut/``; bestehende Dateien bleiben unberührt."""
        alt = self._verlauf / "wortlaut"
        try:
            dateien = sorted(alt.glob("*.jsonl")) if alt.is_dir() else []
            for pfad in dateien:
                ziel = self._wortlaut / pfad.name
                if not ziel.exists():
                    self._wortlaut.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(pfad), str(ziel))
            if alt.is_dir() and not any(alt.iterdir()):
                alt.rmdir()
        except OSError as exc:
            log.error("Wortlaut nicht übernommen: %s", type(exc).__name__)

    # ── Schreiben ───────────────────────────────────────────────

    def _stand_von(self, datum: str) -> list[int]:
        """Nummer, Abschnitt und Zeilen im Abschnitt des Tages; beim ersten Zugriff aus der Datei gelesen."""
        if datum not in self._stand:
            nummer, abschnitt, im_abschnitt = 0, 1, 0
            try:
                zeilen = (self._wortlaut / f"{datum}.jsonl").read_text(encoding="utf-8").splitlines()
            except OSError:
                zeilen = []
            for zeile in zeilen:
                try:
                    d = json.loads(zeile)
                except ValueError:
                    continue
                if not isinstance(d, dict):
                    continue
                if (m := re.fullmatch(rf"{datum}-(\d+)", str(d.get("id", "")))) is not None:
                    nummer = max(nummer, int(m.group(1)))
                if (m := re.fullmatch(rf"{datum}-(\d+)", str(d.get("abschnitt", "")))) is not None:
                    nr = int(m.group(1))
                    if nr > abschnitt:
                        abschnitt, im_abschnitt = nr, 1
                    elif nr == abschnitt:
                        im_abschnitt += 1
            marke = self._lies_marke(datum)
            if marke > abschnitt:  # Wechsel ohne folgende Zeile überlebt den Neustart (TASK-140)
                abschnitt, im_abschnitt = marke, 0
            self._stand[datum] = [nummer, abschnitt, im_abschnitt]
        return self._stand[datum]

    def _marke(self, datum: str) -> Path:
        return self._wortlaut / f"{datum}.abschnitt"

    def _lies_marke(self, datum: str) -> int:
        try:
            return int(self._marke(datum).read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return 0

    def abschnitt(self) -> str:
        """Kennung des laufenden Abschnitts (``<datum>-<nr>``), ohne ihn zu verändern."""
        datum = self._uhr.jetzt().date().isoformat()
        with self._sperre:
            return f"{datum}-{self._stand_von(datum)[1]:02d}"

    def neuer_abschnitt(self) -> str:
        """Beginnt nach dem Aufräumen einen neuen Abschnitt (nur, wenn der aktuelle Zeilen enthält)."""
        datum = self._uhr.jetzt().date().isoformat()
        with self._sperre:
            stand = self._stand_von(datum)
            if stand[2]:
                stand[1], stand[2] = stand[1] + 1, 0
                try:
                    self._wortlaut.mkdir(parents=True, exist_ok=True)
                    self._marke(datum).write_text(str(stand[1]), encoding="utf-8")
                except OSError as exc:
                    log.error("Abschnittsmarke nicht gespeichert: %s", type(exc).__name__)
            return f"{datum}-{stand[1]:02d}"

    def letzter_dialog(self, maximal: int) -> list[tuple[str, str]]:
        """Frage-und-Antwort-Zeilen des laufenden Abschnitts von heute (``(rolle, text)``, älteste zuerst), höchstens
        ``maximal``: Grundlage, den Gesprächsspeicher nach einem Neustart des Kerns wiederherzustellen (SWR-CORE-017).
        Befehle zählen nicht (sie gehören nie in den Dialog); nach dem Aufräumen beginnt ein neuer, leerer Abschnitt."""
        datum = self._uhr.jetzt().date()
        with self._sperre:
            abschnitt = f"{datum.isoformat()}-{self._stand_von(datum.isoformat())[1]:02d}"
        zeilen: list[dict] = []
        letzte_frage = None
        for d in self._wortlaut_tag(datum):
            if not (isinstance(d, dict) and d.get("abschnitt") == abschnitt and d.get("art") != "befehl"
                    and isinstance(d.get("text"), str)):
                continue
            if d.get("rolle") == "user":
                letzte_frage = d.get("id")
            elif not (d.get("rolle") == "assistant" and letzte_frage and d.get("zu") == letzte_frage):
                continue  # Antworten nur zur davor stehenden Frage (SEC-F-82); andere Rollen nie
            zeilen.append(d)
        # wie der Normalweg maskiert: der Wortlaut könnte nachträglich von Hand verändert worden sein
        return [(str(d["rolle"]), self._schwaerzer.schwaerze(d["text"])) for d in zeilen[-maximal:]] \
            if maximal > 0 else []

    def protokolliere(self, rolle: str, text: str, *, zu: str | None = None, art: str | None = None,
                      thema: str | None = None, tags: list[str] | None = None, tags_quelle: str | None = None) -> str:
        """Hängt eine Zeile an den Wortlaut des Tages an; gibt ihre Kennung zurück (leer, wenn nichts geschrieben)."""
        jetzt = self._uhr.jetzt()
        datum = jetzt.date().isoformat()
        with self._sperre:
            stand = self._stand_von(datum)
            kennung = f"{datum}-{stand[0] + 1:04d}"
            satz: dict = {"id": kennung, "ts": jetzt.isoformat(), "rolle": rolle,
                          "text": self._schwaerzer.schwaerze(text), "abschnitt": f"{datum}-{stand[1]:02d}"}
            if zu:
                satz["zu"] = zu
            if art:
                satz["art"] = art
            if thema:
                satz["thema"] = self._schwaerzer.schwaerze(thema)
            if tags and tags_quelle in TAGS_QUELLEN:
                satz["tags"] = [self._schwaerzer.schwaerze(t) for t in tags]
                satz["tags_quelle"] = tags_quelle
            try:
                self._wortlaut.mkdir(parents=True, exist_ok=True)
                with (self._wortlaut / f"{datum}.jsonl").open("a", encoding="utf-8") as datei:
                    datei.write(json.dumps(satz, ensure_ascii=False) + "\n")
            except OSError as exc:
                log.error("Wortlaut nicht gespeichert: %s", type(exc).__name__)
                return ""
            stand[0] += 1
            stand[2] += 1
        return kennung

    def bereinige(self, journal: Callable[[str, str], None] | None = None) -> int:
        """Löscht Wortlaut, der älter als ``wortlaut_tage`` (Vorgabe 7) Tage ist (die Tageszusammenfassung bleibt);
        ``0`` heißt nie löschen. Das Löschen gehört dem Auftrag ``aufbewahrung`` (TASK-136); ``journal(pfad, status)``
        bekommt je Datei ``geplant`` (vor dem Löschen, scheitert es, bleibt die Datei) und danach ``geloescht``
        beziehungsweise ``fehlgeschlagen``. Symlinks (auch ``wortlaut/``) werden nie gefolgt."""
        if self._wortlaut_tage <= 0 or self._wortlaut.is_symlink() or not self._wortlaut.is_dir():
            return 0
        grenze = self._uhr.jetzt().date() - timedelta(days=self._wortlaut_tage)
        entfernt = 0
        for muster in ("*.jsonl", "*.abschnitt"):
            for pfad in sorted(self._wortlaut.glob(muster)):
                tag = _tag(pfad.stem)
                if tag is None or tag >= grenze or pfad.is_symlink():
                    continue
                rel = f"wortlaut/{pfad.name}"
                try:
                    if journal is not None:
                        journal(rel, "geplant")
                    pfad.unlink(missing_ok=True)
                except OSError:
                    continue
                if journal is not None:
                    with contextlib.suppress(OSError):
                        journal(rel, "geloescht" if not pfad.exists() else "fehlgeschlagen")
                entfernt += muster == "*.jsonl"
        return entfernt

    def gleiche_index_ab(self) -> None:
        """Gleicht den Suchindex mit den Dateien ab (gelöschter Wortlaut verschwindet aus dem Index, TASK-136)."""
        try:
            with self._sperre, self._db() as db:
                self._synchronisiere(db)
        except sqlite3.Error as exc:
            log.error("Index nicht abgeglichen: %s", type(exc).__name__)

    # ── Lesen ───────────────────────────────────────────────────

    def _zusammenfassung(self, tag: date) -> str:
        try:
            alt = (self._verlauf / f"{tag.isoformat()}.md").read_text(encoding="utf-8").strip()
        except OSError:
            alt = ""
        try:
            neu = _notiztext((self._wurzel / "brain" / "verlauf" / str(tag.year) / f"{tag.isoformat()}.md")
                             .read_text(encoding="utf-8"))
        except OSError:
            neu = ""
        if alt and alt in neu:  # Migration abgebrochen: die alte Notiz steckt schon in der neuen (TASK-117)
            alt = ""
        return "\n\n".join(t for t in (alt, neu) if t)

    def _wortlaut_tag(self, tag: date) -> list[dict]:
        try:
            zeilen = (self._wortlaut / f"{tag.isoformat()}.jsonl").read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        aus = []
        for zeile in zeilen:
            try:
                aus.append(json.loads(zeile))
            except ValueError:
                continue
        return aus

    def _woche_tage(self) -> int:
        """Tage für „woche“: höchstens eine Woche, nie mehr als der Wortlaut aufbewahrt wird (``0`` = nie gelöscht)."""
        return min(WORTLAUT_TAGE, self._wortlaut_tage) if self._wortlaut_tage > 0 else WORTLAUT_TAGE

    def zeigen(self, zeitraum: str) -> tuple[str, str]:
        """(Markdown für die Anzeige, kurzer Sprechtext) für „heute“, „gestern“ oder „woche“."""
        if zeitraum not in _ZEITRAEUME:
            return "", KEIN_VERLAUF
        heute = self._uhr.jetzt().date()
        tage = [heute] if zeitraum == "heute" else [heute - timedelta(days=1)] if zeitraum == "gestern" else [
            heute - timedelta(days=i) for i in range(self._woche_tage())]
        teile, erste = [], ""
        for tag in tage:
            zusammen = self._zusammenfassung(tag)
            dialog = self._wortlaut_tag(tag) if not zusammen or zeitraum == "heute" else []
            if not zusammen and not dialog:
                continue
            teile.append(f"## {tag.strftime('%d.%m.%Y')}")
            if zusammen:
                teile.append(zusammen)
                erste = erste or " ".join(saetze(re.sub(r"[#*]", "", zusammen.split("\n", 2)[-1]))[:2])
            if dialog:
                teile.append("\n".join(
                    f"- **{'Du' if d.get('rolle') == 'user' else 'Jarvis'}:** {maskiere(str(d.get('text')))}"
                    for d in dialog))
                if not erste:
                    gespraeche = sum(1 for d in dialog if isinstance(d, dict) and d.get("rolle") == "user"
                                     and d.get("art") != "befehl")  # Befehlszeilen sind keine Wortwechsel (TASK-140)
                    erste = f"Es gab {gespraeche or 1} Wortwechsel."
        if not teile:
            return "", KEIN_VERLAUF
        return "# Verlauf\n\n" + "\n\n".join(teile), erste or "Hier ist der Verlauf."

    # ── Suche ───────────────────────────────────────────────────

    def suchen(self, suchtext: str) -> tuple[str, str]:
        woerter = [w for w in normalisiere(suchtext) if len(w) >= 2][:8]
        if not woerter:
            return "", "Wonach soll ich suchen?"
        anfrage = " ".join('"' + w.replace('"', "") + '"*' for w in woerter)
        try:
            with self._db() as db:
                self._synchronisiere(db)
                treffer = db.execute(
                    "SELECT datum, art, quelle, snippet(suche, 0, '**', '**', ' … ', 12) FROM suche "
                    "WHERE suche MATCH ? ORDER BY datum DESC LIMIT ?", (anfrage, TREFFER_MAX)).fetchall()
        except sqlite3.Error as exc:
            log.error("Verlaufssuche fehlgeschlagen: %s", type(exc).__name__)
            return "", "Die Suche ist gerade nicht möglich."
        zeilen = [self._trefferzeile(d, a, q, s) for d, a, q, s in treffer]
        daten = [d for d, _, _, _ in treffer]
        gesehen = {(d, a) for d, a, _, _ in treffer}
        for d, a, kennzeichen in self._tag_treffer(woerter):
            schluessel = (d, a) if a in ("w", "z") else (d, a, kennzeichen)
            if len(zeilen) < TREFFER_MAX and schluessel not in gesehen:
                gesehen.add(schluessel)
                daten.append(d)
                zeilen.append(f"- **{date.fromisoformat(d).strftime('%d.%m.%Y')}** ({_ART[a]}, {kennzeichen})")
        if not zeilen:
            return "", "Dazu habe ich nichts gefunden."
        letzter = date.fromisoformat(max(daten)).strftime("%d.%m.%Y")
        sprech = f"Ich habe {len(zeilen)} Treffer gefunden, zuletzt am {letzter}."
        return f"# Suche: {suchtext}\n\n" + "\n".join(zeilen), sprech

    @staticmethod
    def _trefferzeile(datum: str, art: str, quelle: str, snippet: str) -> str:
        name = f" „{quelle.split(':', 1)[1].removeprefix('memory_').replace('_', ' ')}“" if art.startswith("t") else ""
        return f"- **{date.fromisoformat(datum).strftime('%d.%m.%Y')}** ({_ART[art]}{name}): {maskiere(snippet)}"

    def _tag_treffer(self, woerter: list[str]) -> list[tuple[str, str, str]]:
        """Treffer über Tags (Konzept §9.13): ``(Datum, Art, Kennzeichnung)``; nie Kennung, Bezug, Abschnitt oder
        Herkunft des Tags. Im Wortlaut und in den Tagesnotizen zählen nur Tags des **Registers** (ein Wort trifft einen
        Tag, wenn es dem ganzen Tag, einem Teil davon oder einem seiner Synonyme entspricht); die Tags eines Themas
        trifft jedes Wort, das ihnen entspricht."""
        def teile(tag: str) -> set[str]:
            return {tag.lower(), *tag.lower().split("/")}

        register = TagRegister(self._wurzel / "brain", self._uhr).lese()["tags"]
        bekannt: set[str] = set()  # Registertags, die das Wort meint, samt ihren Synonymen (alter Schreibweisen)
        for name, eintrag in register.items():
            synonyme = [str(s) for s in eintrag.get("synonyme") or ()]
            if any(w in teile(name) or w in {s.lower() for s in synonyme} for w in woerter):
                bekannt.update((name, *synonyme))

        def trifft(tag: str) -> bool:
            return tag in bekannt

        ergebnis: list[tuple[str, str, str]] = []
        for pfad in sorted(self._wortlaut.glob("*.jsonl"), reverse=True) if self._wortlaut.is_dir() else ():
            if _tag(pfad.stem) is None:
                continue
            for tag in sorted(t for t in self._tags_des_tages(pfad) if trifft(t)):
                ergebnis.append((pfad.stem, "w", f"Tag „{tag}“"))
        try:  # Tagesnotizen: die Tabelle der Tag-Statistik (Arbeiter, TASK-124); hier nur gelesen, nie gebaut
            with self._db() as db:
                for tag, datum in db.execute("SELECT DISTINCT tag, datum FROM tag_vorkommen WHERE quelle = 'notiz' "
                                             "ORDER BY datum DESC"):
                    if trifft(tag):
                        ergebnis.append((datum, "z", f"Tag „{tag}“"))
        except sqlite3.Error:
            pass  # die Tabelle gibt es erst, wenn der Arbeiter lief
        for thema in self._themen.alle():
            treffer = [tag for tag in thema.tags if trifft(tag) or any(w in teile(tag) for w in woerter)]
            if treffer:
                kennzeichen = f"„{maskiere(thema.titel)}“, Tag „{maskiere(treffer[0])}“"
                ergebnis.append((self._thema_datum(thema.stamm), "t", kennzeichen))
        return ergebnis

    def _tags_des_tages(self, pfad: Path) -> frozenset[str]:
        """Tags einer Wortlautdatei; nur bei geändertem Stand (mtime, Größe) neu gelesen (F-01)."""
        try:
            st = pfad.stat()
        except OSError:
            return frozenset()
        stand = (st.st_mtime_ns, st.st_size)
        eintrag = self._wortlaut_tags.get(pfad.stem)
        if eintrag is None or eintrag[0] != stand:
            tags = frozenset(t for d in self._wortlaut_tag(date.fromisoformat(pfad.stem))
                             for t in (d.get("tags") if isinstance(d, dict) and isinstance(d.get("tags"), list)
                                       else []) if isinstance(t, str))
            eintrag = (stand, tags)
            self._wortlaut_tags[pfad.stem] = eintrag
        return eintrag[1]

    def _thema_datum(self, stamm: str) -> str:
        try:
            return datetime.fromtimestamp((self._wurzel / _THEMEN_ORDNER[0][1] / f"{stamm}.md").stat().st_mtime
                                          ).date().isoformat()
        except OSError:
            return self._uhr.jetzt().date().isoformat()

    def _db(self) -> sqlite3.Connection:
        self._wurzel.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self._index)
        db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS suche USING fts5(text, datum UNINDEXED, art UNINDEXED, "
                   "quelle UNINDEXED)")
        db.execute("CREATE TABLE IF NOT EXISTS quellen(name TEXT PRIMARY KEY, stand TEXT)")
        return db

    def _synchronisiere(self, db: sqlite3.Connection) -> None:
        """Gleicht den Index mit den Dateien ab (neu, geändert, gelöscht)."""
        vorhanden: dict[str, tuple[str, str, Path]] = {}
        for pfad in self._verlauf.glob("*.md") if self._verlauf.is_dir() else ():
            if _tag(pfad.stem):
                vorhanden[f"z:{pfad.stem}"] = (pfad.stem, "z", pfad)
        for pfad in (self._wurzel / "brain" / "verlauf").glob("*/*.md"):  # neue Tagesnotizen (TASK-117)
            if _tag(pfad.stem):
                vorhanden[f"zb:{pfad.stem}"] = (pfad.stem, "z", pfad)
        for pfad in self._wortlaut.glob("*.jsonl") if self._wortlaut.is_dir() else ():
            if _tag(pfad.stem):
                vorhanden[f"w:{pfad.stem}"] = (pfad.stem, "w", pfad)
        for art, ordner in _THEMEN_ORDNER:
            pfad_ordner = self._wurzel / ordner
            if pfad_ordner.is_symlink() or not pfad_ordner.is_dir():
                continue
            for pfad in sorted(pfad_ordner.glob("*.md")):
                if not pfad.is_symlink() and pfad.is_file():
                    vorhanden[f"{art}:{pfad.stem}"] = (datetime.fromtimestamp(pfad.stat().st_mtime).date().isoformat(),
                                                       art, pfad)
        bekannt = dict(db.execute("SELECT name, stand FROM quellen").fetchall())
        for name in set(bekannt) - set(vorhanden):
            db.execute("DELETE FROM suche WHERE quelle = ?", (name,))
            db.execute("DELETE FROM quellen WHERE name = ?", (name,))
        for name, (tag, art, pfad) in vorhanden.items():
            info = pfad.stat()
            stand = f"{info.st_mtime_ns}:{info.st_size}"
            if bekannt.get(name) == stand:
                continue
            db.execute("DELETE FROM suche WHERE quelle = ?", (name,))
            self.gelesen += 1
            if art == "z":
                texte = [_notiztext(pfad.read_text(encoding="utf-8"))]
            elif art.startswith("t"):
                try:
                    texte = _thementext(pfad.read_text(encoding="utf-8"))
                except (OSError, UnicodeDecodeError):
                    texte = []
            else:
                texte = [str(d.get("text", "")) for d in self._wortlaut_tag(date.fromisoformat(tag))]
            db.executemany("INSERT INTO suche(text, datum, art, quelle) VALUES (?, ?, ?, ?)",
                           [(t, tag, art, name) for t in texte if t])
            db.execute("INSERT OR REPLACE INTO quellen(name, stand) VALUES (?, ?)", (name, stand))
        db.commit()
