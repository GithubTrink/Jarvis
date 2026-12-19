"""TASK-117: Tagesnotizen nach ``brain/verlauf/<JJJJ>/`` (Konzept §8.6, §9.13, Migration M2) – alles in tmp_path."""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timedelta

import pytest

from jarvis import sicherung
from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import Schreiber
from jarvis.core.prompt import Beitrag
from jarvis.core.verlauf import Verlauf
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

DIALOG = [Beitrag("user", "a"), Beitrag("assistant", "b")]
NOTIZ = "brain/verlauf/2026/2026-12-17.md"


def gd(tmp_path, text="Es ging um den Cronjob.", schwaerzer=None):
    uhr = SimulierteUhr(START)
    return Gedaechtnis(tmp_path, uhr, lambda t: text, schwaerzer=schwaerzer), uhr


def wortlaut(tmp_path, *zeilen):
    ordner = tmp_path / "wortlaut"
    ordner.mkdir(exist_ok=True)
    (ordner / "2026-12-17.jsonl").write_text("".join(json.dumps(z) + "\n" for z in zeilen), encoding="utf-8")


def zeile(nr, abschnitt, ts, tags=None):
    d = {"id": f"2026-12-17-{nr:04d}", "ts": ts, "rolle": "user", "text": "x",
         "abschnitt": f"2026-12-17-{abschnitt:02d}"}
    if tags:
        d.update(tags=tags, tags_quelle="modell")
    return d


def notiz(tmp_path):
    return (tmp_path / NOTIZ).read_text(encoding="utf-8")


# ── Kriterium 1: neuer Ort ─────────────────────────────────────────────────────────────────────


def test_tagesnotiz_entsteht_im_vault_und_nicht_mehr_im_alten_ordner(tmp_path):
    g, _ = gd(tmp_path)
    g.aufraeumen(DIALOG)
    assert (tmp_path / NOTIZ).is_file()
    assert not (tmp_path / "verlauf" / "2026-12-17.md").exists()


# ── Kriterium 2: Kopfdaten, Abschnitt, Anker, Idempotenz ───────────────────────────────────────


def test_kopfdaten_abschnitt_und_blockanker(tmp_path):
    wortlaut(tmp_path, zeile(1, 3, "2026-12-17T10:41:00+00:00", ["technik/linux", "cronjob"]),
             zeile(2, 3, "2026-12-17T10:55:00+00:00", ["cronjob"]))
    g, _ = gd(tmp_path)
    g.aufraeumen(DIALOG)
    text = notiz(tmp_path)
    assert text.startswith("---\ntyp: tagesnotiz\ndatum: 2026-12-17\ntags:\n  - cronjob\n  - technik/linux\n")
    assert "verwaltet: jarvis\nschema: 1\n---\n# 2026-12-17" in text
    assert "## 10:41–10:55 · Abschnitt 03\nEs ging um den Cronjob." in text
    assert "Tags: #cronjob #technik/linux\n^a-2026-12-17-03" in text
    assert "#" not in text.split("---")[1]  # Kopf-Tags ohne #


def test_derselbe_abschnitt_wird_ersetzt_statt_angehaengt(tmp_path):
    wortlaut(tmp_path, zeile(1, 3, "2026-12-17T10:41:00+00:00", ["cronjob"]))
    g, _ = gd(tmp_path, "Erste Fassung.")
    g.aufraeumen(DIALOG)
    g2, _ = gd(tmp_path, "Zweite Fassung.")
    g2.aufraeumen(DIALOG)
    text = notiz(tmp_path)
    assert "Zweite Fassung." in text and "Erste Fassung." not in text
    assert text.count("^a-2026-12-17-03") == 1


def test_neuer_abschnitt_wird_angehaengt_kopf_tags_nach_haeufigkeit_hoechstens_zwoelf(tmp_path):
    tags1 = [f"t{i:02d}" for i in range(14)]
    wortlaut(tmp_path, zeile(1, 1, "2026-12-17T10:00:00+00:00", tags1))
    g, _ = gd(tmp_path, "Eins.")
    g.aufraeumen(DIALOG)
    wortlaut(tmp_path, zeile(1, 1, "2026-12-17T10:00:00+00:00", tags1), zeile(2, 2, "2026-12-17T11:00:00+00:00",
                                                                           ["t13"]))
    g2, _ = gd(tmp_path, "Zwei.")
    g2.aufraeumen(DIALOG)
    text = notiz(tmp_path)
    assert "^a-2026-12-17-01" in text and "^a-2026-12-17-02" in text
    kopf = text.split("---")[1]
    assert kopf.count("\n  - ") == 12 and kopf.index("  - t13") < kopf.index("  - t00")


