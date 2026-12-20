"""Zustand je Modell und des Zugangs (TASK-129, ARCH-053, Konzept §6.4 und §6.5).

Zustände je Modell: ``unbekannt`` → ``geeignet`` (Eignungstest bestanden) → ``bereit`` (Aufruf gelungen);
``abkuehlen`` (429/5xx/Zeitlimit, Wartezeit 1 → 5 → 30 min), ``ungeeignet`` (400 oder Plan dreimal ungültig, 24 h),
``entfernt`` (404, 24 h, danach wieder ``unbekannt``). Ein ungeeignetes oder entferntes Modell wird nach Ablauf der
Sperre neu geprüft. Der Zustand steht in ``<wurzel>/gk/modelle.json`` (atomar, 0600) und übersteht einen Neustart.
Gespeichert werden nur Kennungen, Zustände, Zeitstempel und Zahlen – nie Inhalte.

Zustand des Zugangs (``konto``): Pause bis zu einem Zeitpunkt (402: bis zum nächsten UTC-Tag; drei Modelle nacheinander
mit 429: 15 min; keine Verbindung: 1 → 5 → 15 min).
"""

from __future__ import annotations

import contextlib
import functools
import json
import os
import re
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from jarvis.core.uhr import Uhr
from jarvis.gk.sperre import ablage_sperre

UNBEKANNT, GEEIGNET, BEREIT = "unbekannt", "geeignet", "bereit"
ABKUEHLEN, UNGEEIGNET, ENTFERNT = "abkuehlen", "ungeeignet", "entfernt"
SPERRE = timedelta(hours=24)
ABKUEHL_MIN = (1, 5, 30)
OFFLINE_MIN = (1, 5, 15)
SERIE_429_PAUSE = timedelta(minutes=15)
SERIE_429_GRENZE = 3
PLAN_FEHLER_GRENZE = 3
_KENNUNG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")


_ZUSTAENDE = frozenset({UNBEKANNT, GEEIGNET, BEREIT, ABKUEHLEN, UNGEEIGNET, ENTFERNT})


def _ganzzahl(wert: object) -> int:
    return wert if isinstance(wert, int) and not isinstance(wert, bool) and wert >= 0 else 0


def _saubere_eintraege(rohe: object) -> dict[str, dict]:
    """Behält nur Einträge mit gültiger Kennung und bekanntem Zustand; Zähler werden zu Ganzzahlen (SEC-F-19, F-08)."""
    if not isinstance(rohe, dict):
        return {}
    ergebnis: dict[str, dict] = {}
    for kennung, e in rohe.items():
        if not (isinstance(kennung, str) and _KENNUNG.match(kennung) and isinstance(e, dict)):
            continue
        if e.get("zustand") not in _ZUSTAENDE:
            continue
        e = dict(e)
        for feld in ("fehler", "plan_fehler"):
            if feld in e:
                e[feld] = _ganzzahl(e[feld])
        ergebnis[kennung] = e
    return ergebnis


def _mutiert(methode):
    """Mutator: unter Dateisperre, mit frisch gelesenem Stand (mehrere Objekte/Prozesse verlieren keine Änderung)."""

    @functools.wraps(methode)
    def umhuellt(self, *args, **kw):
        if self._tiefe:
            return methode(self, *args, **kw)
        with ablage_sperre(self._datei):
            self._tiefe += 1
            try:
                self._lade()
                return methode(self, *args, **kw)
            finally:
                self._tiefe -= 1

    return umhuellt


