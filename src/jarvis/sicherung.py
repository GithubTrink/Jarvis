"""Nächtliche Sicherung (TASK-031, SWR-MEM-005): Gedächtnis und Verlauf auf das Netzlaufwerk.

Aufruf: ``python -m jarvis.sicherung [--ziel ORDNER]`` (gedacht für einen systemd-Timer, siehe ``systemd/``).
Gesichert werden ``memory/``, die Tageszusammenfassungen ``verlauf/*.md``, der Vault ``brain/`` (unter der
Schreibsperre; ohne ``.gk/versionen``, ``.gk/papierkorb`` und ``.obsidian/workspace*.json``), ``ausgabe/journal.jsonl``
und ``kosten.json`` – **nie** der Wortlaut
(``wortlaut/``) und nicht der Suchindex (wird aus den Dateien neu aufgebaut). Jede Sicherung entsteht in einem
Temporärordner und wird erst danach umbenannt; es bleiben die letzten 14 Stände. Ein fehlendes Ziel ist ein Fehler im
Protokoll (Rückgabewert 1), kein Absturz.
"""

from __future__ import annotations

import argparse
import fnmatch
import logging
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from jarvis.core.gedaechtnis_schreiber import schreibsperre
from jarvis.pfade import jarvis_home

log = logging.getLogger("jarvis.sicherung")

ZIEL_STANDARD = Path.home() / "NetworkDrives" / "Projekte" / "Backup" / "Jarvis"
STAENDE = 14
_FORMAT = "%Y-%m-%dT%H%M%S"


def _ausnehmen(ordner: str, name: str) -> bool:
    ordnername = Path(ordner).name
    if ordnername == ".gk":
        return name in ("versionen", "papierkorb", "sperre")
    if ordnername == ".obsidian":
        return fnmatch.fnmatch(name, "workspace*.json")
    return name.startswith(".") and name.endswith(".tmp")  # halbfertige Schreibdatei


def _ohne_masse(ordner: str, namen: list[str]) -> list[str]:
    """Ausnahmen im Vault: Vorzustände, Papierkorb (sonst vervielfachen sich Stände), Sperre, ``workspace*.json``;
    Symlinks werden nie gesichert (SEC-F-05)."""
    return [name for name in namen if _ausnehmen(ordner, name) or (Path(ordner) / name).is_symlink()]


def _ohne_links(ordner: str, namen: list[str]) -> list[str]:
    return [name for name in namen if (Path(ordner) / name).is_symlink()]


def _datei(quelle: Path) -> bool:
    return quelle.is_file() and not quelle.is_symlink()


def _lokal_kopieren(wurzel: Path, lokal: Path) -> None:
    """Unter der Schreibsperre auf die lokale Platte kopieren (kurz), nicht aufs Netz (SEC-F-03)."""
    with schreibsperre(wurzel):  # kein halber Lauf in der Sicherung (Konzept §9.13), auch memory/ und verlauf/
        if (wurzel / "memory").is_dir() and not (wurzel / "memory").is_symlink():
            shutil.copytree(wurzel / "memory", lokal / "memory", ignore=_ohne_links)
        verlauf = wurzel / "verlauf"
        if verlauf.is_dir() and not verlauf.is_symlink():
            (lokal / "verlauf").mkdir()
            for datei in sorted(verlauf.glob("*.md")):  # nie wortlaut/
                if _datei(datei):
                    shutil.copy2(datei, lokal / "verlauf" / datei.name)
        if (wurzel / "brain").is_dir() and not (wurzel / "brain").is_symlink():
            shutil.copytree(wurzel / "brain", lokal / "brain", ignore=_ohne_masse)
        if _datei(wurzel / "ausgabe" / "journal.jsonl"):
            (lokal / "ausgabe").mkdir()
            shutil.copy2(wurzel / "ausgabe" / "journal.jsonl", lokal / "ausgabe" / "journal.jsonl")
        if _datei(wurzel / "kosten.json"):
            shutil.copy2(wurzel / "kosten.json", lokal / "kosten.json")


def sichere(wurzel: Path, ziel: Path, jetzt: datetime | None = None, staende: int = STAENDE) -> Path:
    """Legt einen neuen Stand unter ``ziel`` an und gibt dessen Ordner zurück; wirft ``OSError`` bei Fehlern."""
    jetzt = jetzt or datetime.now()
    if not ziel.is_dir():
        raise FileNotFoundError(f"Sicherungsziel fehlt: {ziel}")
    name = jetzt.strftime(_FORMAT)
    temp, fertig = ziel / f".tmp-{name}", ziel / name
    shutil.rmtree(temp, ignore_errors=True)
    try:
        with tempfile.TemporaryDirectory(prefix="jarvis-sicherung-") as lokal:
            _lokal_kopieren(wurzel, Path(lokal))  # unter der Sperre, lokal
            shutil.copytree(lokal, temp)  # ohne Sperre: die Netzkopie blockiert den Dialog nicht
        temp.rename(fertig)
    except OSError:
        shutil.rmtree(temp, ignore_errors=True)
        raise
    alte = sorted(p for p in ziel.iterdir() if p.is_dir() and not p.name.startswith("."))
    for p in alte[:-staende]:
        shutil.rmtree(p, ignore_errors=True)
    return fertig


def stelle_wieder_her(stand: Path, wurzel: Path) -> None:
    """Spielt einen Stand in ein (leeres) Datenverzeichnis zurück."""
    wurzel.mkdir(parents=True, exist_ok=True)
    for name in ("memory", "verlauf", "brain", "ausgabe"):
        if (stand / name).is_dir():
            shutil.copytree(stand / name, wurzel / name, dirs_exist_ok=True)
    if (stand / "kosten.json").is_file():
        shutil.copy2(stand / "kosten.json", wurzel / "kosten.json")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m jarvis.sicherung", description="Sicherung von Gedächtnis und Verlauf")
    ap.add_argument("--ziel", type=Path, default=ZIEL_STANDARD, help="Zielordner (Standard: Netzlaufwerk Backup)")
    ap.add_argument("--wiederherstellen", type=Path, metavar="STAND",
                    help="Stand in das Datenverzeichnis zurückspielen")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        if a.wiederherstellen:
            stelle_wieder_her(a.wiederherstellen, jarvis_home())
            log.info("Wiederhergestellt aus %s", a.wiederherstellen)
        else:
            log.info("Sicherung angelegt: %s", sichere(jarvis_home(), a.ziel))
    except OSError as exc:
        log.error("Sicherung fehlgeschlagen: %s: %s", type(exc).__name__, exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