# ── Kriterium 3: Tags aus dem Wortlaut, fehlende blockieren nicht ──────────────────────────────


def test_ohne_tags_im_wortlaut_steht_der_abschnitt_ohne_tags(tmp_path):
    g, _ = gd(tmp_path)
    g.aufraeumen(DIALOG)  # kein Wortlaut vorhanden
    text = notiz(tmp_path)
    assert "tags: []" in text and "Es ging um den Cronjob." in text and "Tags:" not in text


# ── Kriterium 4: Leser kennen beide Orte ───────────────────────────────────────────────────────


def _gemischt(tmp_path):
    (tmp_path / "verlauf").mkdir()
    (tmp_path / "verlauf" / "2026-12-10.md").write_text("# 2026-12-10\nUrlaub in Norwegen geplant.\n", encoding="utf-8")
    g, uhr = gd(tmp_path, "Der Cronjob läuft nachts.")
    g.aufraeumen(DIALOG)
    return uhr


def test_zeigen_und_suche_finden_alte_und_neue_notizen(tmp_path):
    uhr = _gemischt(tmp_path)
    v = Verlauf(tmp_path, uhr)
    markdown, _ = v.zeigen("heute")
    assert "Cronjob läuft nachts" in markdown and "typ: tagesnotiz" not in markdown and "Tags:" not in markdown
    assert "Norwegen" in v.suchen("Norwegen")[0]
    assert "Cronjob" in v.suchen("Cronjob")[0]


def test_kopfdaten_werden_nicht_als_fliesstext_indiziert(tmp_path):
    uhr = _gemischt(tmp_path)
    v = Verlauf(tmp_path, uhr)
    markdown, sprech = v.suchen("jarvis")  # steht nur im Kopf (verwaltet: jarvis)
    assert markdown == "" and "nichts gefunden" in sprech


def test_index_ist_neu_aufbaubar(tmp_path):
    uhr = _gemischt(tmp_path)
    v = Verlauf(tmp_path, uhr)
    v.suchen("Cronjob")
    (tmp_path / "index.sqlite").unlink()
    assert "Cronjob" in Verlauf(tmp_path, uhr).suchen("Cronjob")[0]


# ── Kriterium 5: Migration M2 ──────────────────────────────────────────────────────────────────


def _alt(tmp_path):
    (tmp_path / "verlauf").mkdir(exist_ok=True)
    for tag in ("2026-12-10", "2026-12-11"):
        (tmp_path / "verlauf" / f"{tag}.md").write_text(f"# {tag}\nInhalt {tag}.\n", encoding="utf-8")


def test_bestehende_notizen_werden_nicht_automatisch_verschoben(tmp_path):
    _alt(tmp_path)
    g, _ = gd(tmp_path)
    g.aufraeumen(DIALOG)
    assert (tmp_path / "verlauf" / "2026-12-10.md").exists() and (tmp_path / "verlauf" / "2026-12-11.md").exists()


def test_migration_ueber_den_schreiber_idempotent_und_ruecknehmbar(tmp_path):
    _alt(tmp_path)
    g, _ = gd(tmp_path)
    assert g.migriere_tagesnotizen() == 2
    neu = (tmp_path / "brain" / "verlauf" / "2026" / "2026-12-10.md").read_text(encoding="utf-8")
    assert neu.startswith("---\ntyp: tagesnotiz\ndatum: 2026-12-10\n") and "Inhalt 2026-12-10." in neu
    assert not list((tmp_path / "verlauf").glob("*.md"))
    korb = next((tmp_path / "brain" / ".gk" / "papierkorb").rglob("2026-12-10.md"))
    assert korb.read_text(encoding="utf-8") == "# 2026-12-10\nInhalt 2026-12-10.\n"
    assert g.migriere_tagesnotizen() == 0  # idempotent
    assert any(z["op"] == "tagesnotiz_migrieren" for z in _journal(tmp_path))


def test_teilabbruch_hinterlaesst_keine_doppelten_notizen(tmp_path, monkeypatch):
    _alt(tmp_path)
    g, uhr = gd(tmp_path)
    from jarvis.core import gedaechtnis_schreiber as modul

    def kaputt(self, rel):
        raise OSError("simulierter Abbruch")

    monkeypatch.setattr(modul.Lauf, "entferne", kaputt)
    with pytest.raises(OSError):
        g.migriere_tagesnotizen()
    monkeypatch.undo()
    v = Verlauf(tmp_path, uhr)
    v_text = v._zusammenfassung(datetime(2026, 12, 10).date())
    assert v_text.count("Inhalt 2026-12-10.") == 1  # alt und neu vorhanden, aber nur einmal gezeigt
    assert g.migriere_tagesnotizen() == 2
    assert len(list((tmp_path / "brain" / "verlauf" / "2026").glob("*.md"))) == 2
    assert not list((tmp_path / "verlauf").glob("*.md"))


