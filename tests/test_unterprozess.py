"""TASK-017 / SWR-SEC: Minimale Unterprozess-Umgebung (Auflage A-9; ARCH-021)."""

from __future__ import annotations

import json
import os
import sys

import pytest

from jarvis.sec import umgebung as modul
from jarvis.sec.umgebung import ERLAUBT, minimale_umgebung, starte

KEY = "sk-ant" + "-" + "test-" + "X" * 40


def test_erlaubt_enthaelt_grundvariablen():
    assert {"PATH", "HOME", "LANG", "XDG_RUNTIME_DIR"} <= set(ERLAUBT)


def test_minimale_umgebung_nur_erlaubte(monkeypatch):
    monkeypatch.setenv("PATH", "/usr/bin")
    monkeypatch.setenv("FREMD_VARIABLE", "x")
    env = minimale_umgebung()
    assert env["PATH"] == "/usr/bin"
    assert set(env) <= set(ERLAUBT)
    assert "FREMD_VARIABLE" not in env


def test_nicht_gesetzte_erlaubte_fehlen(monkeypatch):
    monkeypatch.delenv("LANG", raising=False)
    assert "LANG" not in minimale_umgebung()


def test_zusatz_wird_ergaenzt():
    env = minimale_umgebung({"JARVIS_MODUS": "test"})
    assert env["JARVIS_MODUS"] == "test"


@pytest.mark.parametrize(
    "name", ["API_KEY", "ANTHROPIC_API_KEY", "my_token", "Client_Secret", "DB_PASSWORD", "mein_passwort"]
)
def test_zusatz_mit_geheimnisname_wird_abgelehnt(name):
    with pytest.raises(ValueError) as info:
        minimale_umgebung({name: "wert-12345678"})
    assert "wert-12345678" not in str(info.value)


def test_starte_reicht_minimale_umgebung_durch(monkeypatch):
    erfasst = {}

    def fake_run(args, **kwargs):
        erfasst["args"] = args
        erfasst["kwargs"] = kwargs
        return "ergebnis"

    monkeypatch.setattr(modul.subprocess, "run", fake_run)
    monkeypatch.setenv("FREMD_VARIABLE", "x")
    assert starte(["echo", "hi"], zusatz_umgebung={"A": "b"}, check=True) == "ergebnis"
    assert erfasst["args"] == ["echo", "hi"]
    assert erfasst["kwargs"]["check"] is True
    assert erfasst["kwargs"]["env"] == minimale_umgebung({"A": "b"})
    assert "FREMD_VARIABLE" not in erfasst["kwargs"]["env"]


def test_starte_lehnt_eigenes_env_ab():
    with pytest.raises(TypeError):
        starte(["echo"], env={"X": "y"})


def test_unterprozess_sieht_keine_geheimnisse(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    monkeypatch.setenv("FREMDE_VARIABLE_TASK017", "fremd")
    ergebnis = starte(
        [sys.executable, "-c", "import os, json; print(json.dumps(dict(os.environ)))"],
        capture_output=True,
        text=True,
        check=True,
    )
    ausgabe = ergebnis.stdout
    sichtbar = json.loads(ausgabe)
    assert "ANTHROPIC_API_KEY" not in ausgabe
    assert KEY not in ausgabe
    assert "FREMDE_VARIABLE_TASK017" not in sichtbar
    assert sichtbar["PATH"] == os.environ["PATH"]


def test_waechter_keine_direkten_prozessstarts_ausserhalb_der_umgebungsmodule():
    """TASK-059 / A-9: Prozesse starten über ``sec/umgebung.py``; neue direkte Aufrufe machen den Test rot.

    Bekannte Ausnahmen (bestehender Stand, kein Geheimnis in der Umgebung relevant): Git-Version in ``app.py``,
    Start der Anzeige ``app.py``, ``pactl``/Aufnahme in ``messung_stt.py``.
    """
    import re
    from pathlib import Path

    wurzel = Path(__file__).parents[1] / "src" / "jarvis"
    erlaubt = {"sec/umgebung.py", "app.py", "messung_stt.py"}
    muster = re.compile(r"subprocess\.(run|Popen|call|check_output|check_call)\(|os\.(system|popen|exec\w*|spawn\w*)\(")
    funde = sorted(
        str(p.relative_to(wurzel)) for p in wurzel.rglob("*.py")
        if str(p.relative_to(wurzel)) not in erlaubt and muster.search(p.read_text(encoding="utf-8")))
    assert funde == [], f"direkte Prozessstarts außerhalb von sec/umgebung.py: {funde}"


def test_waechter_erkennt_einen_direkten_prozessstart(tmp_path):
    import re
    muster = re.compile(r"subprocess\.(run|Popen|call|check_output|check_call)\(")
    assert muster.search("import subprocess\nsubprocess.run(['ls'])")
