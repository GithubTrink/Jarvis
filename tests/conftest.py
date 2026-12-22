"""Gemeinsame Test-Fixtures: Leitplanken für jeden Test (TASK-015, Auflage A-1; gehärtet in TASK-036)."""

from __future__ import annotations

import os
import shutil
import tempfile

import pytest

from tests.leitplanken import (
    audit_hook_abschalten,
    audit_hook_einsetzen,
    netzsperre_aktivieren,
    waechter_aktivieren,
)

_SAMMEL_KONFIG: dict[str, object] = {}


def pytest_configure(config):
    audit_hook_einsetzen()  # Schutz schon beim Einsammeln der Tests
    # Mehrere Module laden die Konfiguration schon beim Import (``KONF = lade()``); die Fixture unten greift dann noch
    # nicht. Für die Sammlung zeigt XDG_CONFIG_HOME daher auf ein leeres, temporäres Verzeichnis (TASK-184), damit eine
    # echte ~/.config/jarvis die Sammlung nicht abbricht. Die Leitplanke selbst bleibt unverändert.
    verzeichnis = tempfile.mkdtemp(prefix="jarvis-sammeln-")
    os.chmod(verzeichnis, 0o700)
    _SAMMEL_KONFIG["vorher"] = os.environ.get("XDG_CONFIG_HOME")
    _SAMMEL_KONFIG["verzeichnis"] = verzeichnis
    os.environ["XDG_CONFIG_HOME"] = verzeichnis


def pytest_unconfigure(config):
    audit_hook_abschalten()
    vorher = _SAMMEL_KONFIG.pop("vorher", None)
    if vorher is None:
        os.environ.pop("XDG_CONFIG_HOME", None)
    else:
        os.environ["XDG_CONFIG_HOME"] = str(vorher)
    verzeichnis = _SAMMEL_KONFIG.pop("verzeichnis", None)
    if verzeichnis:
        shutil.rmtree(str(verzeichnis), ignore_errors=True)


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
