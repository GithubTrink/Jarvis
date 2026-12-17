"""Gehärtete Test-Leitplanken (TASK-036): Audit-Hook für SQLite und Dateisystemoperationen.

Traceability: TASK-036 (Kritiker F-01/F-02, Security M-1, M-2, N-1, N-2, N-4).
Kein Test berührt echte Daten: Ziele unter dem echten Datenpfad liegen in einem nie vorhandenen
Unterordner (ohne Wächter scheitert der Aufruf mit FileNotFoundError, legt also nichts an).
Symlink-Tests biegen die echten Pfade auf ein gefälschtes Ziel in tmp_path um.
"""

from __future__ import annotations

import os
import pathlib
import shutil
import sqlite3

import pytest

from tests import leitplanken
from tests.leitplanken import EchteDatenFehler

ENV_NAME = "." + "env"  # nie als Literal im Klartext verwenden
_ECHT_HOME = pathlib.Path.home()  # beim Einsammeln, vor der HOME-Umlenkung je Test
_NIE = "nie-vorhanden-leitplanke-036"


def _echt_data() -> pathlib.Path:
    return _ECHT_HOME / ".local" / "share" / "jarvis"


def _echt_config() -> pathlib.Path:
    return _ECHT_HOME / ".config" / "jarvis"


# Schutz schon beim Einsammeln (Hook in pytest_configure): dieser Versuch läuft beim Import des Moduls.
try:
    open(_echt_data() / _NIE / "x.txt")  # noqa: SIM115
    _beim_einsammeln: BaseException | None = None
except BaseException as fehler:  # noqa: BLE001 – Ergebnis wird im Test geprüft
    _beim_einsammeln = fehler


def test_schutz_schon_beim_einsammeln():
    assert isinstance(_beim_einsammeln, EchteDatenFehler)


# --- AK1: sqlite3.connect -------------------------------------------------------


@pytest.mark.parametrize("basis", [_echt_data, _echt_config])
def test_sqlite_connect_echter_datenpfad_wirft(basis):
    with pytest.raises(EchteDatenFehler):
        sqlite3.connect(basis() / _NIE / "gedaechtnis.db")


def test_sqlite_connect_echter_datenpfad_als_str_und_uri_wirft():
    ziel = _echt_data() / _NIE / "verlauf.db"
    with pytest.raises(EchteDatenFehler):
        sqlite3.connect(str(ziel))
    with pytest.raises(EchteDatenFehler):
        sqlite3.connect(f"file:{ziel}?mode=ro", uri=True)


def test_sqlite_connect_in_tmp_path_und_speicher_erlaubt(tmp_path):
    with sqlite3.connect(tmp_path / "ok.db") as db:
        db.execute("create table t (x)")
    sqlite3.connect(":memory:").close()


# --- AK2: os.remove, os.rename, Path.mkdir, os.listdir (+ rmdir, rmtree) ---------


def test_os_remove_echter_datenpfad_wirft():
    with pytest.raises(EchteDatenFehler):
        os.remove(_echt_data() / _NIE / "x.txt")
    with pytest.raises(EchteDatenFehler):
        (_echt_config() / _NIE / "x.yaml").unlink()


def test_os_rename_ziel_im_echten_datenpfad_wirft(tmp_path):
    quelle = tmp_path / "a.txt"
    quelle.write_text("a")
    with pytest.raises(EchteDatenFehler):
        os.rename(quelle, _echt_data() / _NIE / "a.txt")
    assert quelle.exists()


def test_os_rename_quelle_im_echten_datenpfad_wirft(tmp_path):
    with pytest.raises(EchteDatenFehler):
        os.rename(_echt_data() / _NIE / "a.txt", tmp_path / "a.txt")
    with pytest.raises(EchteDatenFehler):
        os.replace(_echt_config() / _NIE / "a.txt", tmp_path / "a.txt")


def test_path_mkdir_echter_datenpfad_wirft():
    with pytest.raises(EchteDatenFehler):
        (_echt_data() / _NIE / "neu").mkdir()
    with pytest.raises(EchteDatenFehler):
        os.mkdir(_echt_config() / _NIE / "neu")


def test_os_listdir_echter_datenpfad_wirft():
    with pytest.raises(EchteDatenFehler):
        os.listdir(_echt_data() / _NIE)
    with pytest.raises(EchteDatenFehler):
        list((_echt_config() / _NIE).iterdir())


def test_os_scandir_echter_datenpfad_wirft():
    with pytest.raises(EchteDatenFehler):
        os.scandir(_echt_data() / _NIE)


def test_rmdir_und_rmtree_echter_datenpfad_wirft():
    with pytest.raises(EchteDatenFehler):
        os.rmdir(_echt_data() / _NIE)
    with pytest.raises(EchteDatenFehler):
        shutil.rmtree(_echt_data() / _NIE)


def test_dateisystemoperationen_in_tmp_path_erlaubt(tmp_path):
    verz = tmp_path / "a" / "b"
    verz.mkdir(parents=True)
    (verz / "x.txt").write_text("x")
    os.rename(verz / "x.txt", verz / "y.txt")
    assert os.listdir(verz) == ["y.txt"]
    os.remove(verz / "y.txt")
    os.rmdir(verz)
    shutil.rmtree(tmp_path / "a")


