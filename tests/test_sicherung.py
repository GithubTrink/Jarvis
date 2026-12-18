"""TASK-031 / SWR-MEM-005: Sicherung, Aufbewahrung, Wiederherstellung."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from jarvis import sicherung


def _daten(wurzel):
    (wurzel / "memory" / "users").mkdir(parents=True)
    (wurzel / "memory" / "MEMORY.md").write_text("Fakt A\n", encoding="utf-8")
    (wurzel / "memory" / "users" / "stefan.md").write_text("- Espresso\n", encoding="utf-8")
    (wurzel / "verlauf" / "wortlaut").mkdir(parents=True)
    (wurzel / "verlauf" / "2026-12-17.md").write_text("Zusammenfassung\n", encoding="utf-8")
    (wurzel / "verlauf" / "wortlaut" / "2026-12-17.jsonl").write_text('{"text": "geheim"}\n', encoding="utf-8")
    (wurzel / "kosten.json").write_text("{}", encoding="utf-8")
    (wurzel / "index.sqlite").write_bytes(b"x")


def test_sicherung_enthaelt_memory_zusammenfassungen_und_kosten_aber_nie_den_wortlaut(tmp_path):
    wurzel, ziel = tmp_path / "daten", tmp_path / "ziel"
    _daten(wurzel)
    ziel.mkdir()
    stand = sicherung.sichere(wurzel, ziel, datetime(2026, 12, 18, 3))
    dateien = {str(p.relative_to(stand)) for p in stand.rglob("*") if p.is_file()}
    assert dateien == {"memory/MEMORY.md", "memory/users/stefan.md", "verlauf/2026-12-17.md", "kosten.json"}
    assert not list(ziel.glob(".tmp-*"))


def test_wiederherstellung_in_leeres_verzeichnis_ergibt_denselben_stand(tmp_path):
    wurzel, ziel, neu = tmp_path / "daten", tmp_path / "ziel", tmp_path / "neu"
    _daten(wurzel)
    ziel.mkdir()
    stand = sicherung.sichere(wurzel, ziel)
    sicherung.stelle_wieder_her(stand, neu)
    for rel in ("memory/MEMORY.md", "memory/users/stefan.md", "verlauf/2026-12-17.md", "kosten.json"):
        assert (neu / rel).read_text(encoding="utf-8") == (wurzel / rel).read_text(encoding="utf-8")
    assert not (neu / "verlauf" / "wortlaut").exists()


def test_vierzehn_staende_rollierend(tmp_path):
    wurzel, ziel = tmp_path / "daten", tmp_path / "ziel"
    _daten(wurzel)
    ziel.mkdir()
    start = datetime(2026, 12, 1, 3)
    for i in range(20):
        sicherung.sichere(wurzel, ziel, start + timedelta(days=i))
    namen = sorted(p.name for p in ziel.iterdir())
    assert len(namen) == 14 and namen[-1].startswith("2026-12-20") and namen[0].startswith("2026-12-07")


def test_fehlendes_ziel_ist_fehler_im_protokoll_kein_absturz(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("JARVIS_HOME", str(tmp_path / "daten"))
    (tmp_path / "daten").mkdir()
    assert sicherung.main(["--ziel", str(tmp_path / "gibt-es-nicht")]) == 1
    assert "Sicherung fehlgeschlagen" in caplog.text
    with pytest.raises(FileNotFoundError):
        sicherung.sichere(tmp_path, tmp_path / "gibt-es-nicht")


def test_main_sichert_und_stellt_wieder_her(tmp_path, monkeypatch):
    daten, ziel = tmp_path / "daten", tmp_path / "ziel"
    _daten(daten)
    ziel.mkdir()
    monkeypatch.setenv("JARVIS_HOME", str(daten))
    assert sicherung.main(["--ziel", str(ziel)]) == 0
    stand = next(ziel.iterdir())
    monkeypatch.setenv("JARVIS_HOME", str(tmp_path / "neu"))
    assert sicherung.main(["--wiederherstellen", str(stand)]) == 0
    assert (tmp_path / "neu" / "memory" / "MEMORY.md").read_text(encoding="utf-8") == "Fakt A\n"
