"""Gemeinsame Test-Fixtures: Leitplanken für jeden Test (TASK-015, Auflage A-1; gehärtet in TASK-036)."""

from __future__ import annotations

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
    waechter_aktivieren(monkeypatch)
    if request.node.get_closest_marker("netz") is None:
        netzsperre_aktivieren(monkeypatch)


@pytest.fixture(autouse=True)
def _git_umgebung_entfernen(monkeypatch):
    """Im Pre-commit-Hook setzt git GIT_INDEX_FILE & Co.; Tests mit eigenen Git-Verzeichnissen würden sonst den Index
    des echten Commits überschreiben."""
    for name in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "GIT_PREFIX"):
        monkeypatch.delenv(name, raising=False)
