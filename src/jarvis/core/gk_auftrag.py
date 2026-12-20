"""Auftragsordner zwischen Kern und Gedächtnis-Arbeiter (TASK-119, ARCH-052, Konzept §4.3, §7.4, §12.2).

Die Kopplung läuft nur über Dateien unter ``<wurzel>/gk/`` (nicht im Vault, nicht gesichert)::

    auftraege/offen/<id>.json       vom Kern abgelegt (temporär schreiben, dann umbenennen)
    auftraege/in_arbeit/<id>.json   vom Arbeiter per Umbenennen übernommen (= Belegung)
    auftraege/rueckfall/<id>.json   vom Kern zurückgeholt (Frist oder Herzschlag)
    auftraege/erledigt/<id>.json    Marke: der Auftrag ist abgeschlossen (nichts wird doppelt verarbeitet)
    auftraege/zurueckgestellt/<id>.json  Arbeiter: bei erreichtem Tageszähler zurückgestellt (nicht verworfen)
    ergebnisse/<id>.json            vom Arbeiter; der Kern liest und löscht
    herzschlag                      Zeitstempel des Arbeiters
    hinweise/<zeit>-<pid>-<n>.txt   kurze Meldung des Arbeiters an den Kern (für die Anzeige, ohne Geheimnisse)

Wer umbenennen konnte, besitzt den Auftrag. Ein Ergebnis zu einem Auftrag, der nicht mehr in ``in_arbeit/`` liegt, wird
verworfen. Der Kern wartet nie auf den Arbeiter: er legt ab und kehrt zurück; die Pflegeschleife holt ab.
Diese Datei ist die dünne Schnittstelle des Kerns; sie importiert nichts aus ``jarvis.gk``.
"""

from __future__ import annotations

import contextlib
import itertools
import json
import os
import re
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from jarvis.core.uhr import Uhr

ID = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{2,}$")
PFLEGE_AB_NR = 900  # Aufträge der Themenpflege tragen Nummern ab 900 (TASK-124); Abschnitte kommen vor ihnen dran
TAGPFLEGE_AB_NR = 950  # Aufträge der Tagpflege ab 950 (TASK-126): hinter Abschnitten und Themenpflege (§6.7)
ERLEDIGT_TAGE = 14
HINWEIS_MAX = 300
HINWEISE_MAX = 20
_hinweis_nr = itertools.count()


def _lies(pfad: Path) -> dict | None:
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return daten if isinstance(daten, dict) else None


def _ist_pflege(name: str) -> bool:
    """Themenpflege-Aufträge (Nummer ab ``PFLEGE_AB_NR``) sind nachrangig und werden nie mit Abschnitten gebündelt."""
    try:
        return int(name.removesuffix(".json").rsplit("-", 1)[1]) >= PFLEGE_AB_NR
    except (IndexError, ValueError):
        return False


def _vorrang(pfad: Path) -> tuple[int, str]:
    """Vorrang bei knappem Kontingent (Konzept §6.7): Abschnitt, Themenpflege, Tagpflege; sonst der Name (= Zeit)."""
    if not _ist_pflege(pfad.name):
        return 0, pfad.name
    nr = int(pfad.name.removesuffix(".json").rsplit("-", 1)[1])
    return (2 if nr >= TAGPFLEGE_AB_NR else 1), pfad.name


def _privat(ordner: Path, wurzel: Path | None = None) -> None:
    """Legt ``ordner`` samt fehlender Eltern mit 0700 an (SIC-18); ``wurzel`` und alle Ordner darunter bis ``ordner``
    werden auch dann auf 0700 gesetzt, wenn sie schon mit offeneren Rechten existieren."""
    fehlend: list[Path] = []
    pfad = ordner
    while not pfad.exists() and pfad != pfad.parent:
        fehlend.append(pfad)
        pfad = pfad.parent
    for neu in reversed(fehlend):
        with contextlib.suppress(FileExistsError):
            neu.mkdir(mode=0o700)
        os.chmod(neu, 0o700)
    pfad = ordner
    while True:
        with contextlib.suppress(OSError):
            os.chmod(pfad, 0o700)
        if wurzel is None or pfad == wurzel or wurzel not in pfad.parents:
            break
        pfad = pfad.parent


