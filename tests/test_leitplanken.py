"""Wächter-Tests für die Test-Leitplanken (TASK-015).

Traceability: TASK-015 (Akzeptanzkriterien 1 und 2; Auflage A-1).
Es wird nie eine echte Datei berührt: der Wächter greift vor dem Dateisystem.
"""

from __future__ import annotations

import io
import os
import pathlib
import socket

import pytest

from tests.leitplanken import EchteDatenFehler, NetzGesperrtFehler

ENV_NAME = "." + "env"  # nie als Literal im Klartext verwenden
_ECHT_HOME = pathlib.Path.home()  # beim Einsammeln; im Test zeigt HOME nach tmp_path (TASK-036)


def _echt_data() -> pathlib.Path:
    return _ECHT_HOME / ".local" / "share" / "jarvis"


def _echt_config() -> pathlib.Path:
    return _ECHT_HOME / ".config" / "jarvis"


# --- Fehlerklassen -------------------------------------------------------


def test_fehlerklassen_sind_runtimeerror():
    assert issubclass(EchteDatenFehler, RuntimeError)
    assert issubclass(NetzGesperrtFehler, RuntimeError)


# --- XDG-Verzeichnisse (TASK-015) -------------------------------------------


@pytest.mark.parametrize("var", ["XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_RUNTIME_DIR"])
def test_xdg_variable_zeigt_in_tmp_path(var, tmp_path):
    wert = pathlib.Path(os.environ[var]).resolve()
    assert wert.is_relative_to(tmp_path.resolve())
    assert wert.is_dir()


def test_xdg_verzeichnisse_sind_nicht_echt():
    for var in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_RUNTIME_DIR"):
        wert = pathlib.Path(os.environ[var]).resolve()
        assert not wert.is_relative_to(_echt_data())
        assert not wert.is_relative_to(_echt_config())


_gesehen: list[str] = []


@pytest.mark.parametrize("lauf", [1, 2])
def test_xdg_variablen_sind_je_test_verschieden(lauf):
    wert = os.environ["XDG_DATA_HOME"]
    assert wert not in _gesehen
    _gesehen.append(wert)


# --- Wächter: echte Daten ----------------------------------------------------


@pytest.mark.parametrize("basis", [_echt_data, _echt_config])
def test_waechter_echter_datenpfad_open_lesen_wirft(basis):
    ziel = basis() / "nicht-vorhanden-leitplanke.txt"
    with pytest.raises(EchteDatenFehler) as ei:
        open(ziel)
    assert "jarvis" in str(ei.value)


@pytest.mark.parametrize("basis", [_echt_data, _echt_config])
def test_waechter_echter_datenpfad_open_schreiben_wirft(basis):
    with pytest.raises(EchteDatenFehler):
        open(basis() / "leitplanke-schreiben.txt", "w")


def test_waechter_echter_datenpfad_unterverzeichnis_wirft():
    with pytest.raises(EchteDatenFehler):
        open(_echt_data() / "a" / "b" / "c.db", "rb")


def test_waechter_echter_datenpfad_io_open_wirft():
    with pytest.raises(EchteDatenFehler):
        io.open(_echt_data() / "x.txt")


def test_waechter_echter_datenpfad_path_open_wirft():
    with pytest.raises(EchteDatenFehler):
        (_echt_config() / "x.toml").open()


def test_waechter_echter_datenpfad_path_read_text_wirft():
    with pytest.raises(EchteDatenFehler):
        (_echt_config() / "x.toml").read_text()


def test_waechter_echter_datenpfad_os_open_wirft():
    with pytest.raises(EchteDatenFehler):
        os.open(str(_echt_data() / "x.bin"), os.O_RDONLY)


def test_waechter_echter_datenpfad_str_pfad_und_umweg_wirft():
    umweg = str(_echt_data() / "sub" / ".." / "x.txt")
    with pytest.raises(EchteDatenFehler):
        open(umweg)


def test_waechter_meldung_ist_verstaendlich():
    with pytest.raises(EchteDatenFehler) as ei:
        open(_echt_data() / "x.txt")
    meldung = str(ei.value)
    assert str(_echt_data()) in meldung or "jarvis" in meldung
    assert len(meldung) > 20


def test_waechter_echter_pfad_wird_nicht_angelegt():
    ziel = _echt_data() / "leitplanke-test-nie-anlegen.txt"
    with pytest.raises(EchteDatenFehler):
        open(ziel, "w")
    assert not ziel.exists()


# --- Wächter: .env -----------------------------------------------------------


def test_waechter_env_in_tmp_path_schreiben_wirft(tmp_path):
    with pytest.raises(EchteDatenFehler):
        open(tmp_path / ENV_NAME, "w")
    assert not (tmp_path / ENV_NAME).exists()


