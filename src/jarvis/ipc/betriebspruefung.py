"""Betriebsprüfung des IPC (SWR-CORE-022, TASK-054/-173): nur lesend, ändert nichts.

``python -m jarvis.ipc.betriebspruefung [--pid N]…`` wertet ``ss -ltnup`` und ``ss -lx`` aus und prüft den Socket mit
``stat``. Ergebnis: kein lauschender TCP/UDP-Port des Jarvis-Prozesses (``--pid``, sonst ermittelt die Prüfung die PIDs
lesend aus ``/proc/*/cmdline`` mit ``-m jarvis``, nur eigene UID; ohne PID ist das Ergebnis „unbestimmt“, Exit 1),
der Unix-Socket unter ``$XDG_RUNTIME_DIR`` lauscht, gehört dem eigenen Benutzer und hat 0600, sein Verzeichnis 0700.
Exit-Code 0 = alles in Ordnung, 1 = Abweichung, 2 = ``ss`` nicht verfügbar.
"""

from __future__ import annotations

import argparse
import os
import re
import stat
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from jarvis.ipc.pfad import IpcFehler, socket_pfad
from jarvis.sec.umgebung import starte

SS_PORTS = ("ss", "-ltnup")
SS_UNIX = ("ss", "-lx")


@dataclass(frozen=True)
class Befund:
    ok: bool
    text: str


def ermittle_pids(*, proc: Path = Path("/proc"), uid: int | None = None, eigene_pid: int | None = None,
                  uid_von: Callable[[Path], int] | None = None) -> list[int]:
    """PIDs laufender Jarvis-Prozesse (``-m jarvis`` oder ``-m jarvis.…`` in der Kommandozeile), nur eigene UID, rein
    lesend. Die Prüfung selbst (``-m jarvis.ipc.betriebspruefung``) zählt nicht. ``ss`` zeigt nur ``python3``."""
    uid = os.getuid() if uid is None else uid
    eigene_pid = os.getpid() if eigene_pid is None else eigene_pid
    uid_von = uid_von or (lambda p: p.stat().st_uid)
    pids: list[int] = []
    try:
        eintraege = sorted((p for p in proc.iterdir() if p.name.isdigit()), key=lambda p: int(p.name))
    except OSError:
        return []
    for eintrag in eintraege:
        pid = int(eintrag.name)
        try:
            if pid == eigene_pid or uid_von(eintrag) != uid:
                continue
            teile = (eintrag / "cmdline").read_bytes().decode("utf-8", "replace").split("\0")
        except OSError:
            continue
        if any(a == "-m" and (n == "jarvis" or (n.startswith("jarvis.") and n != "jarvis.ipc.betriebspruefung"))
               for a, n in zip(teile, teile[1:], strict=False)):
            pids.append(pid)
    return pids


def lauschende_ports(ausgabe: str, pids: Sequence[int] = ()) -> list[str]:
    """Zeilen aus ``ss -ltnup``, die zu Jarvis gehören (Prozessspalte mit einer der PIDs)."""
    treffer = []
    for zeile in ausgabe.splitlines():
        teile = zeile.split()
        if not teile or teile[0] in ("Netid", "State") or not re.match(r"^(tcp|udp)", teile[0], re.I):
            continue
        if any(f"pid={p}," in zeile or zeile.endswith(f"pid={p}") for p in pids):
            treffer.append(zeile.strip())
    return treffer


def unix_lauscher(ausgabe: str, pfad: Path) -> list[str]:
    """Zeilen aus ``ss -lx``, deren lokale Adresse der erwartete Socket-Pfad ist."""
    return [z.strip() for z in ausgabe.splitlines() if str(pfad) in z.split() and "LISTEN" in z]


def pruefe(ss_ports: str, ss_unix: str, pfad: Path, pids: Sequence[int] = (), *,
           stat_von: Callable[[Path], os.stat_result] | None = None, uid: int | None = None) -> list[Befund]:
    uid = os.getuid() if uid is None else uid
    stat_von = stat_von or _stat_von
    befunde: list[Befund] = []
    ports = lauschende_ports(ss_ports, pids)
    if not pids:  # unbestimmt statt „kein Port“: ohne PID lässt sich ein Port nicht Jarvis zuordnen (SEC-F-81)
        befunde.append(Befund(False, "PID unbekannt: kein laufender Jarvis-Prozess gefunden, Portprüfung nicht möglich"
                                     " (Jarvis starten oder --pid angeben)"))
    else:
        befunde.append(Befund(not ports, "kein lauschender TCP/UDP-Port" if not ports
                              else "lauschender TCP/UDP-Port: " + "; ".join(ports)))
    lauscher = unix_lauscher(ss_unix, pfad)
    befunde.append(Befund(len(lauscher) == 1, f"Unix-Socket {pfad} lauscht" if len(lauscher) == 1
                          else f"Unix-Socket {pfad} lauscht nicht genau einmal ({len(lauscher)} Treffer)"))
    for ziel, soll_modus, art in ((pfad, 0o600, "Socket"), (pfad.parent, 0o700, "Verzeichnis")):
        try:
            st = stat_von(ziel)
        except OSError as exc:
            befunde.append(Befund(False, f"{art} {ziel} nicht lesbar: {exc.strerror or type(exc).__name__}"))
            continue
        modus = stat.S_IMODE(st.st_mode)
        befunde.append(Befund(modus == soll_modus, f"{art} {ziel}: Rechte {modus:04o} (soll {soll_modus:04o})"))
        befunde.append(Befund(st.st_uid == uid, f"{art} {ziel}: Besitzer uid={st.st_uid} (soll {uid})"))
    return befunde


def _stat_von(pfad: Path) -> os.stat_result:
    return os.stat(pfad)


def _ss(argumente: Sequence[str]) -> str:
    return starte(list(argumente), capture_output=True, text=True, check=True, timeout=10).stdout


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pid", type=int, action="append", default=[],
                        help="PID des laufenden Jarvis (mehrfach möglich)")
    args = parser.parse_args(argv)
    try:
        pfad = socket_pfad()
    except IpcFehler as exc:
        print(f"FEHLER: {exc}")
        return 1
    try:
        ports, unix = _ss(SS_PORTS), _ss(SS_UNIX)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"FEHLER: ss nicht verfügbar ({type(exc).__name__})")
        return 2
    pids = args.pid or ermittle_pids()
    befunde = pruefe(ports, unix, pfad, pids)
    for b in befunde:
        print(("OK     " if b.ok else "FEHLER ") + b.text)
    return 0 if all(b.ok for b in befunde) else 1


if __name__ == "__main__":
    sys.exit(main())
