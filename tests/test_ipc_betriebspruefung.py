"""TASK-173: Betriebsprüfung `ss -ltnup` und `ss -lx` mit Fake-Ausgabe (SWR-CORE-022); nur lesend, kein echtes ss."""

from __future__ import annotations

import os
import stat
from pathlib import Path
from types import SimpleNamespace

from jarvis.ipc import betriebspruefung as bp

PFAD = Path("/run/user/1000/jarvis/anzeige.sock")
KOPF_PORTS = "Netid State Recv-Q Send-Q Local Address:Port Peer Address:Port Process\n"
KOPF_UNIX = "Netid State Recv-Q Send-Q Local Address:Port Peer Address:Port Process\n"
UNIX_OK = KOPF_UNIX + f"u_str LISTEN 0 4096 {PFAD} 4711 * 0\nu_str LISTEN 0 4096 /run/user/1000/bus 99 * 0\n"
FREMDER_PORT = ('tcp LISTEN 0 128 127.0.0.1:631 0.0.0.0:* users:(("cupsd",pid=812,fd=7))\n'
                'udp UNCONN 0 0 0.0.0.0:5353 0.0.0.0:* users:(("avahi-daemon",pid=700,fd=12))\n')
JARVIS_PORT = 'tcp LISTEN 0 5 127.0.0.1:8080 0.0.0.0:* users:(("python3",pid=4242,fd=9))\n'


def fake_stat(modus_socket=0o600, modus_dir=0o700, uid=1000):
    def stat_von(pfad):
        modus = modus_socket if pfad == PFAD else modus_dir
        art = stat.S_IFSOCK if pfad == PFAD else stat.S_IFDIR
        return SimpleNamespace(st_mode=art | modus, st_uid=uid)
    return stat_von


def lauf(ports=KOPF_PORTS, unix=UNIX_OK, pids=(4242,), **kw):
    return bp.pruefe(ports, unix, PFAD, pids, uid=1000, stat_von=kw.pop("stat_von", fake_stat()), **kw)


def fehler(befunde):
    return [b.text for b in befunde if not b.ok]


def test_alles_in_ordnung_ohne_port_mit_socket_0600():
    assert fehler(lauf(ports=KOPF_PORTS + FREMDER_PORT)) == []  # fremde Dienste zählen nicht


def test_lauschender_port_des_jarvis_prozesses_wird_gemeldet():
    meldung = fehler(lauf(ports=KOPF_PORTS + FREMDER_PORT + JARVIS_PORT))
    assert len(meldung) == 1 and "127.0.0.1:8080" in meldung[0] and "lauschender TCP/UDP-Port" in meldung[0]


def test_ohne_pid_ist_das_ergebnis_unbestimmt_und_nie_ok():
    """SEC-F-81/F-04: ``ss`` zeigt ``python3`` statt „jarvis“; ohne PID darf die Prüfung nie „kein Port“ melden."""
    assert any("PID unbekannt" in t for t in fehler(lauf(ports=KOPF_PORTS + FREMDER_PORT, pids=())))
    assert any("PID unbekannt" in t for t in fehler(lauf(ports=KOPF_PORTS + FREMDER_PORT + JARVIS_PORT, pids=())))


def _proc(tmp_path, eintraege):
    """Fake-/proc-Baum: pid → (cmdline-Teile, uid)."""
    for pid, (teile, uid) in eintraege.items():
        d = tmp_path / str(pid)
        d.mkdir()
        (d / "cmdline").write_bytes(b"\0".join(t.encode() for t in teile) + b"\0")
        os.utime(d, None)
        (d / "uid").write_text(str(uid))
    (tmp_path / "self").mkdir()
    (tmp_path / "cpuinfo").write_text("x")


def test_ermittle_pids_findet_jarvis_ueber_cmdline_nur_eigene_uid_und_nicht_sich_selbst(tmp_path):
    _proc(tmp_path, {
        4242: (["/x/.venv/bin/python3", "-m", "jarvis", "--sprache"], 1000),
        4300: (["/x/.venv/bin/python", "-m", "jarvis.anzeige"], 1000),
        4400: (["python3", "-m", "jarvis"], 0),  # fremde UID
        4500: (["python3", "-m", "jarvis.ipc.betriebspruefung"], 1000),  # die Prüfung selbst
        4600: (["python3", "-m", "http.server"], 1000),
        4700: (["vim", "jarvis"], 1000),
    })
    pids = bp.ermittle_pids(proc=tmp_path, uid=1000, eigene_pid=4500, uid_von=lambda p: int((p / "uid").read_text()))
    assert pids == [4242, 4300]


