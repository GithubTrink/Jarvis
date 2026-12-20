"""Startprüfung des Arbeiters (TASK-133, SIC-18): ``python -m jarvis.gk --pruefe`` und beim normalen Start.

Kein Netzaufruf; die Schlüsseldatei wird nur per ``lstat`` angesehen, nie geöffnet, ihr Wert nie gelesen und ihr Pfad
nie ausgegeben. Je Punkt gilt ``ok`` / ``fehlt`` / ``unsicher``. Bei ``fehlt`` oder ``unsicher`` startet der freie
Zugang nicht (der Kern arbeitet wie bisher weiter).
"""

from __future__ import annotations

import os
import shutil
import stat
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

OK = "ok"
FEHLT = "fehlt"
UNSICHER = "unsicher"

MINDEST_FREI_BYTES = 100 * 1024 * 1024


@dataclass(frozen=True)
class Punkt:
    name: str
    status: str
    text: str = ""

    def zeile(self) -> str:
        return f"{self.name}: {self.status}" + (f" – {self.text}" if self.text else "")


def _modus(st: os.stat_result) -> int:
    return stat.S_IMODE(st.st_mode)


def _konfiguration(warnungen: tuple[str, ...]) -> Punkt:
    """Warnungen von ``lade()`` zu ``gedaechtnis_ki.yaml`` (verworfene Datei, unbekannter Schlüssel) sind ein Befund.

    Genannt werden nur Datei und Schlüssel, nie der Grund (er könnte Werte enthalten) und nie ein Pfad.
    """
    betroffen: list[str] = []
    for warnung in warnungen:
        teile = str(warnung).split(": ", 2)
        if teile[0] != "gedaechtnis_ki.yaml":
            continue
        schluessel = teile[1] if len(teile) > 2 and teile[1] else ""
        betroffen.append(f"{teile[0]}: {schluessel}" if schluessel else teile[0])
    if not betroffen:
        return Punkt("Konfiguration", OK)
    return Punkt("Konfiguration", UNSICHER,
                 "Wert ungültig oder unbekannt, Nutzerwerte werden ignoriert (" + "; ".join(betroffen) + ")")


def konfig_fehler_punkt(fehler: Any) -> Punkt:
    """Punkt für eine kaputte Standardkonfiguration (``KonfigFehler``); nennt Datei und Schlüssel, nie den Grund."""
    ort = str(getattr(fehler, "datei", "")) + (f": {fehler.schluessel}" if getattr(fehler, "schluessel", "") else "")
    return Punkt("Konfiguration", FEHLT, f"Standardkonfiguration unbrauchbar ({ort})".replace(" ()", ""))


def _datenwurzel(wurzel: Path, uid: int, stat_fn: Callable[[Path], os.stat_result]) -> Punkt:
    try:
        st = stat_fn(wurzel)
    except OSError:
        return Punkt("Datenwurzel", FEHLT, "der Ordner existiert nicht")
    if not stat.S_ISDIR(st.st_mode):
        return Punkt("Datenwurzel", UNSICHER, "kein Ordner (oder eine Verknüpfung)")
    if _modus(st) & 0o077:
        return Punkt("Datenwurzel", UNSICHER, f"Rechte {_modus(st):04o}, erwartet 0700")
    if st.st_uid != uid:
        return Punkt("Datenwurzel", UNSICHER, "gehört einem anderen Benutzer")
    return Punkt("Datenwurzel", OK)


def _schluesseldatei(ki: Any, uid: int, stat_fn: Callable[[Path], os.stat_result]) -> Punkt:
    if not ki.aktiv:
        return Punkt("Schlüsseldatei", OK, "nicht nötig (freier Zugang ist aus)")
    pfad = Path(os.path.expanduser(str(ki.zugang.schluessel_datei)))
    try:
        st = stat_fn(pfad)
    except OSError:
        return Punkt("Schlüsseldatei", FEHLT, "die Datei fehlt")
    if stat.S_ISLNK(st.st_mode):
        return Punkt("Schlüsseldatei", UNSICHER, "ist eine Verknüpfung")
    if not stat.S_ISREG(st.st_mode):
        return Punkt("Schlüsseldatei", UNSICHER, "ist keine gewöhnliche Datei")
    if _modus(st) != 0o600:
        return Punkt("Schlüsseldatei", UNSICHER, f"Rechte {_modus(st):04o}, erwartet 0600")
    if st.st_uid != uid:
        return Punkt("Schlüsseldatei", UNSICHER, "gehört einem anderen Benutzer")
    return Punkt("Schlüsseldatei", OK)


def _zugangsordner(wurzel: Path) -> Punkt:
    ordner = wurzel / "gk"
    if ordner.is_dir():
        if os.access(ordner, os.W_OK | os.X_OK):
            return Punkt("Zugangsordner", OK)
        return Punkt("Zugangsordner", UNSICHER, "gk/ ist nicht schreibbar")
    if wurzel.is_dir() and os.access(wurzel, os.W_OK | os.X_OK):
        return Punkt("Zugangsordner", OK, "wird beim ersten Lauf angelegt")
    return Punkt("Zugangsordner", FEHLT, "gk/ kann nicht angelegt werden")


def _plattenplatz(wurzel: Path, disk_usage: Callable[[Path], Any], mindest: int) -> Punkt:
    pfad = wurzel
    while not pfad.exists() and pfad != pfad.parent:
        pfad = pfad.parent
    try:
        frei = int(disk_usage(pfad).free)
    except OSError:
        return Punkt("Plattenplatz", FEHLT, "nicht ermittelbar")
    if frei < mindest:
        mib = 1024 * 1024
        return Punkt("Plattenplatz", UNSICHER, f"nur {frei // mib} MiB frei, nötig {mindest // mib}")
    return Punkt("Plattenplatz", OK)


def pruefe(ki: Any, wurzel: Path, *, uid: int | None = None,
           stat_fn: Callable[[Path], os.stat_result] = os.lstat,
           disk_usage: Callable[[Path], Any] = shutil.disk_usage,
           mindest_frei: int = MINDEST_FREI_BYTES, warnungen: tuple[str, ...] = ()) -> list[Punkt]:
    """Prüft Konfiguration (geladen, mit ``warnungen``), Datenwurzel, Schlüsseldatei, Zugangsordner, Platz."""
    benutzer = os.getuid() if uid is None else uid
    wurzel = Path(wurzel)
    return [_konfiguration(tuple(warnungen)),
            _datenwurzel(wurzel, benutzer, stat_fn),
            _schluesseldatei(ki, benutzer, stat_fn),
            _zugangsordner(wurzel),
            _plattenplatz(wurzel, disk_usage, mindest_frei)]


def in_ordnung(punkte: list[Punkt]) -> bool:
    return all(p.status == OK for p in punkte)


def bericht(punkte: list[Punkt]) -> str:
    return "\n".join(p.zeile() for p in punkte)


def hinweis(punkte: list[Punkt]) -> str:
    """Kurzer Text für die Anzeige (nennt Punkte und Gründe, nie einen Schlüsselwert oder -pfad)."""
    offen = "; ".join(p.zeile() for p in punkte if p.status != OK)
    return f"Freier Zugang der Gedächtnis-KI startet nicht: {offen} – der Kern arbeitet nach dem bisherigen Verfahren."
