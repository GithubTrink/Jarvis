"""TASK-143 / DEC-008: Aufbewahrung „Verlauf gelöscht“ – Papierkorb 30 Tage, Erststand, ehrliche Antwort."""

from __future__ import annotations

from jarvis.core.gedaechtnis_schreiber import AUFBEWAHRUNG_TAGE
from tests.test_gedaechtnis import frage, gd
from tests.test_gedaechtnis_schreiber import schreiber
from tests.test_orchestrator import bauen, gueltig


def test_aufbewahrung_ist_30_tage():
    assert AUFBEWAHRUNG_TAGE == 30


def test_antwort_auf_verlauf_loeschen_nennt_papierkorb_und_frist(tmp_path):
    g, _ = gd(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    frage(o, "Wie wird das Wetter?")
    o.pflege(erzwingen=True)
    antwort = frage(o, "Lösche den Verlauf von heute")[0]
    assert "Papierkorb" in antwort and "30 Tage" in antwort and "wiederherstell" in antwort
    assert antwort.startswith("Verlauf gelöscht")


def test_antwort_ohne_verlauf_verspricht_keinen_papierkorb(tmp_path):
    g, _ = gd(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    assert frage(o, "Lösche den Verlauf von heute") == ["Dazu gibt es keinen Verlauf."]


def test_geloeschter_verlauf_liegt_im_papierkorb_und_bleibt_30_tage(tmp_path):
    s, uhr = schreiber(tmp_path)
    (tmp_path / "verlauf").mkdir()
    (tmp_path / "verlauf" / "2026-12-17.md").write_text("Notiz\n", encoding="utf-8")
    with s.lauf() as lauf:
        assert lauf.entferne("verlauf/2026-12-17.md")
    korb = tmp_path / "brain" / ".gk" / "papierkorb" / lauf.id
    uhr.vorspulen(29 * 86400)
    s.bereinige()
    assert (korb / "verlauf" / "2026-12-17.md").exists()  # innerhalb der Frist wiederherstellbar
    uhr.vorspulen(2 * 86400)
    s.bereinige()
    assert not korb.exists()  # danach endgültig weg


def test_erststand_wird_nie_durch_die_bereinigung_geloescht(tmp_path):
    (tmp_path / "memory").mkdir()
    (tmp_path / "memory" / "MEMORY.md").write_text("Alt.\n", encoding="utf-8")
    s, uhr = schreiber(tmp_path)
    with s.lauf():
        pass
    erst = tmp_path / "brain" / ".gk" / "versionen" / "erststand" / "memory" / "MEMORY.md"
    assert erst.exists()
    uhr.vorspulen(400 * 86400)
    s.bereinige()
    assert erst.read_text(encoding="utf-8") == "Alt.\n"
