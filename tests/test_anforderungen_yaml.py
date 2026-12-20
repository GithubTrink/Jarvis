"""Alle Dateien unter requirements/ müssen gültiges YAML sein (Befund B-1, Abnahme G7 vom 2026-12-21)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

WURZEL = Path(__file__).resolve().parents[1]
DATEIEN = sorted((WURZEL / "requirements").glob("*.yaml"))


def test_anforderungsdateien_gefunden():
    assert DATEIEN, "keine Dateien unter requirements/"


@pytest.mark.parametrize("datei", DATEIEN, ids=lambda p: p.name)
def test_anforderungsdatei_ist_gueltiges_yaml(datei):
    daten = yaml.safe_load(datei.read_text(encoding="utf-8"))
    assert isinstance(daten, (dict, list)) and daten