def test_main_ohne_pid_nutzt_die_ermittelten_pids_und_findet_den_port(monkeypatch, capsys):
    monkeypatch.setenv("XDG_RUNTIME_DIR", "/run/user/1000")
    ausgaben = {bp.SS_PORTS: KOPF_PORTS + JARVIS_PORT, bp.SS_UNIX: UNIX_OK}
    monkeypatch.setattr(bp, "_ss", lambda argumente: ausgaben[tuple(argumente)])
    monkeypatch.setattr(bp, "_stat_von", fake_stat())
    monkeypatch.setattr(os, "getuid", lambda: 1000)
    monkeypatch.setattr(bp, "ermittle_pids", lambda **kw: [4242])
    assert bp.main([]) == 1
    assert "FEHLER lauschender TCP/UDP-Port" in capsys.readouterr().out
    monkeypatch.setattr(bp, "ermittle_pids", lambda **kw: [])
    assert bp.main([]) == 1
    assert "PID unbekannt" in capsys.readouterr().out


def test_pid_ist_kein_teilstring_einer_anderen_pid():
    port = 'tcp LISTEN 0 5 0.0.0.0:9000 0.0.0.0:* users:(("x",pid=42420,fd=3))\n'
    assert fehler(lauf(ports=KOPF_PORTS + port)) == []


def test_socket_lauscht_nicht_wird_gemeldet():
    assert any("lauscht nicht genau einmal (0 Treffer)" in t for t in fehler(lauf(unix=KOPF_UNIX)))


def test_falsche_rechte_und_fremder_besitzer_werden_gemeldet():
    meldung = fehler(lauf(stat_von=fake_stat(modus_socket=0o666, modus_dir=0o755, uid=0)))
    assert any("Socket" in t and "0666" in t for t in meldung)
    assert any("Verzeichnis" in t and "0755" in t for t in meldung)
    assert sum("Besitzer uid=0" in t for t in meldung) == 2


def test_fehlender_socket_wird_gemeldet():
    def weg(pfad):
        raise FileNotFoundError(2, "No such file or directory")

    assert sum("nicht lesbar" in t for t in fehler(lauf(stat_von=weg))) == 2


def test_main_wertet_fake_ausgabe_aus_und_liefert_exitcode(monkeypatch, capsys):
    monkeypatch.setenv("XDG_RUNTIME_DIR", "/run/user/1000")
    ausgaben = {bp.SS_PORTS: KOPF_PORTS, bp.SS_UNIX: UNIX_OK}
    monkeypatch.setattr(bp, "_ss", lambda argumente: ausgaben[tuple(argumente)])
    monkeypatch.setattr(bp, "_stat_von", fake_stat())
    monkeypatch.setattr(os, "getuid", lambda: 1000)
    assert bp.main(["--pid", "4242"]) == 0
    assert "FEHLER" not in capsys.readouterr().out
    ausgaben[bp.SS_PORTS] = KOPF_PORTS + JARVIS_PORT
    assert bp.main(["--pid", "4242"]) == 1
    assert "FEHLER lauschender TCP/UDP-Port" in capsys.readouterr().out


def test_main_ohne_ss_meldet_exitcode_2(monkeypatch, capsys):
    monkeypatch.setenv("XDG_RUNTIME_DIR", "/run/user/1000")

    def kein_ss(argumente):
        raise FileNotFoundError("ss")

    monkeypatch.setattr(bp, "_ss", kein_ss)
    assert bp.main([]) == 2 and "ss nicht verfügbar" in capsys.readouterr().out


def test_main_ohne_runtime_dir_meldet_fehler(monkeypatch, capsys):
    monkeypatch.delenv("XDG_RUNTIME_DIR", raising=False)
    assert bp.main([]) == 1 and "XDG_RUNTIME_DIR" in capsys.readouterr().out
