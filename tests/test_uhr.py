"""Tests für jarvis.core.uhr (TASK-016, ARCH-028, SWR-CORE-019)."""

from __future__ import annotations

import threading
from datetime import UTC, date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from jarvis.core import uhr as uhr_modul
from jarvis.core.uhr import EchtzeitUhr, SimulierteUhr

ZONE = timezone(timedelta(hours=1))


def uhr(*args) -> SimulierteUhr:
    return SimulierteUhr(datetime(*args, tzinfo=ZONE))


def test_swr_core_019_jetzt_und_schlafen_rueckt_zeit_vor():
    u = uhr(2026, 12, 10, 12, 0, 0)
    assert u.jetzt() == datetime(2026, 12, 10, 12, 0, 0, tzinfo=ZONE)
    u.schlafen(90)
    assert u.jetzt() == datetime(2026, 12, 10, 12, 1, 30, tzinfo=ZONE)
    u.vorspulen(timedelta(hours=1))
    u.vorspulen(30.0)
    assert u.jetzt() == datetime(2026, 12, 10, 13, 2, 0, tzinfo=ZONE)


def test_swr_core_019_zeitgeber_feuert_genau_einmal():
    u = uhr(2026, 12, 10, 12, 0, 0)
    aufrufe = []
    u.zeitgeber(60, lambda: aufrufe.append(u.jetzt()))
    u.schlafen(59)
    assert aufrufe == []
    u.schlafen(1)
    assert len(aufrufe) == 1
    u.schlafen(600)
    assert len(aufrufe) == 1


def test_swr_core_019_zeitgeber_abbrechen_verhindert_ruckruf():
    u = uhr(2026, 12, 10, 12, 0, 0)
    aufrufe = []
    z = u.zeitgeber(60, lambda: aufrufe.append(1))
    z.abbrechen()
    u.schlafen(120)
    assert aufrufe == []


def test_swr_core_019_zeitgeber_neu_starten_setzt_frist_ab_jetzt():
    u = uhr(2026, 12, 10, 12, 0, 0)
    aufrufe = []
    z = u.zeitgeber(600, lambda: aufrufe.append(1))
    u.schlafen(500)
    z.neu_starten()
    u.schlafen(500)  # 1000 s seit Start, aber nur 500 s seit Neustart
    assert aufrufe == []
    u.schlafen(100)
    assert aufrufe == [1]


def test_swr_core_019_pausenereignis_feuert_nach_600_s_ohne_neustart():
    u = uhr(2026, 12, 10, 12, 0, 0)
    aufrufe = []
    u.zeitgeber(600, lambda: aufrufe.append(u.jetzt()))
    u.vorspulen(600)
    assert aufrufe == [datetime(2026, 12, 10, 12, 10, 0, tzinfo=ZONE)]


def test_swr_core_019_tageswechsel_bei_mitternacht():
    u = uhr(2026, 12, 10, 23, 59, 0)
    tage = []
    u.bei_tageswechsel(tage.append)
    u.schlafen(30)
    assert tage == []
    u.schlafen(60)
    assert tage == [date(2026, 12, 11)]


def test_swr_core_019_tageswechsel_ueber_mehrere_tage_einmal_je_tag_in_reihenfolge():
    u = uhr(2026, 12, 10, 12, 0, 0)
    tage = []
    u.bei_tageswechsel(tage.append)
    u.vorspulen(timedelta(days=4, hours=1))
    assert tage == [date(2026, 12, 11), date(2026, 12, 12), date(2026, 12, 13), date(2026, 12, 14)]


def test_swr_core_019_stichtag_11_loest_einmal_je_monat_aus():
    u = uhr(2026, 12, 10, 23, 59, 0)
    stichtage = []
    u.bei_stichtag(11, stichtage.append)
    u.vorspulen(120)  # 11.12. 00:01
    assert stichtage == [date(2026, 12, 11)]
    u.vorspulen(timedelta(days=30))  # bis 10.01. -> kein weiterer
    assert u.jetzt().date() == date(2027, 1, 10)
    assert stichtage == [date(2026, 12, 11)]
    u.vorspulen(timedelta(days=1))  # 11.01.
    assert stichtage == [date(2026, 12, 11), date(2027, 1, 11)]