def _atomar(ziel: Path, text: str, wurzel: Path | None = None) -> None:
    _privat(ziel.parent, wurzel)
    fd, temp = tempfile.mkstemp(prefix=".", suffix=".tmp", dir=ziel.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as datei:
            datei.write(text)
            datei.flush()
            os.fsync(datei.fileno())
        os.replace(temp, ziel)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temp)
        raise


class Auftragsordner:
    def __init__(self, ordner: Path, uhr: Uhr, *, frist_s: float = 180.0, herzschlag_ablauf_s: float = 90.0) -> None:
        self.ordner = Path(ordner)
        self._uhr = uhr
        self.frist_s = frist_s
        self.herzschlag_ablauf_s = herzschlag_ablauf_s
        self.offen = self.ordner / "auftraege" / "offen"
        self.in_arbeit = self.ordner / "auftraege" / "in_arbeit"
        self.rueckfall = self.ordner / "auftraege" / "rueckfall"
        self.erledigt = self.ordner / "auftraege" / "erledigt"
        self.zurueckgestellt = self.ordner / "auftraege" / "zurueckgestellt"
        self.ergebnisse = self.ordner / "ergebnisse"

    def _atomar(self, ziel: Path, text: str) -> None:
        _atomar(ziel, text, self.ordner)

    def _stellen(self) -> None:
        for pfad in (self.offen, self.in_arbeit, self.rueckfall, self.erledigt, self.ergebnisse):
            _privat(pfad, self.ordner)

    # ── Herzschlag ──────────────────────────────────────────────

    def herzschlag_schreiben(self) -> None:
        self._atomar(self.ordner / "herzschlag", self._uhr.jetzt().isoformat())

    def lebt(self) -> bool:
        try:
            zeit = datetime.fromisoformat((self.ordner / "herzschlag").read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return False
        return (self._uhr.jetzt() - zeit).total_seconds() <= self.herzschlag_ablauf_s

    # ── Kern: ablegen und abholen ───────────────────────────────

    def existiert(self, kennung: str) -> bool:
        return any((verz / f"{kennung}.json").exists()
                   for verz in (self.offen, self.in_arbeit, self.rueckfall, self.erledigt, self.zurueckgestellt))

    def naechste_nr(self, tag: str, mindestens: int) -> int:
        """Erste Abschnittsnummer ab ``mindestens``, zu der es noch keinen Auftrag des Tages gibt."""
        nr = max(1, mindestens)
        while self.existiert(f"{tag}-{nr:02d}"):
            nr += 1
        return nr

    def lege_ab(self, auftrag: dict) -> bool:
        """Legt den Auftrag atomar in ``offen/`` ab; ``False``, wenn es ihn schon gibt (idempotent)."""
        kennung = str(auftrag.get("id", ""))
        if not ID.match(kennung):
            raise ValueError("ungültige Auftragskennung")
        if self.existiert(kennung):
            return False
        self._stellen()
        self._atomar(self.offen / f"{kennung}.json", json.dumps(auftrag, ensure_ascii=False))
        return True

    def erledigt_markieren(self, kennung: str) -> None:
        self._stellen()
        self._atomar(self.erledigt / f"{kennung}.json", "{}")

    def pflege(self) -> tuple[list[dict], list[dict]]:
        """Holt Ergebnisse ab und prüft Frist und Herzschlag; gibt ``(ergebnisse, rueckfaelle)`` zurück.

        Ergebnisse: ``{"auftrag": …, "ergebnis": …}`` der gehaltenen Aufträge (abgeschlossen und markiert).
        Rückfälle: Aufträge, die der Kern nach dem bisherigen Verfahren selbst verarbeitet (Frist abgelaufen, kein
        Herzschlag, „kein Modell verfügbar“); sie liegen danach in ``rueckfall/``.
        """
        ergebnisse, rueckfaelle = [], []
        if not self.ordner.is_dir():
            return ergebnisse, rueckfaelle
        for pfad in sorted(self.ergebnisse.glob("*.json")) if self.ergebnisse.is_dir() else ():
            daten = _lies(pfad)
            with contextlib.suppress(OSError):
                pfad.unlink()
            halten = self.in_arbeit / pfad.name
            auftrag = _lies(halten)
            if daten is None or auftrag is None:
                continue  # nicht mehr gehalten oder unlesbar: verwerfen
            if daten.get("status") == "kein_modell":
                with contextlib.suppress(OSError):
                    os.rename(halten, self.rueckfall / pfad.name)
                    rueckfaelle.append(auftrag)
                continue
            with contextlib.suppress(OSError):
                halten.unlink()
            self.erledigt_markieren(str(auftrag.get("id", pfad.stem)))
            ergebnisse.append({"auftrag": auftrag, "ergebnis": daten})
        jetzt = self._uhr.jetzt()
        lebt = self.lebt()
        for verz in (self.offen, self.in_arbeit):
            for pfad in sorted(verz.glob("*.json")) if verz.is_dir() else ():
                auftrag = _lies(pfad)
                try:
                    alter = (jetzt - datetime.fromisoformat(str((auftrag or {}).get("ts")))).total_seconds()
                except ValueError:
                    alter = float("inf")
                if lebt and alter < self.frist_s:
                    continue
                _privat(self.rueckfall, self.ordner)
                try:
                    os.rename(pfad, self.rueckfall / pfad.name)
                except OSError:
                    continue  # der Arbeiter war schneller
                if auftrag is not None:
                    rueckfaelle.append(auftrag)
        self._aufraeumen_marken(jetzt)
        return ergebnisse, rueckfaelle

    def _aufraeumen_marken(self, jetzt: datetime) -> None:
        grenze = (jetzt - timedelta(days=ERLEDIGT_TAGE)).date().isoformat()
        for pfad in self.erledigt.glob("*.json") if self.erledigt.is_dir() else ():
            if pfad.stem[:10] < grenze:
                with contextlib.suppress(OSError):
                    pfad.unlink()

    # ── Hinweise des Arbeiters an den Kern ──────────────────────

    def hinweis_schreiben(self, text: str) -> None:
        """Arbeiter: legt eine kurze Meldung für die Anzeige ab (der Kern holt sie ab und löscht sie)."""
        name = f"{self._uhr.jetzt():%Y%m%dT%H%M%S%f}-{os.getpid()}-{next(_hinweis_nr):04d}.txt"
        with contextlib.suppress(OSError):
            self._atomar(self.ordner / "hinweise" / name, " ".join(text.split())[:HINWEIS_MAX])

    def hinweise_abholen(self) -> list[str]:
        """Kern: liest und löscht die Meldungen des Arbeiters (ältere zuerst, höchstens ``HINWEISE_MAX``)."""
        verz = self.ordner / "hinweise"
        texte: list[str] = []
        for pfad in sorted(verz.glob("*.txt"))[:HINWEISE_MAX] if verz.is_dir() else ():
            with contextlib.suppress(OSError):
                text = pfad.read_text(encoding="utf-8").strip()[:HINWEIS_MAX]
                pfad.unlink()
                if text:
                    texte.append(text)
        return texte

    # ── Arbeiter: übernehmen und liefern ────────────────────────


    def nimm(self) -> dict | None:
        """Übernimmt den ältesten offenen Auftrag per Umbenennen; wer umbenennen konnte, besitzt ihn."""
        self._stellen()
        for pfad in sorted(self.offen.glob("*.json"), key=_vorrang):
            try:
                os.rename(pfad, self.in_arbeit / pfad.name)
            except OSError:
                continue  # ein anderer Bearbeiter war schneller
            auftrag = _lies(self.in_arbeit / pfad.name)
            if auftrag is not None and ID.match(str(auftrag.get("id", ""))):
                return auftrag
            with contextlib.suppress(OSError):
                (self.in_arbeit / pfad.name).unlink()  # unlesbar: nicht liegen lassen
        return None

    def nimm_tag(self, tag: str) -> list[dict]:
        """Übernimmt alle weiteren offenen Aufträge desselben Tages (zum Bündeln), älteste zuerst."""
        self._stellen()
        gruppe: list[dict] = []
        for pfad in sorted(p for p in self.offen.glob(f"{tag}-*.json") if not _ist_pflege(p.name)):
            try:
                os.rename(pfad, self.in_arbeit / pfad.name)
            except OSError:
                continue
            auftrag = _lies(self.in_arbeit / pfad.name)
            if auftrag is not None and ID.match(str(auftrag.get("id", ""))) and auftrag.get("tag") == tag:
                gruppe.append(auftrag)
            else:
                with contextlib.suppress(OSError):
                    (self.in_arbeit / pfad.name).unlink()
        return gruppe

    def stelle_zurueck(self, auftrag: dict, bis: datetime) -> bool:
        """Arbeiter: legt einen gehaltenen Auftrag bis ``bis`` zurück (Tageszähler erreicht); er bleibt erhalten."""
        kennung = str(auftrag.get("id", ""))
        if not self.haelt(kennung):
            return False
        gestellt = {**auftrag, "zurueckgestellt_bis": bis.isoformat()}
        self._atomar(self.zurueckgestellt / f"{kennung}.json", json.dumps(gestellt, ensure_ascii=False))
        with contextlib.suppress(OSError):
            (self.in_arbeit / f"{kennung}.json").unlink()
        return True

    def hole_zurueckgestellte(self) -> int:
        """Arbeiter: gibt Aufträge frei, deren Zeit gekommen ist (zurück nach ``offen/``); Anzahl der freigegebenen."""
        jetzt, anzahl = self._uhr.jetzt(), 0
        for pfad in sorted(self.zurueckgestellt.glob("*.json")) if self.zurueckgestellt.is_dir() else ():
            auftrag = _lies(pfad)
            try:
                bis = datetime.fromisoformat(str((auftrag or {}).get("zurueckgestellt_bis")))
            except ValueError:
                bis = jetzt  # unlesbar: nicht für immer festhalten
            if bis > jetzt:
                continue
            self._stellen()
            if auftrag is not None:
                auftrag.pop("zurueckgestellt_bis", None)
                self._atomar(self.offen / pfad.name, json.dumps(auftrag, ensure_ascii=False))
            with contextlib.suppress(OSError):
                pfad.unlink()
            anzahl += 1
        return anzahl

    def verwirf_tag(self, tag: str) -> int:
        """SEC-F-46: verwirft alle noch nicht erledigten Aufträge eines Tages (und ihre Ergebnisse) und markiert sie als
        erledigt, damit weder Arbeiter noch Rückfall ihren Inhalt später schreiben; Anzahl der verworfenen."""
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", tag) is None:  # SEC-F-51: kein Muster, kein Pfad
            raise ValueError("Kein Datum")
        anzahl = 0
        for verz in (self.offen, self.in_arbeit, self.zurueckgestellt, self.rueckfall):
            if verz.is_symlink():  # SEC-F-51: verlinkten Ordnern wird nicht gefolgt
                continue
            treffer = sorted(p for p in verz.glob(f"{tag}-*.json") if not _ist_pflege(p.name)) if verz.is_dir() else []
            for pfad in treffer:
                if not ID.match(pfad.stem):
                    continue
                with contextlib.suppress(OSError):
                    (self.ergebnisse / pfad.name).unlink(missing_ok=True)
                    pfad.unlink()
                    self.erledigt_markieren(pfad.stem)
                    anzahl += 1
        return anzahl

    def im_rueckfall(self, kennung: str) -> bool:
        """SEC-F-50: liegt der Auftrag noch in ``rueckfall/`` (nicht inzwischen verworfen)?"""
        return (self.rueckfall / f"{kennung}.json").is_file()

    def haelt(self, kennung: str) -> bool:
        return (self.in_arbeit / f"{kennung}.json").exists()

    def liefere(self, kennung: str, ergebnis: dict) -> bool:
        """Legt das Ergebnis ab – nur, wenn der Auftrag noch in ``in_arbeit/`` liegt; sonst wird es verworfen."""
        if not self.haelt(kennung):
            return False
        self._atomar(self.ergebnisse / f"{kennung}.json", json.dumps(ergebnis, ensure_ascii=False))
        return True
