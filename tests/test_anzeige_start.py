"""TASK-032 Nacharbeit F-01: Monitorwahl aus der Konfiguration ist im Startpfad (main) verdrahtet (SWR-UI-001)."""

from __future__ import annotations

import pytest

from tests.anzeige_hilfen import abbild  # noqa: F401  (setzt die virtuelle Qt-Plattform)

pytest.importorskip("PySide6")

from jarvis.anzeige import app as anzeige_app  # noqa: E402
from jarvis.config.laden import KonfigFehler  # noqa: E402


class FakeScreen:
    def __init__(self, name):
        self._name = name

    def name(self):
        return self._name


class FakeApp:
    def __init__(self, *_a, **_k):
        self._screens = [FakeScreen("HDMI-1"), FakeScreen("DVI-I-1-1")]

    def screens(self):
        return self._screens

    def primaryScreen(self):
        return self._screens[0]

    def exec(self):
        return 0


class FakeFenster:
    def showFullScreen(self):
        pass


class FakeClient:
    def __init__(self, *_a, **_k):
        class _Sig:
            def connect(self, *_):
                pass

        self.verbunden_geaendert = _Sig()
        self.nachricht = _Sig()

    def sende_fenster_geschlossen(self, *_):
        pass

    def start(self):
        pass

    def stop(self):
        pass


@pytest.fixture
def start(monkeypatch):
    gewaehlt = {}

    def baue(zustand, tokens, screen):
        gewaehlt["screen"] = screen
        return object(), FakeFenster()

    monkeypatch.setattr(anzeige_app, "QGuiApplication", FakeApp)
    monkeypatch.setattr(anzeige_app, "IpcClient", FakeClient)
    monkeypatch.setattr(anzeige_app, "baue_fenster", baue)
    return gewaehlt


class _Konfig:
    def __init__(self, monitor):
        self.anzeige = type("A", (), {"monitor": monitor})()


def test_main_waehlt_monitor_aus_konfiguration(start, monkeypatch):
    monkeypatch.setattr(anzeige_app, "lade_konfiguration", lambda: _Konfig("DVI-I-1-1"))
    assert anzeige_app.main([]) == 0
    assert start["screen"].name() == "DVI-I-1-1"


def test_main_ohne_monitor_in_konfiguration_primaer(start, monkeypatch):
    monkeypatch.setattr(anzeige_app, "lade_konfiguration", lambda: _Konfig(None))
    anzeige_app.main([])
    assert start["screen"].name() == "HDMI-1"


def test_main_bei_fehlerhafter_konfiguration_primaer_und_protokoll(start, monkeypatch, caplog):
    def kaputt():
        raise KonfigFehler("anzeige.yaml", "monitor", "ungültig")

    monkeypatch.setattr(anzeige_app, "lade_konfiguration", kaputt)
    anzeige_app.main([])
    assert start["screen"].name() == "HDMI-1"
    assert any("Konfiguration" in r.message for r in caplog.records)


def test_expliziter_monitor_hat_vorrang(start, monkeypatch):
    monkeypatch.setattr(anzeige_app, "lade_konfiguration", lambda: _Konfig("HDMI-1"))
    anzeige_app.main([], monitor="DVI-I-1-1")
    assert start["screen"].name() == "DVI-I-1-1"
