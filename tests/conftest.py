"""Gemeinsame Test-Fixtures: Leitplanken für jeden Test (TASK-015, Auflage A-1)."""

from __future__ import annotations

import pytest

from tests.leitplanken import netzsperre_aktivieren, waechter_aktivieren


@pytest.fixture(autouse=True)
def _leitplanken(request, tmp_path, monkeypatch):
    for var, name in (("XDG_DATA_HOME", "data"), ("XDG_CONFIG_HOME", "config"), ("XDG_RUNTIME_DIR", "run")):
        verzeichnis = tmp_path / "xdg" / name
        verzeichnis.mkdir(parents=True)
        verzeichnis.chmod(0o700)
        monkeypatch.setenv(var, str(verzeichnis))
    waechter_aktivieren(monkeypatch)
    if request.node.get_closest_marker("netz") is None:
        netzsperre_aktivieren(monkeypatch)
