"""Kostenbuch über Starts hinweg; keine Standard-Kostengrenze."""

from __future__ import annotations

from datetime import date

from jarvis.app import lese_optionen
from jarvis.model.kostenbuch import Kostenbuch, abrechnungsmonat
from jarvis.model.laufkosten import Laufkosten
from jarvis.model.port import Abbruchsignal
from tests.test_app import KONF, _anfrage, _fake_adapter


def test_summen_ueberleben_den_neustart(tmp_path):
    datei = tmp_path / "kosten.json"
    Kostenbuch(datei).buche(date(2026, 12, 18), 0.25)
    neu = Kostenbuch(datei)
    neu.buche(date(2026, 12, 18), 0.5)
    assert neu.heute(date(2026, 12, 18)) == 0.75 and neu.monat(date(2026, 12, 20)) == 0.75
    assert neu.heute(date(2026, 12, 19)) == 0.0
    assert Kostenbuch(datei).heute(date(2026, 12, 18)) == 0.75


def test_abrechnungsmonat_beginnt_am_stichtag():
    assert abrechnungsmonat(date(2026, 12, 11)) == "2026-12"
    assert abrechnungsmonat(date(2026, 12, 10)) == "2026-11"
    assert abrechnungsmonat(date(2027, 1, 5)) == "2026-12"


def test_kaputtes_buch_beginnt_bei_null(tmp_path):
    datei = tmp_path / "kosten.json"
    datei.write_text("kein json")
    assert Kostenbuch(datei).monat(date(2026, 12, 18)) == 0.0


def test_ohne_grenze_wird_nie_gesperrt_und_das_buch_bekommt_jede_buchung():
    gebucht: list[float] = []
    k = Laufkosten(_fake_adapter(1_000_000, 0), KONF.preise, None, buch=gebucht.append)
    list(k.sende(_anfrage(), Abbruchsignal()))
    assert not k.erreicht and len(gebucht) == 1 and gebucht[0] > 0


def test_keine_standardgrenze():
    assert lese_optionen([]).kosten_max is None
    assert lese_optionen(["--kosten-max", "5"]).kosten_max == 5.0
