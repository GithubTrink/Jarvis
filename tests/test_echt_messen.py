"""TASK-066 / SECURITY-2026-12-17-task-066: Schutzmaßnahmen des Startskripts spikes/echt-messen.

Alles in einem temporären Git-Projekt mit Platzhalter-Schlüssel und Stub-Python; der echte Schlüssel und das echte
Modell kommen nie ins Spiel.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest

SKRIPT = Path(__file__).resolve().parent.parent / "spikes" / "echt-messen"
KOSTEN_OK = "KOSTEN_GRENZE_USD = 1.00  # Kommentar\n"
MESSUNG = "print('messung')\n"

pytestmark = pytest.mark.skipif(shutil.which("git") is None or shutil.which("bash") is None, reason="git/bash fehlen")


def _git(wurzel: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(wurzel), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True,
                   capture_output=True)


@pytest.fixture
def projekt(tmp_path: Path):
    """Temporäres Projekt: Skript, Stub-Python (meldet Umgebung ohne den Schlüsselwert), Spike, Schlüsseldatei."""
    (tmp_path / "spikes" / "SPIKE-001").mkdir(parents=True)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "modul.py").write_text("x = 1\n")
    shutil.copy(SKRIPT, tmp_path / "spikes" / "echt-messen")
    (tmp_path / "spikes" / "echt-messen").chmod(0o755)
    (tmp_path / ".venv" / "bin").mkdir(parents=True)
    stub = tmp_path / ".venv" / "bin" / "python"
    stub.write_text(textwrap.dedent("""\
        #!/usr/bin/env bash
        echo "stub args: $*"
        echo "key_gesetzt=${ANTHROPIC_API_KEY:+ja} key_laenge=${#ANTHROPIC_API_KEY}"
        echo "base_url=${ANTHROPIC_BASE_URL:-leer} fremd=${FREMDE_VARIABLE:-leer}"
        """))
    stub.chmod(0o755)
    (tmp_path / "spikes" / "SPIKE-001" / "messung.py").write_text(KOSTEN_OK + MESSUNG)
    # Bewusst keine Schlüsseldatei: Die Testleitplanke verbietet das Öffnen der Datei; getestet werden alle Prüfungen,
    # die VOR dem Lesen des Schlüssels abbrechen (SEC-F-01, SEC-F-02, SEC-F-05, SEC-F-06). Die Übergabe an den
    # Messprozess prüft der erste echte Lauf (TASK-066, Kriterium 4).
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    (tmp_path / ".gitignore").write_text(".venv/\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "start")
    return tmp_path


def lauf(wurzel: Path, *args: str, **umgebung: str) -> subprocess.CompletedProcess:
    env = {"PATH": os.environ["PATH"], "HOME": str(wurzel), **umgebung}
    return subprocess.run(["bash", str(wurzel / "spikes" / "echt-messen"), *args], capture_output=True, text=True,
                          env=env)


def setze_messung(wurzel: Path, text: str, *, committen: bool = True) -> None:
    (wurzel / "spikes" / "SPIKE-001" / "messung.py").write_text(text)
    if committen:
        _git(wurzel, "commit", "-q", "-am", "messung")


def test_probe_laeuft_ohne_schluessel_und_entfernt_geerbte_variablen(projekt):
    r = lauf(projekt, "SPIKE-001", "probe", "--nur", "latenz", ANTHROPIC_API_KEY="soll-entfernt-werden",
             ANTHROPIC_BASE_URL="https://fremd.example")
    assert r.returncode == 0, r.stderr
    assert "key_gesetzt= key_laenge=0" in r.stdout and "base_url=leer" in r.stdout
    assert "soll-entfernt-werden" not in r.stdout + r.stderr
    assert "--nur latenz" in r.stdout


@pytest.mark.parametrize("kennung", ["SPIKE-1", "spike-001", "SPIKE-001/../x", "SPIKE-001;ls"])
def test_ungueltige_spike_id_bricht_ab(projekt, kennung):
    assert lauf(projekt, kennung, "messen").returncode == 2


def test_fehlendes_messskript_bricht_ab(projekt):
    assert lauf(projekt, "SPIKE-002", "messen").returncode == 2


def test_unbekannter_modus_bricht_ab(projekt):
    assert lauf(projekt, "SPIKE-001", "ausfuehren").returncode == 2


def test_uncommittete_aenderung_im_spike_verhindert_messen(projekt):
    setze_messung(projekt, KOSTEN_OK + "print('anders')\n", committen=False)
    r = lauf(projekt, "SPIKE-001", "messen")
    assert r.returncode == 2 and "uncommittete" in r.stderr
    assert lauf(projekt, "SPIKE-001", "probe").returncode == 0  # ohne Schlüssel ist es erlaubt


def test_uncommittete_aenderung_in_src_verhindert_messen(projekt):
    (projekt / "src" / "modul.py").write_text("x = 2\n")
    r = lauf(projekt, "SPIKE-001", "messen")
    assert r.returncode == 2 and "uncommittete" in r.stderr


def test_nicht_versioniertes_messskript_verhindert_messen(projekt):
    (projekt / "spikes" / "SPIKE-003").mkdir()
    (projekt / "spikes" / "SPIKE-003" / "messung.py").write_text(KOSTEN_OK)
    r = lauf(projekt, "SPIKE-003", "messen")
    assert r.returncode == 2 and "nicht versioniert" in r.stderr


@pytest.mark.parametrize("text", [
    "KOSTEN_GRENZE_USD = 1.01\n",
    "KOSTEN_GRENZE_USD = 0\n",
    "KOSTEN_GRENZE_USD = 1.00 + 49\n",
    "KOSTEN_GRENZE_USD = .5e3\n",
    "KOSTEN_GRENZE_USD = 1.0; KOSTEN_GRENZE_USD = 99\n",
    "KOSTEN_GRENZE_USD = 1.0\nKOSTEN_GRENZE_USD = 99\n",
    "KOSTEN_GRENZE_USD = 1.0\n    KOSTEN_GRENZE_USD = 99\n",
    "KOSTEN_GRENZE_USD = 1.0\nKOSTEN_GRENZE_USD += 99\n",
    "KOSTEN_GRENZE_USD: float = 99\n",
    "KOSTEN_GRENZE_USD = 0.5.9\n",
    "KOSTEN_GRENZE_USD = 1.0\nglobals()['KOSTEN_GRENZE_USD'] = 99\n",
    "KOSTEN_GRENZE_USD = 1.0\nk = Kasse(p, pr, l, grenze=99)\n",
    "KOSTEN_GRENZE_USD = 1.0\nsetattr(m, 'KOSTEN_GRENZE_USD', 99)\n",
    "print('keine Grenze')\n",
])
def test_kostengrenze_muss_streng_und_einmalig_sein(projekt, text):
    setze_messung(projekt, text + MESSUNG)
    r = lauf(projekt, "SPIKE-001", "messen")
    assert r.returncode == 2, text
    assert "KOSTEN_GRENZE_USD" in r.stderr or "Grenzwert" in r.stderr, r.stderr  # aus dem richtigen Grund


def test_fehlende_schluesseldatei_bricht_ab(projekt):
    r = lauf(projekt, "SPIKE-001", "messen")
    assert r.returncode == 2 and "Schlüsseldatei" in r.stderr  # alle Vorprüfungen bestanden, Schlüssel fehlt


def test_skript_ist_im_repository_ausfuehrbar():
    modus = subprocess.run(["git", "-C", str(SKRIPT.parent), "ls-files", "-s", "echt-messen"], capture_output=True,
                           text=True).stdout.split()
    assert modus and modus[0] == "100755"


# ── Runde 2 des Security-Audits: SEC-F-07 (Shell-Umgebung), SEC-F-08 (Prüfung gegen HEAD), SEC-F-09 ──────────


def test_fremdes_git_im_path_wird_nicht_benutzt(projekt, tmp_path_factory):
    fremd = tmp_path_factory.mktemp("fremdbin")
    marke = fremd / "aufgerufen"
    git = fremd / "git"
    git.write_text(f"#!/bin/sh\ntouch {marke}\nexit 0\n")
    git.chmod(0o755)
    r = lauf(projekt, "SPIKE-001", "messen", PATH=f"{fremd}:{os.environ['PATH']}")
    assert not marke.exists(), "das Skript hat das fremde git aufgerufen"
    assert r.returncode == 2 and "Schlüsseldatei" in r.stderr  # reguläre Vorprüfungen liefen mit dem echten git


def test_bash_env_verhindert_messen(projekt, tmp_path_factory):
    datei = tmp_path_factory.mktemp("be") / "prolog.sh"
    datei.write_text("true\n")
    r = lauf(projekt, "SPIKE-001", "messen", BASH_ENV=str(datei))
    assert r.returncode == 2 and "BASH_ENV" in r.stderr


def test_exportierte_funktion_verhindert_messen(projekt):
    r = lauf(projekt, "SPIKE-001", "messen", **{"BASH_FUNC_git%%": "() { return 0; }"})
    assert r.returncode == 2 and "Funktionen" in r.stderr


def test_assume_unchanged_verbirgt_keine_aenderung(projekt):
    _git(projekt, "update-index", "--assume-unchanged", "spikes/SPIKE-001/messung.py")
    (projekt / "spikes" / "SPIKE-001" / "messung.py").write_text(KOSTEN_OK + "print('untergeschoben')\n")
    r = lauf(projekt, "SPIKE-001", "messen")
    assert r.returncode == 2 and "assume-unchanged" in r.stderr


def test_skip_worktree_verbirgt_keine_aenderung(projekt):
    _git(projekt, "update-index", "--skip-worktree", "src/modul.py")
    (projekt / "src" / "modul.py").write_text("x = 99\n")
    r = lauf(projekt, "SPIKE-001", "messen")
    assert r.returncode == 2 and "skip-worktree" in r.stderr


def test_git_dir_der_umgebung_wird_ignoriert(projekt, tmp_path_factory):
    schatten = tmp_path_factory.mktemp("schatten")
    subprocess.run(["git", "-C", str(schatten), "init", "-q"], check=True)
    (projekt / "src" / "modul.py").write_text("x = 3\n")  # echte Änderung
    r = lauf(projekt, "SPIKE-001", "messen", GIT_DIR=str(schatten / ".git"), GIT_WORK_TREE=str(projekt))
    assert r.returncode == 2 and "uncommittete" in r.stderr


@pytest.mark.parametrize("zeile", [
    "kasse.grenze = 99",
    "k = Kasse(p, pr, l, grenze=99)",
    "def __init__(self, grenze: float = 99): pass",
    "k = Kasse(p, pr, l, **{'grenze': 99})",
])
def test_weitere_grenzwertueberschreibungen_werden_abgewiesen(projekt, zeile):
    _pruefe_zeile(projekt, zeile)


def test_echtes_messskript_besteht_die_grenzwertpruefung(projekt):
    """Das Verbotsmuster darf SPIKE-063/messung.py nicht treffen (sonst käme der erste echte Lauf nie zustande)."""
    echt = (SKRIPT.parent / "SPIKE-063" / "messung.py").read_text(encoding="utf-8")
    setze_messung(projekt, echt)
    r = lauf(projekt, "SPIKE-001", "messen")
    assert "Grenzwert" not in r.stderr and "KOSTEN_GRENZE_USD" not in r.stderr, r.stderr
    assert "Schlüsseldatei" in r.stderr  # kam bis zur Schlüsselphase


def _pruefe_zeile(projekt, zeile):
    setze_messung(projekt, KOSTEN_OK + zeile + "\n" + MESSUNG)
    r = lauf(projekt, "SPIKE-001", "messen")
    assert r.returncode == 2 and "Grenzwert" in r.stderr, zeile
