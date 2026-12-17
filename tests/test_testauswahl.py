"""TASK-069: Testauswahl für den schnellen Lauf von ci/local (ci/tools/testauswahl.py)."""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import pytest

SKRIPT = Path(__file__).resolve().parent.parent / "ci" / "tools" / "testauswahl.py"
_spec = importlib.util.spec_from_file_location("testauswahl", SKRIPT)
testauswahl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(testauswahl)


@pytest.fixture
def baum(tmp_path: Path) -> Path:
    """Kleines Projekt: kern → modell → port; tests importieren verschieden tief."""
    src = tmp_path / "src" / "jarvis"
    for paket in ("", "kern", "modell"):
        (src / paket).mkdir(parents=True, exist_ok=True)
        (src / paket / "__init__.py").write_text("")
    (src / "modell" / "port.py").write_text("X = 1\n")
    (src / "modell" / "gateway.py").write_text("from .port import X\n")
    (src / "kern" / "dialog.py").write_text("from jarvis.modell import gateway\n")
    (src / "kern" / "uhr.py").write_text("import time\n")
    t = tmp_path / "tests"
    t.mkdir()
    (t / "test_port.py").write_text("from jarvis.modell.port import X\n")
    (t / "test_dialog.py").write_text("from jarvis.kern.dialog import Dialog\n")
    (t / "test_uhr.py").write_text("from jarvis.kern import uhr\n")
    (t / "test_skript.py").write_text("SKRIPT = 'spikes/werkzeug'\n")
    (t / "conftest.py").write_text("")
    return tmp_path


def sel(baum: Path, *geaendert: str) -> set[str]:
    erg = testauswahl.waehle(baum, list(geaendert))
    return set(erg.split()) if erg not in ("ALLE", "KEINE") else {erg}


def test_aenderung_waehlt_direkte_und_transitive_nutzer(baum):
    # port.py wird von gateway und dialog (transitiv) genutzt
    assert sel(baum, "src/jarvis/modell/port.py") == {"tests/test_port.py", "tests/test_dialog.py"}


def test_aenderung_am_blattmodul_waehlt_nur_dessen_tests(baum):
    assert sel(baum, "src/jarvis/kern/uhr.py") == {"tests/test_uhr.py"}


def test_relativer_import_wird_aufgeloest(baum):
    assert "tests/test_dialog.py" in sel(baum, "src/jarvis/modell/port.py")  # gateway nutzt „from .port import“


def test_geaenderter_test_wird_allein_gewaehlt(baum):
    assert sel(baum, "tests/test_uhr.py") == {"tests/test_uhr.py"}


@pytest.mark.parametrize("datei", ["pyproject.toml", "tests/conftest.py", "tests/fixtures/x.yaml",
                                   "ci/local", ".githooks/pre-commit", "docs/schemas/a.json",
                                   "src/jarvis/config/default/a.yaml"])
def test_globale_dateien_loesen_alle_aus(baum, datei):
    assert sel(baum, datei) == {"ALLE"}


def test_keine_aenderung_ist_alle(baum):
    assert sel(baum) == {"ALLE"}


def test_doku_und_tickets_loesen_keine_tests_aus(baum):
    assert sel(baum, "docs/architecture.md", "tickets/TASK-001.md", "PROJECT_CONTEXT.md") == {"KEINE"}


def test_skript_waehlt_tests_die_es_nennen(baum):
    assert sel(baum, "spikes/werkzeug") == {"tests/test_skript.py"}


def test_unbekannte_datei_ohne_test_ist_keine(baum):
    assert sel(baum, "spikes/nirgends") == {"KEINE"}


def test_gemischte_aenderung_vereint_auswahl(baum):
    assert sel(baum, "src/jarvis/kern/uhr.py", "tests/test_port.py") == {"tests/test_uhr.py", "tests/test_port.py"}


def test_geloeschter_test_wird_nicht_gewaehlt(baum):
    assert sel(baum, "tests/test_weg.py") == {"KEINE"}


def test_syntaxfehler_in_test_waehlt_ihn_konservativ(baum):
    (baum / "tests" / "test_kaputt.py").write_text("def (:\n")
    assert "tests/test_kaputt.py" in sel(baum, "src/jarvis/kern/uhr.py")


def test_wirkliches_projekt_liefert_gueltige_auswahl():
    ausgabe = testauswahl.waehle(testauswahl.WURZEL, ["src/jarvis/core/antwortmodus.py"])
    assert ausgabe not in ("ALLE", "KEINE")
    assert "tests/test_antwortmodus.py" in ausgabe.split()
    for pfad in ausgabe.split():
        assert (testauswahl.WURZEL / pfad).is_file()


def test_geaendert_liest_git(tmp_path):
    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                       capture_output=True)

    git("init", "-q")
    (tmp_path / "a.txt").write_text("1")
    git("add", "-A")
    git("commit", "-q", "-m", "x")
    (tmp_path / "a.txt").write_text("2")
    (tmp_path / "neu.txt").write_text("n")
    assert testauswahl._geaendert(tmp_path) == ["a.txt", "neu.txt"]
