"""Vervollständigte Test-Leitplanken (TASK-052; Funde F-01 bis F-03 aus dem Review TASK-036/037).

Kein Test berührt echte Daten: Ziele unter dem echten Datenpfad liegen in einem nie vorhandenen
Unterordner (ohne Wächter scheitert der Aufruf mit FileNotFoundError, legt also nichts an).
"""

from __future__ import annotations

import os
import pathlib
import socket
import sqlite3
from urllib.parse import quote

import pytest

from tests.leitplanken import EchteDatenFehler, NetzGesperrtFehler

_ECHT_HOME = pathlib.Path.home()
_NIE = "nie-vorhanden-leitplanke-052"


def _ziel() -> pathlib.Path:
    return _ECHT_HOME / ".local" / "share" / "jarvis" / _NIE / "daten.db"


# --- AK1 (F-01): weitere Audit-Ereignisse ---------------------------------------------


def test_truncate_echter_pfad_wirft():
    with pytest.raises(EchteDatenFehler):
        os.truncate(_ziel(), 0)


def test_chmod_echter_pfad_wirft():
    with pytest.raises(EchteDatenFehler):
        os.chmod(_ziel(), 0o600)


def test_chown_echter_pfad_wirft():
    with pytest.raises(EchteDatenFehler):
        os.chown(_ziel(), -1, -1)


def test_utime_echter_pfad_wirft():
    with pytest.raises(EchteDatenFehler):
        os.utime(_ziel(), None)


def test_symlink_an_echtem_pfad_wirft(tmp_path):
    with pytest.raises(EchteDatenFehler):
        os.symlink(tmp_path / "quelle", _ziel())


def test_link_von_oder_zu_echtem_pfad_wirft(tmp_path):
    quelle = tmp_path / "quelle"
    quelle.write_text("x")
    with pytest.raises(EchteDatenFehler):
        os.link(quelle, _ziel())
    with pytest.raises(EchteDatenFehler):
        os.link(_ziel(), tmp_path / "kopie")


def test_truncate_chmod_utime_symlink_link_in_tmp_path_erlaubt(tmp_path):
    datei = tmp_path / "a.txt"
    datei.write_text("abc")
    os.truncate(datei, 1)
    os.chmod(datei, 0o600)
    os.utime(datei, None)
    os.symlink(datei, tmp_path / "s")
    os.link(datei, tmp_path / "h")
    assert datei.read_text() == "a"


# --- AK2 (F-02): prozentkodierte SQLite-URI -------------------------------------------


def test_sqlite_uri_prozentkodierter_echter_pfad_wirft():
    kodiert = "/" + "".join(f"%{b:02X}" for b in str(_ziel())[1:].encode())  # jedes Zeichen kodiert
    assert kodiert != str(_ziel())
    with pytest.raises(EchteDatenFehler):
        sqlite3.connect(f"file:{kodiert}?mode=ro", uri=True)


def test_sqlite_uri_teilkodierter_pfad_wirft():
    teil = str(_ziel()).replace("jarvis", "%6Aarvis")
    assert "%6A" in teil
    with pytest.raises(EchteDatenFehler):
        sqlite3.connect(f"file:{teil}", uri=True)


def test_sqlite_uri_kodierter_pfad_in_tmp_path_erlaubt(tmp_path):
    ziel = tmp_path / "mit leerzeichen.db"
    with sqlite3.connect(f"file:{quote(str(ziel), safe='/')}", uri=True) as db:
        db.execute("create table t (x)")


# --- AK3 (F-03): Namensauflösung -------------------------------------------------------


def test_gethostbyaddr_fremde_adresse_wirft():
    with pytest.raises(NetzGesperrtFehler):
        socket.gethostbyaddr("8.8.8.8")


def test_gethostbyaddr_name_wirft():
    with pytest.raises(NetzGesperrtFehler):
        socket.gethostbyaddr("example.com")


def test_getnameinfo_fremde_adresse_wirft():
    with pytest.raises(NetzGesperrtFehler):
        socket.getnameinfo(("8.8.8.8", 80), 0)


def test_gethostbyaddr_und_getnameinfo_loopback_erlaubt():
    assert socket.gethostbyaddr("127.0.0.1")
    assert socket.getnameinfo(("127.0.0.1", 80), socket.NI_NUMERICHOST | socket.NI_NUMERICSERV)