class Zustaende:
    def __init__(self, ordner: Path, uhr: Uhr) -> None:
        self._datei = Path(ordner) / "modelle.json"
        self._uhr = uhr
        self._modelle: dict[str, dict] = {}
        self._konto: dict = {}
        self._tiefe = 0
        self._lade()

    # ── Ablage ──────────────────────────────────────────────────────────────

    def _lade(self) -> None:
        """Liest die Ablage; fehlt oder zerbricht sie, beginnt der Zustand leer (Neuaufbau, kein ``KeyError``)."""
        modelle: dict[str, dict] = {}
        konto: dict = {}
        try:
            daten = json.loads(self._datei.read_text(encoding="utf-8"))
            if isinstance(daten, dict):
                modelle = _saubere_eintraege(daten.get("modelle"))
                rohes_konto = daten.get("konto")
                if isinstance(rohes_konto, dict):
                    konto = dict(rohes_konto)
                    for feld in ("serie_429", "offline_stufe"):
                        if feld in konto:
                            konto[feld] = _ganzzahl(konto[feld])
        except (OSError, ValueError, RecursionError):
            pass
        self._modelle = modelle
        self._konto = konto

    def _speichere(self) -> None:
        self._datei.parent.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(prefix=".", suffix=".tmp", dir=self._datei.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as datei:
                datei.write(json.dumps({"modelle": self._modelle, "konto": self._konto}, ensure_ascii=False))
                datei.flush()
                os.fsync(datei.fileno())
            os.chmod(temp, 0o600)
            os.replace(temp, self._datei)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temp)
            raise

    def _zeit(self, text: object) -> datetime | None:
        try:
            zeit = datetime.fromisoformat(str(text))
        except ValueError:
            return None
        return zeit if zeit.tzinfo is not None else None  # ohne Zeitzone nicht vergleichbar

    def _eintrag(self, kennung: str) -> dict:
        return self._modelle.setdefault(kennung, {"zustand": UNBEKANNT})

    # ── Abfrage ─────────────────────────────────────────────────────────────

    def zustand(self, kennung: str) -> str:
        """Wirksamer Zustand; abgelaufene Sperren zählen als ``unbekannt`` (neuer Eignungstest)."""
        e = self._modelle.get(kennung)
        if e is None:
            return UNBEKANNT
        bis = self._zeit(e.get("bis")) if e.get("bis") else None
        if e["zustand"] in (UNGEEIGNET, ENTFERNT) and (bis is None or self._uhr.jetzt() >= bis):
            return UNBEKANNT
        return e["zustand"]

    def nutzbar(self, kennung: str) -> bool:
        """``geeignet``/``bereit``, sowie ``abkuehlen`` nach Ablauf der Wartezeit (der nächste Aufruf ist die Probe)."""
        zustand = self.zustand(kennung)
        if zustand in (GEEIGNET, BEREIT):
            return True
        if zustand == ABKUEHLEN:
            bis = self._zeit(self._modelle[kennung].get("bis"))
            return bis is None or self._uhr.jetzt() >= bis
        return False

    def braucht_eignungstest(self, kennung: str) -> bool:
        return self.zustand(kennung) == UNBEKANNT

    def gesperrt(self, kennungen) -> set[str]:
        """Kennungen, die jetzt weder benutzt noch geprüft werden dürfen (ungeeignet, entfernt, noch am Abkühlen)."""
        return {k for k in kennungen if not self.nutzbar(k) and not self.braucht_eignungstest(k)}

    def erfolge(self) -> dict[str, datetime]:
        return {k: z for k, e in self._modelle.items() if (z := self._zeit(e.get("zuletzt_ok"))) is not None}

    def dauern(self) -> dict[str, float]:
        return {k: float(e["dauer_s"]) for k, e in self._modelle.items()
                if isinstance(e.get("dauer_s"), int | float) and not isinstance(e.get("dauer_s"), bool)}

    def letzter_erfolg(self, kennung: str) -> datetime | None:
        return self.erfolge().get(kennung)

    # ── Übergänge je Modell ─────────────────────────────────────────────────

    @_mutiert
    def eignung_bestanden(self, kennung: str) -> None:
        e = self._eintrag(kennung)
        e.update(zustand=GEEIGNET, bis=None)
        self._speichere()

    @_mutiert
    def eignung_durchgefallen(self, kennung: str) -> None:
        self._sperre(kennung, UNGEEIGNET)

    @_mutiert
    def ungeeignet(self, kennung: str) -> None:
        """400: Anfrage für dieses Modell ungültig."""
        self._sperre(kennung, UNGEEIGNET)

    @_mutiert
    def entfernt(self, kennung: str) -> None:
        """404: Modell oder Endpunkt unbekannt."""
        self._sperre(kennung, ENTFERNT)

    def _sperre(self, kennung: str, zustand: str) -> None:
        self._eintrag(kennung).update(zustand=zustand, bis=(self._uhr.jetzt() + SPERRE).isoformat())
        self._speichere()

    @_mutiert
    def erfolg(self, kennung: str, dauer_s: float | None = None) -> None:
        e = self._eintrag(kennung)
        e.update(zustand=BEREIT, bis=None, fehler=0, zuletzt_ok=self._uhr.jetzt().isoformat())
        if dauer_s is not None:
            e["dauer_s"] = round(float(dauer_s), 3)
        self._konto.update(serie_429=0, offline_stufe=0)
        self._speichere()

    @_mutiert
    def abkuehlen(self, kennung: str, warte_s: float | None = None) -> float:
        """429/5xx/Zeitlimit: Wartezeit aus der Antwort, sonst 1 → 5 → 30 min; liefert die Wartezeit in Sekunden."""
        e = self._eintrag(kennung)
        n = int(e.get("fehler", 0))
        warte = warte_s if warte_s is not None else ABKUEHL_MIN[min(n, len(ABKUEHL_MIN) - 1)] * 60.0
        e.update(zustand=ABKUEHLEN, fehler=n + 1, bis=(self._uhr.jetzt() + timedelta(seconds=warte)).isoformat())
        self._speichere()
        return warte

    @_mutiert
    def plan_ungueltig(self, kennung: str) -> bool:
        """Ein Auftrag ohne gültigen Plan; beim dritten Mal ist das Modell 24 h ungeeignet (``True``)."""
        e = self._eintrag(kennung)
        e["plan_fehler"] = int(e.get("plan_fehler", 0)) + 1
        if e["plan_fehler"] >= PLAN_FEHLER_GRENZE:
            e["plan_fehler"] = 0
            self._sperre(kennung, UNGEEIGNET)
            return True
        self._speichere()
        return False

    @_mutiert
    def plan_gueltig(self, kennung: str) -> None:
        e = self._modelle.get(kennung)
        if e is not None and e.get("plan_fehler"):
            e["plan_fehler"] = 0
            self._speichere()

    # ── Zustand des Zugangs ─────────────────────────────────────────────────

    def pause_bis(self) -> datetime | None:
        bis = self._zeit(self._konto.get("pause_bis")) if self._konto.get("pause_bis") else None
        return bis if bis is not None and self._uhr.jetzt() < bis else None

    @_mutiert
    def pausiere_bis(self, bis: datetime, grund: str) -> None:
        self._konto.update(pause_bis=bis.isoformat(), grund=grund)
        self._speichere()

    @_mutiert
    def serie_429(self) -> bool:
        """Zählt ein weiteres Modell mit 429 nacheinander; ``True``, wenn der Zugang 15 min pausiert wird."""
        n = int(self._konto.get("serie_429", 0)) + 1
        self._konto["serie_429"] = n
        if n >= SERIE_429_GRENZE:
            self._konto["serie_429"] = 0
            self.pausiere_bis(self._uhr.jetzt() + SERIE_429_PAUSE, "429")
            return True
        self._speichere()
        return False

    @_mutiert
    def offline(self) -> float:
        """Keine Verbindung: alle Aufrufe pausieren, erneut nach 1 → 5 → 15 min; liefert die Wartezeit in Sekunden."""
        n = int(self._konto.get("offline_stufe", 0))
        warte = OFFLINE_MIN[min(n, len(OFFLINE_MIN) - 1)] * 60.0
        self._konto["offline_stufe"] = n + 1
        self.pausiere_bis(self._uhr.jetzt() + timedelta(seconds=warte), "offline")
        return warte