def test_swr_core_019_ereignisse_beim_vorspulen_in_zeitlicher_reihenfolge():
    u = uhr(2026, 12, 10, 23, 0, 0)
    reihenfolge = []
    u.zeitgeber(7200, lambda: reihenfolge.append("zeitgeber"))  # 01:00
    u.bei_tageswechsel(lambda d: reihenfolge.append("tag"))  # 00:00
    u.zeitgeber(1800, lambda: reihenfolge.append("frueh"))  # 23:30
    u.vorspulen(timedelta(hours=5))
    assert reihenfolge == ["frueh", "tag", "zeitgeber"]


def test_swr_core_019_schlafen_ohne_faellige_ereignisse_ruft_nichts():
    u = uhr(2026, 12, 10, 12, 0, 0)
    aufrufe = []
    u.bei_tageswechsel(aufrufe.append)
    u.bei_stichtag(11, aufrufe.append)
    u.schlafen(3600)
    assert aufrufe == []


def test_swr_core_019_echtzeituhr_liefert_zeitzonenbehaftete_aktuelle_zeit():
    u = EchtzeitUhr()
    a = u.jetzt()
    assert a.tzinfo is not None and a.utcoffset() is not None
    assert abs((datetime.now(UTC) - a).total_seconds()) < 5
    u.schlafen(0.01)
    assert u.jetzt() >= a


def test_swr_core_019_echtzeituhr_zeitgeber_abbrechen():
    u = EchtzeitUhr()
    aufrufe = []
    z = u.zeitgeber(0.05, lambda: aufrufe.append(1))
    z.abbrechen()
    u.schlafen(0.15)
    assert aufrufe == []


# --- Fehlerfälle und Echtzeituhr (Abdeckung uhr.py) -----------------------------------------------


def test_swr_core_019_simulierte_uhr_ohne_zeitzone_wirft_valueerror():
    with pytest.raises(ValueError):
        SimulierteUhr(datetime(2026, 12, 10, 12, 0, 0))


def test_swr_core_019_stichtag_ausserhalb_1_bis_28_wirft_valueerror():
    u = uhr(2026, 12, 10, 12, 0, 0)
    for tag in (0, 29):
        with pytest.raises(ValueError):
            u.bei_stichtag(tag, lambda d: None)
    with pytest.raises(ValueError):
        EchtzeitUhr().bei_stichtag(0, lambda d: None)


def test_swr_core_019_echtzeituhr_zeitgeber_feuert():
    ereignis = threading.Event()
    EchtzeitUhr().zeitgeber(0.01, ereignis.set)
    assert ereignis.wait(2)


def test_swr_core_019_echtzeituhr_zeitgeber_neu_starten():
    ereignis = threading.Event()
    z = EchtzeitUhr().zeitgeber(0.05, ereignis.set)
    z.neu_starten()
    assert ereignis.wait(2)
    z.abbrechen()


def test_swr_core_019_echtzeituhr_mitternacht_loest_tageswechsel_und_stichtag_aus(monkeypatch):
    u = EchtzeitUhr()
    tage, stichtage = [], []
    u.bei_tageswechsel(tage.append)
    erster = u._mitternacht
    try:
        assert erster is not None
        u.bei_stichtag(11, stichtage.append)
        assert u._mitternacht is erster  # kein zweiter Zeitgeber
        elfter = datetime(2026, 12, 11, 0, 0, 1).astimezone()
        monkeypatch.setattr(u, "jetzt", lambda: elfter)
        u._mitternacht_erreicht()
        assert tage == [date(2026, 12, 11)]
        assert stichtage == [date(2026, 12, 11)]
    finally:
        erster.abbrechen()
        if u._mitternacht is not None:
            u._mitternacht.abbrechen()


# --- TASK-048: Zeitumstellung, Fehler in Rückrufen, verpasste Tage -----------------------------------

BERLIN = ZoneInfo("Europe/Berlin")


class _FakeZeitgeber:
    gestartet: list = []

    def __init__(self, nach, rueckruf):
        self.nach = nach
        self.rueckruf = rueckruf
        _FakeZeitgeber.gestartet.append(self)

    def abbrechen(self):
        pass

    def neu_starten(self):
        pass


