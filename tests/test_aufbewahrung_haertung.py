"""TASK-136, Nacharbeit nach dem Kritiker-Bericht (F-01, F-02, F-04..F-07, SEC-01..05)."""

from __future__ import annotations

import json

from jarvis.config import lade
from jarvis.core.aufbewahrung import Aufbewahrung
from jarvis.core.gedaechtnis_schreiber import Schreiber
from jarvis.core.verlauf import Verlauf
from jarvis.gk.statistik import Tagstatistik
from tests.hilfen import SimulierteUhr
from tests.test_aufbewahrung_auftrag import journal, lauf_ordner, uhr_und_wurzel, wortlaut
from tests.test_dialog import START


def aufb(wurzel):
    return [z for z in journal(wurzel) if z.get("op") == "aufbewahrung"]


# ── F-01 / SEC-02: Wortlaut nie ohne Journalzeile löschen ─────────────────────────────────────────────

def test_protokolliere_loescht_keinen_wortlaut(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)
    Verlauf(wurzel, uhr).protokolliere("user", "Hallo")
    assert alt.exists()  # die Löschung gehört dem täglichen Auftrag (mit Journal)
    Aufbewahrung(wurzel, uhr).taeglich()
    assert not alt.exists() and any(z["datei"] == f"wortlaut/{alt.name}" for z in aufb(wurzel))


# ── F-02 / SEC-01: Symlinks nie folgen ────────────────────────────────────────────────────────────────

def test_symlink_auf_regelordner_wird_nie_gefolgt(tmp_path):
    for regel in ("wortlaut", "versionen", "papierkorb", ".gk", "brain"):
        wurzel = tmp_path / regel / "daten"
        wurzel.mkdir(parents=True)
        uhr = SimulierteUhr(START)
        fremd = tmp_path / regel / "fremd"
        fremd.mkdir()
        (fremd / "2020-01-01.jsonl").write_text("x\n", encoding="utf-8")
        alter = (fremd / "20200101T000000-abc123")
        alter.mkdir()
        (alter / "x").write_text("x\n", encoding="utf-8")
        gk = wurzel / "brain" / ".gk"
        if regel == "wortlaut":
            wurzel.mkdir(exist_ok=True)
            (wurzel / "wortlaut").symlink_to(fremd)
        elif regel == ".gk":
            (wurzel / "brain").mkdir()
            gk.symlink_to(fremd)
            (fremd / "versionen").mkdir()
            (fremd / "versionen" / "20200101T000000-abc123").mkdir()
        elif regel == "brain":
            (wurzel / "brain").symlink_to(fremd)
            (fremd / ".gk" / "versionen").mkdir(parents=True)
            (fremd / ".gk" / "versionen" / "20200101T000000-abc123").mkdir()
        else:
            gk.mkdir(parents=True)
            (gk / regel).symlink_to(fremd)
        Aufbewahrung(wurzel, uhr).taeglich()
        Schreiber(wurzel, uhr).bereinige()
        Verlauf(wurzel, uhr).bereinige()
        inhalt = sorted(p.name for p in fremd.rglob("*"))
        assert "2020-01-01.jsonl" in inhalt and "20200101T000000-abc123" in inhalt, regel
        assert "x" in inhalt, regel
        gefunden = list(fremd.rglob("20200101T000000-abc123"))
        assert gefunden and all(p.exists() for p in gefunden), regel


def test_symlink_als_laufordner_oder_wortlautdatei_wird_nicht_geloescht(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path / "w")
    ziel = tmp_path / "ziel"
    ziel.mkdir()
    (ziel / "wichtig.txt").write_text("x\n", encoding="utf-8")
    (wurzel / "wortlaut").mkdir(parents=True)
    (wurzel / "wortlaut" / "2020-01-01.jsonl").symlink_to(ziel / "wichtig.txt")
    versionen = wurzel / "brain" / ".gk" / "versionen"
    versionen.mkdir(parents=True)
    (versionen / "20200101T000000-abc123").symlink_to(ziel)
    Aufbewahrung(wurzel, uhr).taeglich()
    assert (ziel / "wichtig.txt").exists()
    assert (wurzel / "wortlaut" / "2020-01-01.jsonl").is_symlink()
    assert (versionen / "20200101T000000-abc123").is_symlink()


# ── F-04: Zukunftsdatum in stand.json blockiert nicht ─────────────────────────────────────────────────

def test_zukunftsdatum_im_stand_blockiert_den_lauf_nicht(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)
    Schreiber(wurzel, uhr).stand_setze("aufbewahrung", {"tag": "2099-01-01"})
    assert Aufbewahrung(wurzel, uhr).taeglich() is True and not alt.exists()


# ── F-05: konfigurierte Frist gilt auch für Anzeige und Tag-Statistik ─────────────────────────────────