def _journal(tmp_path):
    zeilen = []
    for datei in (tmp_path / "brain" / ".gk" / "journal").glob("*.jsonl"):
        zeilen += [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines()]
    return zeilen


# ── Kriterium 6: Sicherung ─────────────────────────────────────────────────────────────────────


def _vault(wurzel):
    for rel, text in {
        "brain/memory/MEMORY.md": "Hub\n", "brain/memory/themen/memory_a.md": "Thema\n",
        "brain/verlauf/2026/2026-12-17.md": "Notiz\n", "brain/.gk/tags.json": "{}",
        "brain/.gk/journal/2026-12-17.jsonl": "{}\n", "brain/.gk/versionen/l1/x.md": "alt",
        "brain/.gk/papierkorb/l1/y.md": "weg", "brain/.obsidian/workspace.json": "{}",
        "brain/.obsidian/workspace-mobile.json": "{}", "brain/.obsidian/app.json": "{}",
        "ausgabe/journal.jsonl": "{}\n", "wortlaut/2026-12-17.jsonl": '{"text": "geheim"}\n', "kosten.json": "{}",
    }.items():
        pfad = wurzel / rel
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(text, encoding="utf-8")


def test_sicherung_nimmt_den_vault_mit_ausnahmen_aber_nie_den_wortlaut(tmp_path):
    wurzel, ziel = tmp_path / "daten", tmp_path / "ziel"
    _vault(wurzel)
    ziel.mkdir()
    stand = sicherung.sichere(wurzel, ziel, datetime(2026, 12, 18, 3))
    dateien = {str(p.relative_to(stand)) for p in stand.rglob("*") if p.is_file()}
    assert dateien == {
        "brain/memory/MEMORY.md", "brain/memory/themen/memory_a.md", "brain/verlauf/2026/2026-12-17.md",
        "brain/.gk/tags.json", "brain/.gk/journal/2026-12-17.jsonl", "brain/.obsidian/app.json",
        "ausgabe/journal.jsonl", "kosten.json"}
    neu = tmp_path / "neu"
    sicherung.stelle_wieder_her(stand, neu)
    assert (neu / "brain" / "memory" / "themen" / "memory_a.md").read_text(encoding="utf-8") == "Thema\n"
    assert (neu / "ausgabe" / "journal.jsonl").exists()


def test_sicherung_wartet_auf_die_schreibsperre(tmp_path):
    wurzel, ziel = tmp_path / "daten", tmp_path / "ziel"
    _vault(wurzel)
    ziel.mkdir()
    s = Schreiber(wurzel, SimulierteUhr(START), Schwaerzer())
    fertig = threading.Event()

    def sichern():
        sicherung.sichere(wurzel, ziel, datetime(2026, 12, 18, 3))
        fertig.set()

    with s.lauf():
        t = threading.Thread(target=sichern)
        t.start()
        time.sleep(0.4)
        assert not fertig.is_set()  # hält die Sperre ein Schreiber, kann nicht kopiert werden
    t.join(5)
    assert fertig.is_set()


# ── Kriterium 7/8: Schwärzer, Obsidian ─────────────────────────────────────────────────────────


def test_keine_tagesnotiz_enthaelt_schluesselaehnliches_und_obsidian_wird_nie_angelegt(tmp_path):
    schwaerzer = Schwaerzer()
    schluessel = "sk-ant-" + "api03-" + "B" * 30
    schwaerzer.registriere(schluessel)
    g, _ = gd(tmp_path, f"Der Schlüssel {schluessel} wurde genannt.", schwaerzer)
    g.aufraeumen(DIALOG)
    assert schluessel not in notiz(tmp_path)
    assert not (tmp_path / "brain" / ".obsidian").exists()
    kopf = notiz(tmp_path).split("---")[1]
    assert "tags" in kopf and "typ: tagesnotiz" in kopf


def test_verlauf_loeschen_findet_neue_und_alte_notizen(tmp_path):
    _alt(tmp_path)
    (tmp_path / "verlauf" / "2026-12-17.md").write_text("# alt\n", encoding="utf-8")
    g, uhr = gd(tmp_path)
    g.aufraeumen(DIALOG)
    assert g.verlauf_loeschen("heute")  # entfernt neue und alte Notiz des Tages
    assert not (tmp_path / NOTIZ).exists() and not (tmp_path / "verlauf" / "2026-12-17.md").exists()
    assert not g.verlauf_loeschen("heute")
    uhr.vorspulen(timedelta(days=1))