def test_getaddrinfo_schluesselwort_fremder_name_wirft():
    with pytest.raises(NetzGesperrtFehler):
        socket.getaddrinfo(host="example.com", port=80)


def test_getaddrinfo_schluesselwort_localhost_erlaubt():
    assert socket.getaddrinfo(host="localhost", port=80, type=socket.SOCK_STREAM)


# --- Nacharbeit (Security-Audit G8): relative Pfade, Elternverzeichnisse, %Zone ------------


@pytest.fixture
def falsche_daten(tmp_path, monkeypatch):
    """Gefälschte echte Daten unter tmp_path; Arbeitsverzeichnis ist deren Elternverzeichnis."""
    from tests import leitplanken

    eltern = tmp_path / "eltern"
    echt = eltern / "daten"
    echt.mkdir(parents=True)
    monkeypatch.setattr(leitplanken, "ECHTE_PFADE", leitplanken.pfade_festhalten([echt]))
    monkeypatch.chdir(eltern)
    return eltern, echt


_REL = os.path.join("daten", "nie-vorhanden", "x")  # relativ zum Arbeitsverzeichnis, ohne dir_fd


@pytest.mark.parametrize("aufruf", [
    lambda: os.chmod(_REL, 0o600),
    lambda: os.chown(_REL, -1, -1),
    lambda: os.utime(_REL, None),
    lambda: os.symlink("irgendwo", _REL),
    lambda: os.link("irgendwo", _REL),
    lambda: os.rename("irgendwo", _REL),
    lambda: os.rename(_REL, "irgendwo"),
    lambda: os.remove(_REL),
    lambda: os.rmdir(_REL),
    lambda: os.mkdir(_REL),
    lambda: os.truncate(_REL, 0),
], ids=["chmod", "chown", "utime", "symlink", "link", "rename-dst", "rename-src", "remove", "rmdir", "mkdir",
        "truncate"])
def test_relativer_pfad_ohne_dir_fd_wirft(falsche_daten, aufruf):
    with pytest.raises(EchteDatenFehler):
        aufruf()


def test_relativer_pfad_mit_echtem_dir_fd_bleibt_namenspruefung(falsche_daten, tmp_path):
    fd = os.open(tmp_path, os.O_RDONLY)
    try:
        os.mkdir("neu", dir_fd=fd)  # relativ zu einem Deskriptor: erlaubt, nur der Name wird geprüft
        os.rmdir("neu", dir_fd=fd)
    finally:
        os.close(fd)


def test_rmtree_auf_elternverzeichnis_der_echten_daten_wirft(falsche_daten, tmp_path, monkeypatch):
    import shutil

    eltern, echt = falsche_daten
    monkeypatch.chdir(tmp_path)  # relative Namen beim Löschen dürfen nicht zufällig auf die Daten zeigen
    with pytest.raises(EchteDatenFehler):
        shutil.rmtree(eltern)
    assert echt.exists()


def test_rmdir_und_remove_auf_elternverzeichnis_wirft(falsche_daten):
    eltern, _ = falsche_daten
    with pytest.raises(EchteDatenFehler):
        os.rmdir(eltern)
    with pytest.raises(EchteDatenFehler):
        os.remove(eltern)


def test_rmtree_unbeteiligtes_verzeichnis_erlaubt(falsche_daten, tmp_path):
    import shutil

    fremd = tmp_path / "fremd"
    (fremd / "u").mkdir(parents=True)
    shutil.rmtree(fremd)
    assert not fremd.exists()


@pytest.mark.parametrize("ip", ["1.2.3.4%evil.example", "127.0.0.1%evil.example", "8.8.8.8%lo"])
def test_ip_mit_zone_ist_nicht_lokal(ip):
    with pytest.raises(NetzGesperrtFehler):
        socket.getaddrinfo(ip, 80)
    with pytest.raises(NetzGesperrtFehler):
        socket.gethostbyaddr(ip)
    with pytest.raises(NetzGesperrtFehler):
        socket.getnameinfo((ip, 80), 0)


def test_ipv6_mit_zone_bleibt_als_adresse_lokal():
    from tests import leitplanken

    assert leitplanken._lokaler_name("::1%lo")
    assert leitplanken._loopback_oder_localhost("::1%lo")
    assert not leitplanken._lokaler_name("1.2.3.4%x")
