"""Gemeinsame Test-Fixtures: Leitplanken für jeden Test (TASK-015, Auflage A-1; gehärtet in TASK-036)."""

from __future__ import annotations

import os

import pytest

from tests.leitplanken import (
    audit_hook_abschalten,
    audit_hook_einsetzen,
    netzsperre_aktivieren,
    waechter_aktivieren,
)


def pytest_configure(config):
    audit_hook_einsetzen()  # Schutz schon beim Einsammeln der Tests


def pytest_unconfigure(config):
    audit_hook_abschalten()


@pytest.fixture(autouse=True)
def _leitplanken(request, tmp_path, monkeypatch):
    for var, name in (("XDG_DATA_HOME", "data"), ("XDG_CONFIG_HOME", "config"), ("XDG_RUNTIME_DIR", "run"),
                      ("XDG_STATE_HOME", "state"), ("XDG_CACHE_HOME", "cache"), ("HOME", "home")):
        verzeichnis = tmp_path / "xdg" / name
        verzeichnis.mkdir(parents=True)
        verzeichnis.chmod(0o700)
        monkeypatch.setenv(var, str(verzeichnis))
    monkeypatch.setenv("JARVIS_HOME", str(tmp_path / "xdg" / "jarvis"))
    monkeypatch.setenv("JARVIS_DEBUG_DIR", str(tmp_path / "xdg" / "debug"))
    # Der pre-commit-Hook vererbt GIT_INDEX_FILE/GIT_DIR; Tests mit eigenen Git-Verzeichnissen würden sonst den
    # echten Index überschreiben (und mit GIT_DIR sogar die Konfiguration des echten Repositorys, z. B. core.bare).
    for var in [v for v in os.environ if v.startswith("GIT_")]:
        monkeypatch.delenv(var, raising=False)
    waechter_aktivieren(monkeypatch)
    if request.node.get_closest_marker("netz") is None:
        netzsperre_aktivieren(monkeypatch)
