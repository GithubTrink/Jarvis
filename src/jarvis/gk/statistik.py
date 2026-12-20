"""Tag-Statistik ohne Modell (TASK-124, Konzept §8.7, ARCH-011).

Aus dem Wortlaut (7 Tage, ``wortlaut/<datum>.jsonl``) und den Tagesnotizen (dauerhaft,
``brain/verlauf/<JJJJ>/<datum>.md``) entsteht in ``index.sqlite`` die Tabelle
``tag_vorkommen(tag, datum, abschnitt, quelle)``. Der Index ist jederzeit aus den Dateien neu aufbaubar und wird nicht
gesichert; der Abgleich läuft über Änderungszeit und Größe (Tabelle ``tag_quellen``).
Daraus entstehen Häufigkeit, gemeinsames Auftreten, Ähnlichkeit (gemeinsame ÷ vereinigte Abschnitte), zeitlicher Verlauf
und Gruppen (zusammenhängende Teile des Tag-Graphen oberhalb einer Schwelle). Es wird nie Text ausgegeben, nur Zahlen
und Tag-Namen (Datenklasse K1).
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

from jarvis.core.themen import Thema
from jarvis.core.uhr import Uhr

log = logging.getLogger("jarvis.gk")

SCHWELLE = 0.6          # Ähnlichkeit, ab der zwei Tags zur selben Gruppe gehören (konfigurierbar)
WORTLAUT_TAGE = 7
NEU_ABSCHNITTE = 3      # Konzept §9.9: Tag oder Gruppe mit mindestens 3 Abschnitten …
NEU_TAGE = 2            # … an mindestens 2 Tagen und ohne passendes Thema
_DATUM = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ABSCHNITT = re.compile(r"^\d{4}-\d{2}-\d{2}-\d+$")
_ANKER = re.compile(r"(?m)^\^a-(\d{4}-\d{2}-\d{2}-\d+)$")
_TAGZEILE = re.compile(r"(?m)^Tags: (.*)$")


@dataclass(frozen=True)
class Gruppe:
    tags: tuple[str, ...]
    abschnitte: int
    tage: int


def _stand(pfad: Path) -> str | None:
    try:
        info = pfad.stat()
    except OSError:
        return None
    return f"{info.st_mtime_ns}:{info.st_size}"


class Tagstatistik:
    def __init__(self, wurzel: Path, uhr: Uhr, *, schwelle: float = SCHWELLE,
                 wortlaut_tage: int = WORTLAUT_TAGE) -> None:
        self._wurzel = Path(wurzel)
        self._uhr = uhr
        self.schwelle = schwelle
        self._wortlaut_tage = wortlaut_tage  # wie ``aufbewahrung.wortlaut_tage``; 0 = nie gelöscht, alles zählt
        self._index = self._wurzel / "index.sqlite"
        self.gelesen = 0  # gelesene Quelldateien seit dem Start (Nachweis für den Abgleich)

    # ── Aufbau und Abgleich ─────────────────────────────────────

    def _db(self) -> sqlite3.Connection:
        self._wurzel.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self._index)
        db.execute("CREATE TABLE IF NOT EXISTS tag_vorkommen(tag TEXT NOT NULL, datum TEXT NOT NULL, "
                   "abschnitt TEXT NOT NULL, quelle TEXT NOT NULL)")
        db.execute("CREATE INDEX IF NOT EXISTS tag_vorkommen_tag ON tag_vorkommen(tag)")
        db.execute("CREATE TABLE IF NOT EXISTS tag_quellen(name TEXT PRIMARY KEY, stand TEXT NOT NULL)")
        return db

    def _quellen(self) -> Iterator[tuple[str, str, Path]]:
        """``(Name, Quelle, Pfad)`` aller Dateien, die zählen: Wortlaut der letzten Tage, alle Tagesnotizen."""
        grenze = ((self._uhr.jetzt().date() - timedelta(days=self._wortlaut_tage)).isoformat()
                  if self._wortlaut_tage > 0 else "")
        for pfad in sorted((self._wurzel / "wortlaut").glob("*.jsonl")):
            if _DATUM.match(pfad.stem) and pfad.stem >= grenze:
                yield f"wortlaut/{pfad.name}", "wortlaut", pfad
        for pfad in sorted((self._wurzel / "brain" / "verlauf").glob("*/*.md")):
            if _DATUM.match(pfad.stem):
                yield f"notiz/{pfad.name}", "notiz", pfad

    def aktualisiere(self) -> None:
        """Gleicht die Tabelle mit den Quelldateien ab (Änderungszeit und Größe); nicht Gelesenes bleibt unberührt."""
        try:
            with self._db() as db:
                vorhanden = dict(db.execute("SELECT name, stand FROM tag_quellen"))
                aktuell = {}
                for name, quelle, pfad in self._quellen():
                    stand = _stand(pfad)
                    if stand is None:
                        continue
                    aktuell[name] = stand
                    if vorhanden.get(name) == stand:
                        continue
                    zeilen = list(_lies(pfad, quelle))
                    self.gelesen += 1
                    db.execute("DELETE FROM tag_vorkommen WHERE quelle=? AND datum=?", (quelle, pfad.stem))
                    db.executemany("INSERT INTO tag_vorkommen VALUES (?,?,?,?)", zeilen)
                    db.execute("INSERT OR REPLACE INTO tag_quellen VALUES (?,?)", (name, stand))
                for name in set(vorhanden) - set(aktuell):  # Quelle gelöscht oder aus der Frist gefallen
                    quelle, datei = name.split("/", 1)
                    db.execute("DELETE FROM tag_vorkommen WHERE quelle=? AND datum=?",
                               ("wortlaut" if quelle == "wortlaut" else "notiz", datei.rsplit(".", 1)[0]))
                    db.execute("DELETE FROM tag_quellen WHERE name=?", (name,))
        except sqlite3.Error as exc:
            log.error("Tag-Statistik nicht aktualisiert: %s", type(exc).__name__)

    def _abschnitte(self) -> dict[str, set[tuple[str, str]]]:
        """Tag → Menge von ``(Abschnitt, Datum)``; derselbe Abschnitt aus Wortlaut und Notiz zählt einmal."""
        self.aktualisiere()
        ergebnis: dict[str, set[tuple[str, str]]] = {}
        try:
            with self._db() as db:
                for tag, datum, abschnitt in db.execute("SELECT DISTINCT tag, datum, abschnitt FROM tag_vorkommen"):
                    ergebnis.setdefault(tag, set()).add((abschnitt, datum))
        except sqlite3.Error as exc:
            log.error("Tag-Statistik nicht lesbar: %s", type(exc).__name__)
        return ergebnis

    # ── Kennzahlen ──────────────────────────────────────────────

    def haeufigkeit(self) -> dict[str, int]:
        """Je Tag die Zahl der Abschnitte, in denen er vorkommt."""
        return {tag: len(a) for tag, a in sorted(self._abschnitte().items(), key=lambda x: (-len(x[1]), x[0]))}

    def gemeinsam(self, a: str, b: str) -> int:
        """Abschnitte, in denen beide Tags vorkommen."""
        daten = self._abschnitte()
        return len({x for x, _ in daten.get(a, set())} & {x for x, _ in daten.get(b, set())})

    def aehnlichkeit(self, a: str, b: str) -> float:
        """Gemeinsame Abschnitte ÷ vereinigte Abschnitte (0 ohne Vorkommen)."""
        return _aehnlich(self._abschnitte(), a, b)

    def verlauf(self, tag: str) -> dict[str, int]:
        """Zeitlicher Verlauf: Datum → Zahl der Abschnitte mit dem Tag (aufsteigend nach Datum)."""
        zaehler: dict[str, int] = {}
        for _, datum in self._abschnitte().get(tag, set()):
            zaehler[datum] = zaehler.get(datum, 0) + 1
        return dict(sorted(zaehler.items()))

    # ── Gruppen ─────────────────────────────────────────────────

    def gruppen(self) -> list[Gruppe]:
        """Zusammenhängende Teile des Tag-Graphen (Kante: Ähnlichkeit ≥ Schwelle); Einzel-Tags sind eigene Gruppen.

        Sortiert nach Abschnitten (absteigend), dann Tag-Liste; bei gleicher Eingabe immer gleich."""
        daten = self._abschnitte()
        tags = sorted(daten)
        eltern = {t: t for t in tags}

        def wurzel(t: str) -> str:
            while eltern[t] != t:
                eltern[t] = eltern[eltern[t]]
                t = eltern[t]
            return t

        for i, a in enumerate(tags):
            for b in tags[i + 1:]:
                if _aehnlich(daten, a, b) >= self.schwelle:
                    eltern[wurzel(b)] = wurzel(a)
        teile: dict[str, list[str]] = {}
        for t in tags:
            teile.setdefault(wurzel(t), []).append(t)
        gruppen = []
        for mitglieder in teile.values():
            vereint = set().union(*(daten[t] for t in mitglieder))
            gruppen.append(Gruppe(tuple(mitglieder), len({a for a, _ in vereint}), len({d for _, d in vereint})))
        return sorted(gruppen, key=lambda g: (-g.abschnitte, g.tags))

    def neue_themen(self, themen: Iterable[Thema]) -> list[Gruppe]:
        """Gruppen mit mindestens 3 Abschnitten an mindestens 2 Tagen, zu denen es kein passendes Thema gibt."""
        belegt = {tag for t in themen if t.status == "aktiv" for tag in t.tags}
        return [g for g in self.gruppen()
                if g.abschnitte >= NEU_ABSCHNITTE and g.tage >= NEU_TAGE and not belegt & set(g.tags)]


def _aehnlich(daten: dict[str, set[tuple[str, str]]], a: str, b: str) -> float:
    x, y = {n for n, _ in daten.get(a, set())}, {n for n, _ in daten.get(b, set())}
    vereint = x | y
    return len(x & y) / len(vereint) if vereint else 0.0


def _lies(pfad: Path, quelle: str) -> Iterator[tuple[str, str, str, str]]:
    datum = pfad.stem
    try:
        text = pfad.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    if quelle == "wortlaut":
        for zeile in text.splitlines():
            try:
                satz = json.loads(zeile)
            except ValueError:
                continue
            if not isinstance(satz, dict) or not isinstance(satz.get("tags"), list):
                continue
            abschnitt = str(satz.get("abschnitt", ""))
            if _ABSCHNITT.match(abschnitt):
                for tag in {t for t in satz["tags"] if isinstance(t, str) and t.strip()}:
                    yield tag.strip(), datum, abschnitt, quelle
        return
    for block in re.split(r"(?m)^(?=## )", text):
        anker, zeile = _ANKER.search(block), _TAGZEILE.search(block)
        if anker is None or zeile is None:
            continue
        for tag in {t.lstrip("#") for t in zeile.group(1).split() if t.lstrip("#")}:
            yield tag, datum, anker.group(1), quelle
