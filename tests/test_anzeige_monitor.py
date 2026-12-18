"""TASK-032 / SWR-UI-001: Monitorwahl (anzeige.monitor, sonst primär)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from jarvis.anzeige.monitor import waehle_screen  # noqa: E402


class FakeScreen:
    def __init__(self, name):
        self._name = name

    def name(self):
        return self._name


def test_konfigurierter_monitor_gewaehlt():
    a, b = FakeScreen("DP-1"), FakeScreen("DVI-I-1")
    assert waehle_screen([a, b], a, "DVI-I-1") is b


@pytest.mark.parametrize("name", [None, "", "gibt-es-nicht"])
def test_ohne_angabe_oder_unbekannt_primaer(name):
    a, b = FakeScreen("DP-1"), FakeScreen("DVI-I-1")
    assert waehle_screen([a, b], b, name) is b