def test_verlauf_zeigen_woche_haelt_sich_an_wortlaut_tage(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    for alter in (1, 2, 4):
        (wurzel / "verlauf").mkdir(exist_ok=True)
        datum = (uhr.jetzt() - alter * __import__("datetime").timedelta(days=1)).date().isoformat()
        (wurzel / "verlauf" / f"{datum}.md").write_text(f"Notiz vor {alter} Tagen\n", encoding="utf-8")
    text, _ = Verlauf(wurzel, uhr, wortlaut_tage=3).zeigen("woche")
    assert "vor 1 Tagen" in text and "vor 2 Tagen" in text and "vor 4 Tagen" not in text
    text, _ = Verlauf(wurzel, uhr, wortlaut_tage=0).zeigen("woche")  # 0 = nie löschen: weiter eine Woche
    assert "vor 4 Tagen" in text


def test_tagstatistik_zaehlt_wortlaut_nach_konfigurierter_frist(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    for alter in (2, 5):
        datum = (uhr.jetzt() - alter * __import__("datetime").timedelta(days=1)).date().isoformat()
        (wurzel / "wortlaut").mkdir(exist_ok=True)
        zeile = {"id": f"{datum}-0001", "abschnitt": f"{datum}-01", "tags": ["alpha"], "tags_quelle": "modell"}
        (wurzel / "wortlaut" / f"{datum}.jsonl").write_text(json.dumps(zeile) + "\n", encoding="utf-8")
    namen = lambda s: {q[0] for q in s._quellen()}  # noqa: E731
    assert len(namen(Tagstatistik(wurzel, uhr))) == 2  # Vorgabe 7 Tage
    assert len(namen(Tagstatistik(wurzel, uhr, wortlaut_tage=3))) == 1
    assert len(namen(Tagstatistik(wurzel, uhr, wortlaut_tage=0))) == 2  # 0 = nie gelöscht, alles zählt


# ── F-06: Papierkorb mindestens 30 Tage (DEC-008/010), 0 = nie bleibt erlaubt ─────────────────────────

def test_papierkorb_untergrenze_ist_30(tmp_path):
    for wert, gueltig in ((29, False), (30, True), (0, True)):
        (tmp_path / "gedaechtnis_ki.yaml").write_text(f"aufbewahrung:\n  papierkorb_tage: {wert}\n", encoding="utf-8")
        konf = lade(tmp_path)
        assert (konf.gedaechtnis_ki.aufbewahrung.papierkorb_tage == wert) is gueltig, wert


# ── F-07: vorhandene Verlauf-Instanz verwenden ────────────────────────────────────────────────────────

def test_vorhandene_verlauf_instanz_wird_verwendet(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    verlauf = Verlauf(wurzel, uhr)
    assert Aufbewahrung(wurzel, uhr, verlauf=verlauf)._verlauf is verlauf


# ── SEC-03 / SEC-04: Journal vor dem Löschen, Teilerfolg ──────────────────────────────────────────────

def test_journalzeile_steht_vor_dem_loeschen(tmp_path, monkeypatch):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)
    version = lauf_ordner(wurzel, uhr, "versionen", 40)
    gesehen = {}
    orig_unlink = type(alt).unlink

    def unlink(self, *a, **k):
        gesehen[self.name] = [z["status"] for z in aufb(wurzel) if z["datei"].endswith(self.name)]
        return orig_unlink(self, *a, **k)

    monkeypatch.setattr(type(alt), "unlink", unlink)
    import shutil
    orig_rmtree = shutil.rmtree

    def rmtree(pfad, *a, **k):
        gesehen[version.name] = [z["status"] for z in aufb(wurzel) if z["datei"].endswith(version.name)]
        return orig_rmtree(pfad, *a, **k)

    monkeypatch.setattr("jarvis.core.gedaechtnis_schreiber.shutil.rmtree", rmtree)
    Aufbewahrung(wurzel, uhr).taeglich()
    assert gesehen[alt.name] == ["geplant"] and gesehen[version.name] == ["geplant"]
    assert [z["status"] for z in aufb(wurzel) if z["datei"].endswith(alt.name)] == ["geplant", "geloescht"]
    assert [z["status"] for z in aufb(wurzel) if z["datei"].endswith(version.name)] == ["geplant", "geloescht"]


def test_teilweise_geloeschter_ordner_wird_als_teilweise_journalisiert(tmp_path, monkeypatch):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    version = lauf_ordner(wurzel, uhr, "versionen", 40)

    def halbe_loeschung(pfad, *a, **k):  # entfernt eine Datei, lässt den Ordner stehen
        (version / "memory" / "x.md").unlink()

    monkeypatch.setattr("jarvis.core.gedaechtnis_schreiber.shutil.rmtree", halbe_loeschung)
    Schreiber(wurzel, uhr).bereinige()
    assert version.exists()
    assert [z["status"] for z in aufb(wurzel)] == ["geplant", "teilweise"]


# ── SEC-05: Hinweis zu wortlaut_tage: 0 ───────────────────────────────────────────────────────────────

def test_yaml_weist_auf_die_folge_von_wortlaut_null_hin():
    from pathlib import Path

    import jarvis.config
    text = (Path(jarvis.config.__file__).parent / "default" / "gedaechtnis_ki.yaml").read_text(encoding="utf-8")
    assert "personenbezogen" in text and "wortlaut_tage" in text
