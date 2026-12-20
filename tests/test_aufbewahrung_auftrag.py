"""TASK-136: Auftrag ``aufbewahrung`` (Konzept §7.1, §9.12, §9.13): Fristen, Regelliste, Sperre, ein Lauf je Tag,
Sicherung ohne Arbeitszustand, Hinweis bei großem Journal."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta

from jarvis import sicherung
from jarvis.config import lade
from jarvis.config.schema import KiAufbewahrung
from jarvis.core.aufbewahrung import JOURNAL_GRENZE_BYTES, REGELN, Aufbewahrung
from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import Schreiber, schreibsperre
from jarvis.core.verlauf import Verlauf
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

TAG = timedelta(days=1)


def uhr_und_wurzel(tmp_path):
    return SimulierteUhr(START), tmp_path


def wortlaut(wurzel, uhr, alter_tage):
    """Wortlautdatei des Tages ``heute - alter_tage``."""
    datum = (uhr.jetzt() - alter_tage * TAG).date().isoformat()
    ordner = wurzel / "wortlaut"
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / f"{datum}.jsonl").write_text(json.dumps({"text": "Hallo", "abschnitt": f"{datum}-01"}) + "\n",
                                           encoding="utf-8")
    return ordner / f"{datum}.jsonl"


def lauf_ordner(wurzel, uhr, art, alter_tage, suffix="abc123"):
    """Ordner eines Laufs in ``versionen`` oder ``papierkorb``, dessen Name die Zeit ``jetzt - alter_tage`` trägt."""
    zeit = (uhr.jetzt() - alter_tage * TAG).replace(tzinfo=None)
    ordner = wurzel / "brain" / ".gk" / art / f"{zeit:%Y%m%dT%H%M%S}-{suffix}"
    (ordner / "memory").mkdir(parents=True)
    (ordner / "memory" / "x.md").write_text("alt\n", encoding="utf-8")
    return ordner


def journal(wurzel):
    zeilen = []
    for datei in sorted((wurzel / "brain" / ".gk" / "journal").glob("*.jsonl")):
        zeilen += [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines() if z.strip()]
    return zeilen


def job(wurzel, uhr, **fristen):
    return Aufbewahrung(wurzel, uhr, KiAufbewahrung(**fristen) if fristen else None)


# ── Regelliste ──────────────────────────────────────────────────────────────────────────────────────────

def test_regelliste_enthaelt_genau_die_bekannten_eintraege():
    assert [(r.ordner, r.frist) for r in REGELN] == [
        ("wortlaut", "wortlaut_tage"),
        ("brain/.gk/versionen", "versionen_tage"),
        ("brain/.gk/papierkorb", "papierkorb_tage")]
    assert all(r.quelle for r in REGELN)
    assert not any(r.ordner.endswith(("rueckfall", "defekt", "plaene")) for r in REGELN)  # TASK-142, TASK-147


# ── Fristen an den Grenzen (Fake-Uhr) ───────────────────────────────────────────────────────────────────

def test_wortlaut_wird_ab_dem_achten_tag_geloescht(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    dateien = {alter: wortlaut(wurzel, uhr, alter) for alter in (6, 7, 8)}
    assert job(wurzel, uhr).taeglich() is True
    assert dateien[6].exists() and dateien[7].exists() and not dateien[8].exists()


def test_versionen_werden_ab_dem_einunddreissigsten_tag_geloescht(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    ordner = {alter: lauf_ordner(wurzel, uhr, "versionen", alter, f"a{alter}") for alter in (29, 30, 31)}
    job(wurzel, uhr).taeglich()
    assert ordner[29].exists() and ordner[30].exists() and not ordner[31].exists()


def test_papierkorb_wird_ab_dem_einunddreissigsten_tag_geloescht(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    ordner = {alter: lauf_ordner(wurzel, uhr, "papierkorb", alter, f"b{alter}") for alter in (29, 30, 31)}
    job(wurzel, uhr).taeglich()
    assert ordner[29].exists() and ordner[30].exists() and not ordner[31].exists()


def test_versionen_ueber_dem_laufzaehler_werden_geloescht_neueste_bleiben(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    ordner = [lauf_ordner(wurzel, uhr, "versionen", 5, f"c{i:02d}") for i in range(5)]
    for i, o in enumerate(ordner):  # eindeutige, aufsteigende Namen
        o.rename(o.with_name(f"2026121{i}T100000-c{i:02d}"))
    job(wurzel, uhr, versionen_laeufe=3).taeglich()
    rest = sorted(p.name for p in (wurzel / "brain" / ".gk" / "versionen").iterdir())
    assert rest == ["20261212T100000-c02", "20261213T100000-c03", "20261214T100000-c04"]


def test_erststand_bleibt_unangetastet(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    erst = wurzel / "brain" / ".gk" / "versionen" / "erststand" / "memory"
    erst.mkdir(parents=True)
    (erst / "MEMORY.md").write_text("Alt.\n", encoding="utf-8")
    uhr.vorspulen(400 * 86400)
    job(wurzel, uhr).taeglich()
    assert (erst / "MEMORY.md").read_text(encoding="utf-8") == "Alt.\n"


def test_ausserhalb_der_drei_ordner_wird_nichts_entfernt(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    unberuehrt = []
    for rel in ("memory/MEMORY.md", "memory/users/stefan.md", "verlauf/2020-01-01.md", "brain/memory/themen/linux.md",
                "brain/verlauf/2020/2020-01-01.md", "brain/.gk/journal/2020-01-01.jsonl", "brain/.gk/tags.json",
                "kosten.json", "ausgabe/journal.jsonl", "gk/auftraege/alt.json"):
        pfad = wurzel / rel
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text("x\n", encoding="utf-8")
        unberuehrt.append(pfad)
    wortlaut(wurzel, uhr, 30)
    lauf_ordner(wurzel, uhr, "versionen", 90)
    lauf_ordner(wurzel, uhr, "papierkorb", 90)
    uhr.vorspulen(100 * 86400)
    job(wurzel, uhr).taeglich()
    assert all(p.exists() for p in unberuehrt)


def test_jede_endgueltige_loeschung_steht_im_journal(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)
    version = lauf_ordner(wurzel, uhr, "versionen", 40, "v1")
    korb = lauf_ordner(wurzel, uhr, "papierkorb", 40, "k1")
    job(wurzel, uhr).taeglich()
    dateien = {z["datei"] for z in journal(wurzel) if z.get("op") == "aufbewahrung"}
    assert dateien == {f"wortlaut/{alt.name}", f"brain/.gk/versionen/{version.name}",
                       f"brain/.gk/papierkorb/{korb.name}"}
    for datei in dateien:  # erst die Absicht, dann das Ergebnis (SEC-04)
        assert [z["status"] for z in journal(wurzel) if z.get("datei") == datei] == ["geplant", "geloescht"]


# ── Konfiguration: 0 heißt „nie löschen“ ────────────────────────────────────────────────────────────────

def test_null_heisst_nie_loeschen(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    datei = wortlaut(wurzel, uhr, 50)
    version = lauf_ordner(wurzel, uhr, "versionen", 500)
    korb = lauf_ordner(wurzel, uhr, "papierkorb", 500)
    job(wurzel, uhr, wortlaut_tage=0, versionen_tage=0, versionen_laeufe=0, papierkorb_tage=0).taeglich()
    assert datei.exists() and version.exists() and korb.exists()
    assert not [z for z in journal(wurzel) if z.get("op") == "aufbewahrung"]


def test_null_gilt_auch_beim_schreiblauf_und_beim_speichern_des_wortlauts(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    fristen = KiAufbewahrung(wortlaut_tage=0, versionen_tage=0, versionen_laeufe=0, papierkorb_tage=0)
    version = lauf_ordner(wurzel, uhr, "versionen", 500)
    korb = lauf_ordner(wurzel, uhr, "papierkorb", 500)
    with Schreiber(wurzel, uhr, Schwaerzer(), fristen=fristen).lauf():
        pass
    datei = wortlaut(wurzel, uhr, 50)
    Verlauf(wurzel, uhr, wortlaut_tage=0).bereinige()
    assert version.exists() and korb.exists() and datei.exists()


def test_konfigurierte_fristen_gelten(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    kurz, lang = wortlaut(wurzel, uhr, 3), wortlaut(wurzel, uhr, 2)
    version = lauf_ordner(wurzel, uhr, "versionen", 11)
    korb = lauf_ordner(wurzel, uhr, "papierkorb", 11)
    job(wurzel, uhr, wortlaut_tage=2, versionen_tage=10, papierkorb_tage=60).taeglich()
    assert not kurz.exists() and lang.exists() and not version.exists() and korb.exists()


def test_vorgaben_stehen_in_der_konfiguration():
    a = lade().gedaechtnis_ki.aufbewahrung
    assert (a.wortlaut_tage, a.versionen_tage, a.versionen_laeufe, a.papierkorb_tage) == (7, 30, 200, 30)


def test_konfiguration_nimmt_null_und_lehnt_werte_ausserhalb_der_grenzen_ab(tmp_path):
    (tmp_path / "gedaechtnis_ki.yaml").write_text("aufbewahrung:\n  wortlaut_tage: 0\n  versionen_laeufe: 50\n",
                                                  encoding="utf-8")
    a = lade(tmp_path).gedaechtnis_ki.aufbewahrung
    assert a.wortlaut_tage == 0 and a.versionen_laeufe == 50 and a.versionen_tage == 30
    for yaml in ("wortlaut_tage: -1", "papierkorb_tage: 5000", "versionen_tage: 0.5", "versionen_laeufe: 3",
                 "wortlaut_tage: true", "wortlaut_tage: 400"):
        (tmp_path / "gedaechtnis_ki.yaml").write_text(f"aufbewahrung:\n  {yaml}\n", encoding="utf-8")
        konf = lade(tmp_path)
        assert konf.gedaechtnis_ki.aufbewahrung == KiAufbewahrung(), yaml  # verworfen, Vorgabe gilt
        assert konf.warnungen, yaml


# ── Index ───────────────────────────────────────────────────────────────────────────────────────────────

def test_suchindex_wird_abgeglichen(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)
    neu = wortlaut(wurzel, uhr, 1)
    verlauf = Verlauf(wurzel, uhr)
    verlauf.suchen("Hallo")  # baut den Index auf, beide Tage sind darin
    import sqlite3
    namen = lambda: {n for (n,) in sqlite3.connect(wurzel / "index.sqlite").execute("SELECT name FROM quellen")}  # noqa: E731
    assert namen() == {f"w:{alt.stem}", f"w:{neu.stem}"}
    job(wurzel, uhr).taeglich()
    assert namen() == {f"w:{neu.stem}"}


def test_zusaetzliche_indizes_werden_abgeglichen(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    aufrufe = []
    Aufbewahrung(wurzel, uhr, gleiche_ab=(lambda: aufrufe.append(1),)).taeglich()
    assert aufrufe == [1]


# ── Sperre, ein Lauf je Tag, Nachholen ──────────────────────────────────────────────────────────────────

def test_wartet_auf_gehaltene_schreibsperre_und_laeuft_danach(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)
    a = job(wurzel, uhr)
    with schreibsperre(wurzel):
        assert a.taeglich(frist=0.1) is False
        assert alt.exists()  # nichts parallel zu einem Schreiblauf oder zur Sicherung
    assert Schreiber(wurzel, uhr).stand_wert("aufbewahrung") is None  # nicht als erledigt vermerkt
    assert a.taeglich(frist=0.1) is True and not alt.exists()


def test_hoechstens_ein_lauf_je_tag_und_ausgefallene_tage_werden_nachgeholt(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    a = job(wurzel, uhr)
    assert a.taeglich() is True
    spaeter = wortlaut(wurzel, uhr, 9)
    assert a.taeglich() is False and spaeter.exists()  # heute schon gelaufen
    stand = json.loads((wurzel / "brain" / ".gk" / "stand.json").read_text(encoding="utf-8"))
    assert stand["aufbewahrung"]["tag"] == "2026-12-17"
    uhr.vorspulen(3 * 86400)  # drei Tage ohne Lauf
    assert a.taeglich() is True and not spaeter.exists()
    assert a.taeglich() is False


def test_stand_json_behaelt_die_anderen_schluessel(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    s = Schreiber(wurzel, uhr)
    s.stand_setze("themenpflege", {"tag": "2026-12-16"})
    job(wurzel, uhr).taeglich()
    assert s.stand_wert("themenpflege") == {"tag": "2026-12-16"}


# ── Arbeiter und Kern ───────────────────────────────────────────────────────────────────────────────────

def test_arbeiter_fuehrt_den_auftrag_ohne_modell_aus(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)

    def kein_modell(_auftrag):
        raise AssertionError("die Aufbewahrung braucht kein Modell")

    arbeiter = Arbeiter(wurzel, uhr, kein_modell, aufbewahrung=KiAufbewahrung())
    arbeiter.lauf_einmal()
    assert not alt.exists()
    assert Schreiber(wurzel, uhr).stand_wert("aufbewahrung") == {"tag": "2026-12-17"}


def test_arbeiter_fuehrt_auch_bei_notbremse_aus(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)
    arbeiter = Arbeiter(wurzel, uhr, fake_planer)
    arbeiter._notbremse.aktiv = lambda: True  # type: ignore[method-assign]
    arbeiter._notbremse.melde_einmal = lambda: False  # type: ignore[method-assign]
    arbeiter.lauf_einmal()
    assert not alt.exists()


def test_kern_uebernimmt_den_auftrag_wenn_der_arbeiter_aus_ist(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)
    g = Gedaechtnis(wurzel, uhr, aufbewahrung=Aufbewahrung(wurzel, uhr))  # ohne Auftragsordner = kein Arbeiter
    g.gk_pflege()
    assert not alt.exists()


def test_kern_laesst_den_dialog_nicht_an_der_sperre_haengen(tmp_path, monkeypatch):
    monkeypatch.setattr("jarvis.core.gedaechtnis.DIALOG_FRIST_S", 0.1)
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    alt = wortlaut(wurzel, uhr, 9)
    g = Gedaechtnis(wurzel, uhr, aufbewahrung=Aufbewahrung(wurzel, uhr))
    with schreibsperre(wurzel):
        g.gk_pflege()  # kehrt nach der kurzen Frist zurück
        assert alt.exists()
    g.gk_pflege()
    assert not alt.exists()


# ── Sicherung ───────────────────────────────────────────────────────────────────────────────────────────

def test_sicherung_enthaelt_nie_index_arbeitszustand_und_wortlaut(tmp_path):
    wurzel, ziel = tmp_path / "daten", tmp_path / "ziel"
    uhr = SimulierteUhr(START)
    wortlaut(wurzel, uhr, 1)
    lauf_ordner(wurzel, uhr, "versionen", 1)
    lauf_ordner(wurzel, uhr, "papierkorb", 1)
    (wurzel / "brain" / ".gk" / "journal").mkdir(parents=True, exist_ok=True)
    (wurzel / "brain" / ".gk" / "journal" / "2026-12-17.jsonl").write_text("{}\n", encoding="utf-8")
    (wurzel / "brain" / ".obsidian").mkdir(parents=True)
    (wurzel / "brain" / ".obsidian" / "workspace.json").write_text("{}", encoding="utf-8")
    (wurzel / "brain" / ".obsidian" / "app.json").write_text("{}", encoding="utf-8")
    (wurzel / "gk" / "auftraege").mkdir(parents=True)
    (wurzel / "gk" / "auftraege" / "a.json").write_text("{}", encoding="utf-8")
    (wurzel / "ausgabe").mkdir()
    (wurzel / "ausgabe" / "journal.jsonl").write_text("{}\n", encoding="utf-8")
    (wurzel / "index.sqlite").write_bytes(b"x")
    ziel.mkdir()
    stand = sicherung.sichere(wurzel, ziel, datetime(2026, 12, 18, 3))
    dateien = {str(p.relative_to(stand)) for p in stand.rglob("*") if p.is_file()}
    assert "ausgabe/journal.jsonl" in dateien and "brain/.gk/journal/2026-12-17.jsonl" in dateien
    assert "brain/.obsidian/app.json" in dateien
    assert not [d for d in dateien if d.startswith(("gk/", "wortlaut/", "brain/.gk/versionen", "brain/.gk/papierkorb"))]
    assert "index.sqlite" not in dateien and "brain/.obsidian/workspace.json" not in dateien
    assert not [d for d in dateien if "sperre" in d or "wortlaut" in d]


# ── Journal bleibt unbegrenzt, ab 50 MB ein einmaliger Hinweis ─────────────────────────────────────────

def _grosses_journal(wurzel, groesse):
    ordner = wurzel / "brain" / ".gk" / "journal"
    ordner.mkdir(parents=True, exist_ok=True)
    datei = ordner / "2026-01-01.jsonl"
    datei.write_text("", encoding="utf-8")
    os.truncate(datei, groesse)  # spärlich: belegt kaum Platz
    return datei


def test_grosses_journal_wird_nie_geloescht_und_meldet_einmal(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    datei = _grosses_journal(wurzel, JOURNAL_GRENZE_BYTES + 1)
    meldungen = []
    a = Aufbewahrung(wurzel, uhr, melde=meldungen.append)
    uhr.vorspulen(400 * 86400)
    a.taeglich()
    uhr.vorspulen(86400)
    a.taeglich()
    assert datei.exists() and datei.stat().st_size == JOURNAL_GRENZE_BYTES + 1
    assert len(meldungen) == 1 and "Journal" in meldungen[0] and "50" in meldungen[0]


def test_kleines_journal_meldet_nichts(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    _grosses_journal(wurzel, JOURNAL_GRENZE_BYTES)  # genau 50 MB: noch kein Hinweis
    meldungen = []
    Aufbewahrung(wurzel, uhr, melde=meldungen.append).taeglich()
    assert meldungen == []


def test_hinweis_des_kerns_erscheint_in_gk_hinweise(tmp_path):
    uhr, wurzel = uhr_und_wurzel(tmp_path)
    _grosses_journal(wurzel, JOURNAL_GRENZE_BYTES + 1)
    g = Gedaechtnis(wurzel, uhr, aufbewahrung=Aufbewahrung(wurzel, uhr))
    g.gk_pflege()
    assert len(g.gk_hinweise()) == 1 and g.gk_hinweise() == []