# --- AK3: Symlinks (gefälschtes Ziel in tmp_path) ---------------------------------


@pytest.fixture
def falsches_echtes_verzeichnis(tmp_path, monkeypatch) -> pathlib.Path:
    """Biegt die festgehaltenen echten Pfade auf ein Verzeichnis in tmp_path um."""
    falsch = tmp_path / "falsches-heim" / ".local" / "share" / "jarvis"
    falsch.mkdir(parents=True)
    monkeypatch.setattr(leitplanken, "ECHTE_PFADE", leitplanken.pfade_festhalten([falsch]))
    return falsch


def test_symlink_in_tmp_path_auf_echtes_verzeichnis_wirft(tmp_path, falsches_echtes_verzeichnis):
    verweis = tmp_path / "harmlos"
    verweis.symlink_to(falsches_echtes_verzeichnis, target_is_directory=True)
    with pytest.raises(EchteDatenFehler):
        open(verweis / "x.txt", "w")  # noqa: SIM115
    with pytest.raises(EchteDatenFehler):
        sqlite3.connect(verweis / "x.db")
    with pytest.raises(EchteDatenFehler):
        os.listdir(verweis)
    assert not (falsches_echtes_verzeichnis / "x.txt").exists()
    assert not (falsches_echtes_verzeichnis / "x.db").exists()


def test_verlinktes_echtes_verzeichnis_wird_erkannt(tmp_path, monkeypatch):
    # Das "echte" Datenverzeichnis ist selbst ein Symlink auf einen anderen Ort (z. B. andere Platte).
    anderswo = tmp_path / "andere-platte" / "jarvis"
    anderswo.mkdir(parents=True)
    echt = tmp_path / "falsches-heim" / ".local" / "share" / "jarvis"
    echt.parent.mkdir(parents=True)
    echt.symlink_to(anderswo, target_is_directory=True)
    monkeypatch.setattr(leitplanken, "ECHTE_PFADE", leitplanken.pfade_festhalten([echt]))
    with pytest.raises(EchteDatenFehler):
        open(anderswo / "x.txt", "w")  # noqa: SIM115
    with pytest.raises(EchteDatenFehler):
        open(echt / "x.txt", "w")  # noqa: SIM115
    assert not (anderswo / "x.txt").exists()


def test_symlink_auf_env_datei_wirft(tmp_path):
    verweis = tmp_path / "harmlos.txt"
    verweis.symlink_to(tmp_path / ENV_NAME)
    with pytest.raises(EchteDatenFehler):
        open(verweis, "w")  # noqa: SIM115
    assert not (tmp_path / ENV_NAME).exists()


def test_echte_pfade_beim_import_festgehalten():
    # HOME zeigt im Test nach tmp_path, die festgehaltenen Pfade bleiben die echten.
    assert pathlib.Path(os.path.realpath(_echt_data())) in leitplanken.ECHTE_PFADE
    assert pathlib.Path(os.path.abspath(_echt_config())) in leitplanken.ECHTE_PFADE
    with pytest.raises(EchteDatenFehler):
        open(_echt_data() / _NIE / "x.txt")  # noqa: SIM115


# --- AK4: .env-Varianten ------------------------------------------------------------


@pytest.mark.parametrize("name", [ENV_NAME + ".local", ENV_NAME.upper(), ENV_NAME + ".Production",
                                  "Prod" + ENV_NAME.upper()])
def test_env_varianten_werfen(tmp_path, name):
    ziel = tmp_path / name
    with pytest.raises(EchteDatenFehler):
        open(ziel, "w")  # noqa: SIM115
    with pytest.raises(EchteDatenFehler):
        os.open(str(ziel), os.O_WRONLY | os.O_CREAT)
    assert not ziel.exists()


@pytest.mark.parametrize("name", [ENV_NAME + ".example", (ENV_NAME + ".example").upper()])
def test_env_example_bleibt_erlaubt(tmp_path, name):
    ziel = tmp_path / name
    ziel.write_text("KEY=\n")
    assert ziel.read_text() == "KEY=\n"


def test_env_variante_auch_bei_umbenennen_und_sqlite(tmp_path):
    quelle = tmp_path / "a.txt"
    quelle.write_text("a")
    with pytest.raises(EchteDatenFehler):
        os.rename(quelle, tmp_path / (ENV_NAME + ".local"))
    with pytest.raises(EchteDatenFehler):
        sqlite3.connect(tmp_path / ENV_NAME.upper())


# --- AK5: HOME, XDG_STATE_HOME, XDG_CACHE_HOME je Test in tmp_path ----------------------


@pytest.mark.parametrize("var", ["HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"])
def test_variable_zeigt_in_tmp_path(var, tmp_path):
    wert = pathlib.Path(os.environ[var]).resolve()
    assert wert.is_relative_to(tmp_path.resolve())
    assert wert.is_dir()
    assert wert != _ECHT_HOME.resolve()


def test_path_home_zeigt_in_tmp_path(tmp_path):
    assert pathlib.Path.home().resolve().is_relative_to(tmp_path.resolve())
    assert pathlib.Path(os.path.expanduser("~")).resolve().is_relative_to(tmp_path.resolve())