@pytest.fixture
def fake_zeitgeber(monkeypatch):
    _FakeZeitgeber.gestartet = []
    monkeypatch.setattr(uhr_modul, "_EchtZeitgeber", _FakeZeitgeber)
    return _FakeZeitgeber.gestartet


def _echtuhr(monkeypatch, zone, jetzt):
    u = EchtzeitUhr(zone=zone)
    zeit = {"jetzt": jetzt}
    monkeypatch.setattr(u, "jetzt", lambda: zeit["jetzt"])
    return u, zeit


def test_task_048_winterzeit_meldet_genau_einen_tageswechsel(monkeypatch, fake_zeitgeber):
    # Sonntag 2026-10-25: 03:00 CEST -> 02:00 CET; der Tag hat 25 Stunden.
    u, zeit = _echtuhr(monkeypatch, BERLIN, datetime(2026, 10, 25, 1, 0, tzinfo=BERLIN))
    tage = []
    u.bei_tageswechsel(tage.append)
    # 01:00 CEST bis 00:00 CET sind 24 Stunden (nicht 23 wie bei naiver Wanduhr-Differenz)
    assert fake_zeitgeber[-1].nach == pytest.approx(24 * 3600)
    zeit["jetzt"] = datetime(2026, 10, 26, 0, 0, tzinfo=BERLIN)
    fake_zeitgeber[-1].rueckruf()
    assert tage == [date(2026, 10, 26)]
    # nächste Mitternacht ist 24 Stunden später; ein zu früher/doppelter Auslöser meldet nichts
    assert fake_zeitgeber[-1].nach == pytest.approx(24 * 3600)
    fake_zeitgeber[-1].rueckruf()
    assert tage == [date(2026, 10, 26)]


def test_task_048_ausnahme_im_rueckruf_stoppt_tageswechsel_nicht(monkeypatch, fake_zeitgeber, caplog):
    u, zeit = _echtuhr(monkeypatch, BERLIN, datetime(2026, 12, 10, 12, 0, tzinfo=BERLIN))
    tage, stichtage = [], []

    def kaputt(tag):
        raise RuntimeError("Rückruf kaputt")

    u.bei_tageswechsel(kaputt)
    u.bei_tageswechsel(tage.append)
    u.bei_stichtag(11, kaputt)
    u.bei_stichtag(11, stichtage.append)
    zeit["jetzt"] = datetime(2026, 12, 11, 0, 0, tzinfo=BERLIN)
    with caplog.at_level("ERROR", logger="jarvis.uhr"):
        fake_zeitgeber[-1].rueckruf()
    assert tage == [date(2026, 12, 11)] and stichtage == [date(2026, 12, 11)]
    assert "Rückruf kaputt" in caplog.text
    # die nächste Planung läuft weiter und der nächste Tag wird gemeldet
    zeit["jetzt"] = datetime(2026, 12, 12, 0, 0, tzinfo=BERLIN)
    fake_zeitgeber[-1].rueckruf()
    assert tage == [date(2026, 12, 11), date(2026, 12, 12)]


def test_task_048_sprung_ueber_den_elften_meldet_stichtag_genau_einmal(monkeypatch, fake_zeitgeber):
    u, zeit = _echtuhr(monkeypatch, BERLIN, datetime(2026, 12, 10, 22, 0, tzinfo=BERLIN))
    tage, stichtage = [], []
    u.bei_tageswechsel(tage.append)
    u.bei_stichtag(11, stichtage.append)
    # Ruhezustand: Timer feuert erst am 12. um 08:00
    zeit["jetzt"] = datetime(2026, 12, 12, 8, 0, tzinfo=BERLIN)
    fake_zeitgeber[-1].rueckruf()
    assert stichtage == [date(2026, 12, 11)]
    assert tage == [date(2026, 12, 11), date(2026, 12, 12)]
    fake_zeitgeber[-1].rueckruf()
    assert stichtage == [date(2026, 12, 11)]
    assert tage == [date(2026, 12, 11), date(2026, 12, 12)]
