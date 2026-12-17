"""TASK-017 / SWR-SEC: Geheimnisquelle und Schlüsseldatei-Prüfung (Auflage A-5; ARCH-024)."""

from __future__ import annotations

import builtins
import os

import pytest

from jarvis.sec.geheimnisse import GeheimnisFehlt, UmgebungsQuelle, pruefe_schluesseldatei
from jarvis.sec.schwaerzung import MARKE, Schwaerzer

KEY = "sk-ant" + "-" + "test-" + "X" * 40


def test_geheimnis_fehlt_ist_keyerror_und_nennt_nur_namen():
    fehler = GeheimnisFehlt("MEIN_NAME")
    assert isinstance(fehler, KeyError)
    assert "MEIN_NAME" in str(fehler)


def test_hole_liefert_wert_und_entfernt_aus_umgebung():
    umgebung = {"ANTHROPIC_API_KEY": KEY, "ANDERE": "bleibt"}
    quelle = UmgebungsQuelle(Schwaerzer(), umgebung=umgebung)
    assert quelle.hole("ANTHROPIC_API_KEY") == KEY
    assert "ANTHROPIC_API_KEY" not in umgebung
    assert umgebung["ANDERE"] == "bleibt"


def test_wert_wird_beim_schwaerzer_registriert():
    schwaerzer = Schwaerzer()
    UmgebungsQuelle(schwaerzer, umgebung={"ANTHROPIC_API_KEY": "geheimer-wert-1234"})
    assert schwaerzer.schwaerze("x geheimer-wert-1234 y") == f"x {MARKE} y"


def test_standard_ist_os_environ(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    quelle = UmgebungsQuelle(Schwaerzer())
    assert "ANTHROPIC_API_KEY" not in os.environ
    assert quelle.hole("ANTHROPIC_API_KEY") == KEY


def test_eigene_namen():
    umgebung = {"MEIN_TOKEN": "token-wert-12345"}
    quelle = UmgebungsQuelle(Schwaerzer(), namen=("MEIN_TOKEN",), umgebung=umgebung)
    assert quelle.hole("MEIN_TOKEN") == "token-wert-12345"
    assert "MEIN_TOKEN" not in umgebung


def test_unbekannter_name_wirft():
    quelle = UmgebungsQuelle(Schwaerzer(), umgebung={"ANTHROPIC_API_KEY": KEY})
    with pytest.raises(GeheimnisFehlt) as info:
        quelle.hole("NICHT_DA")
    assert "NICHT_DA" in str(info.value)
    assert KEY not in str(info.value)


def test_fehlende_variable_wirft():
    quelle = UmgebungsQuelle(Schwaerzer(), umgebung={})
    with pytest.raises(GeheimnisFehlt):
        quelle.hole("ANTHROPIC_API_KEY")


def _datei(tmp_path, modus):
    pfad = tmp_path / "schluessel.datei"
    pfad.write_text("INHALT-NICHT-AUSGEBEN")
    pfad.chmod(modus)
    return pfad


def test_rechte_0600_keine_warnung(tmp_path):
    assert pruefe_schluesseldatei(_datei(tmp_path, 0o600)) == []


def test_rechte_0644_warnt_mit_0600(tmp_path):
    warnungen = pruefe_schluesseldatei(_datei(tmp_path, 0o644))
    assert len(warnungen) == 1
    assert "0600" in warnungen[0]
    assert "INHALT" not in warnungen[0]


def test_modus_0777_warnt_vor_dateisystem(tmp_path):
    warnungen = pruefe_schluesseldatei(_datei(tmp_path, 0o777))
    assert warnungen
    assert any("Dateisystem" in w for w in warnungen)
    assert all("INHALT" not in w for w in warnungen)


def test_datei_fehlt(tmp_path):
    warnungen = pruefe_schluesseldatei(tmp_path / "gibtsnicht.datei")
    assert len(warnungen) == 1
    assert "fehlt" in warnungen[0]


def test_pruefung_oeffnet_datei_nicht(tmp_path, monkeypatch):
    pfad = _datei(tmp_path, 0o600)

    def verboten(*args, **kwargs):
        raise AssertionError("open() darf nicht aufgerufen werden")

    monkeypatch.setattr(builtins, "open", verboten)
    assert pruefe_schluesseldatei(pfad) == []
