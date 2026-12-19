"""Auftragsordner zwischen Kern und Gedächtnis-Arbeiter (TASK-119, ARCH-052, Konzept §4.3, §7.4, §12.2).

Die Kopplung läuft nur über Dateien unter ``<wurzel>/gk/`` (nicht im Vault, nicht gesichert)::

    auftraege/offen/<id>.json       vom Kern abgelegt (temporär schreiben, dann umbenennen)
    auftraege/in_arbeit/<id>.json   vom Arbeiter per Umbenennen übernommen (= Belegung)
    auftraege/rueckfall/<id>.json   vom Kern zurückgeholt (Frist oder Herzschlag)
    auftraege/erledigt/<id>.json    Marke: der Auftrag ist abgeschlossen (nichts wird doppelt verarbeitet)
    ergebnisse/<id>.json            vom Arbeiter; der Kern liest und löscht
    herzschlag                      Zeitstempel des Arbeiters

Wer umbenennen konnte, besitzt den Auftrag. Ein Ergebnis zu einem Auftrag, der nicht mehr in ``in_arbeit/`` liegt, wird
verworfen. Der Kern wartet nie auf den Arbeiter: er legt ab und kehrt zurück; die Pflegeschleife holt ab.
Diese Datei ist die dünne Schnittstelle des Kerns; sie importiert nichts aus ``jarvis.gk``.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from jarvis.core.uhr import Uhr

ID = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{2,}$")
ERLEDIGT_TAGE = 14


def _lies(pfad: Path) -> dict | None:
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return daten if isinstance(daten, dict) else None


def _atomar(ziel: Path, text: str) -> None:
    ziel.parent.mkdir(parents=True, exist_ok=True)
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
        self.ergebnisse = self.ordner / "ergebnisse"

    def _stellen(self) -> None:
        for pfad in (self.offen, self.in_arbeit, self.rueckfall, self.erledigt, self.ergebnisse):
            pfad.mkdir(parents=True, exist_ok=True)

    # ── Herzschlag ──────────────────────────────────────────────

    def herzschlag_schreiben(self) -> None:
        _atomar(self.ordner / "herzschlag", self._uhr.jetzt().isoformat())

    def lebt(self) -> bool:
        try:
            zeit = datetime.fromisoformat((self.ordner / "herzschlag").read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return False
        return (self._uhr.jetzt() - zeit).total_seconds() <= self.herzschlag_ablauf_s

    # ── Kern: ablegen und abholen ───────────────────────────────

    def existiert(self, kennung: str) -> bool:
        return any((verz / f"{kennung}.json").exists()
                   for verz in (self.offen, self.in_arbeit, self.rueckfall, self.erledigt))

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
        _atomar(self.offen / f"{kennung}.json", json.dumps(auftrag, ensure_ascii=False))
        return True

    def erledigt_markieren(self, kennung: str) -> None:
        self._stellen()
        _atomar(self.erledigt / f"{kennung}.json", "{}")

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
                self.rueckfall.mkdir(parents=True, exist_ok=True)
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

    # ── Arbeiter: übernehmen und liefern ────────────────────────

    def nimm(self) -> dict | None:
        """Übernimmt den ältesten offenen Auftrag per Umbenennen; wer umbenennen konnte, besitzt ihn."""
        self._stellen()
        for pfad in sorted(self.offen.glob("*.json")):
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

    def haelt(self, kennung: str) -> bool:
        return (self.in_arbeit / f"{kennung}.json").exists()

    def liefere(self, kennung: str, ergebnis: dict) -> bool:
        """Legt das Ergebnis ab – nur, wenn der Auftrag noch in ``in_arbeit/`` liegt; sonst wird es verworfen."""
        if not self.haelt(kennung):
            return False
        _atomar(self.ergebnisse / f"{kennung}.json", json.dumps(ergebnis, ensure_ascii=False))
        return True