def test_waechter_env_in_tmp_path_lesen_wirft(tmp_path):
    with pytest.raises(EchteDatenFehler):
        open(tmp_path / ENV_NAME)


def test_waechter_env_endung_wirft(tmp_path):
    with pytest.raises(EchteDatenFehler):
        open(tmp_path / ("prod" + ENV_NAME), "w")


def test_waechter_env_path_open_und_io_open_und_os_open_wirft(tmp_path):
    ziel = tmp_path / ENV_NAME
    with pytest.raises(EchteDatenFehler):
        ziel.open("w")
    with pytest.raises(EchteDatenFehler):
        io.open(ziel, "w")
    with pytest.raises(EchteDatenFehler):
        os.open(str(ziel), os.O_WRONLY | os.O_CREAT)
    assert not ziel.exists()


def test_waechter_env_example_ist_erlaubt(tmp_path):
    ziel = tmp_path / (ENV_NAME + ".example")
    ziel.write_text("KEY=\n")
    with open(ziel) as f:
        assert f.read() == "KEY=\n"


def test_waechter_normale_datei_in_tmp_path_ist_erlaubt(tmp_path):
    ziel = tmp_path / "ok.txt"
    ziel.write_text("hallo")
    assert ziel.read_text() == "hallo"
    fd = os.open(str(ziel), os.O_RDONLY)
    os.close(fd)


def test_waechter_xdg_verzeichnis_ist_beschreibbar():
    ziel = pathlib.Path(os.environ["XDG_DATA_HOME"]) / "jarvis" / "x.txt"
    ziel.parent.mkdir(parents=True)
    ziel.write_text("ok")
    assert ziel.read_text() == "ok"


# --- Netzsperre --------------------------------------------------------------


def test_netzsperre_connect_ipv4_wirft():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        with pytest.raises(NetzGesperrtFehler):
            s.connect(("127.0.0.1", 9))


def test_netzsperre_connect_ex_ipv4_wirft():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        with pytest.raises(NetzGesperrtFehler):
            s.connect_ex(("127.0.0.1", 9))


def test_netzsperre_connect_ipv6_wirft():
    try:
        s = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
    except OSError:
        pytest.skip("IPv6 nicht verfügbar")
    with s:
        with pytest.raises(NetzGesperrtFehler):
            s.connect(("::1", 9))


def test_netzsperre_create_connection_wirft():
    with pytest.raises(NetzGesperrtFehler):
        socket.create_connection(("127.0.0.1", 9), timeout=1)


def test_netzsperre_externer_host_wirft():
    with pytest.raises(NetzGesperrtFehler):
        socket.create_connection(("example.com", 80), timeout=1)


def test_netzsperre_meldung_ist_verstaendlich():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        with pytest.raises(NetzGesperrtFehler) as ei:
            s.connect(("127.0.0.1", 9))
    assert len(str(ei.value)) > 20


def test_netzsperre_af_unix_socketpair_ist_erlaubt():
    a, b = socket.socketpair()
    with a, b:
        a.sendall(b"ping")
        assert b.recv(4) == b"ping"


def test_netzsperre_af_unix_connect_ist_erlaubt(tmp_path):
    pfad = str(tmp_path / "s.sock")
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(pfad)
    server.listen(1)
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        client.connect(pfad)
        conn, _ = server.accept()
        conn.close()
    finally:
        client.close()
        server.close()


def _freier_port() -> int:
    # Bind allein ist nicht gesperrt; Port wird sofort wieder freigegeben.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.mark.netz
def test_netz_marker_hebt_sperre_auf_connect():
    port = _freier_port()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(2)
        with pytest.raises(OSError) as ei:
            s.connect(("127.0.0.1", port))
    assert not isinstance(ei.value, NetzGesperrtFehler)


@pytest.mark.netz
def test_netz_marker_hebt_sperre_auf_create_connection():
    port = _freier_port()
    with pytest.raises(OSError) as ei:
        socket.create_connection(("127.0.0.1", port), timeout=2)
    assert not isinstance(ei.value, NetzGesperrtFehler)


@pytest.mark.netz
def test_netz_marker_hebt_sperre_auf_connect_ex():
    port = _freier_port()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(2)
        assert s.connect_ex(("127.0.0.1", port)) != 0


def test_netz_marker_ist_registriert(pytestconfig):
    marker = pytestconfig.getini("markers")
    assert any(m.startswith("netz") for m in marker)


def test_netzsperre_gilt_wieder_nach_marker_test():
    # Sperre darf nicht von einem Marker-Test in den nächsten Test durchsickern.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        with pytest.raises(NetzGesperrtFehler):
            s.connect(("127.0.0.1", 9))
