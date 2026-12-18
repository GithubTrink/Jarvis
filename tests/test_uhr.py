"""Tests für jarvis.core.uhr."""

from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta, timezone

import pytest

from jarvis.core.uhr import EchtzeitUhr
from tests.hilfen import SimulierteUhr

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


def test_swr_core_019_ereignisse_beim_vorspulen_in_zeitlicher_reihenfolge():
    u = uhr(2026, 12, 10, 23, 0, 0)
    reihenfolge = []
    u.zeitgeber(7200, lambda: reihenfolge.append("zeitgeber"))  # 01:00
    u.zeitgeber(1800, lambda: reihenfolge.append("frueh"))  # 23:30
    u.vorspulen(timedelta(hours=5))
    assert reihenfolge == ["frueh", "zeitgeber"]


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
