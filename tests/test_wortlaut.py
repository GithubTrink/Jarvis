"""TASK-113: Wortlaut mit Kennungen, Abschnitten, Tags und Art (Konzept §8.5); rückwärts lesbar, Ablage `wortlaut/`."""

from __future__ import annotations

import json
from datetime import timedelta

from jarvis import pfade
from jarvis.core.ports import Anfrage
from jarvis.core.verlauf import Verlauf
from jarvis.model.port import Abbruchsignal
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_orchestrator import bauen, gueltig

TAG = START.date().isoformat()


def zeilen(wurzel, datum=TAG):
    datei = wurzel / "wortlaut" / f"{datum}.jsonl"
    return [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines()]


# --- Kriterium 1: id, abschnitt, zu, art, tags, tags_quelle ---------------------------------------------------------


def test_ids_sind_je_tag_fortlaufend_vierstellig_und_eindeutig(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    ids = [v.protokolliere("user", f"Frage {i}") for i in range(12)]
    assert ids[:3] == [f"{TAG}-0001", f"{TAG}-0002", f"{TAG}-0003"]
    assert len(set(ids)) == 12
    assert [z["id"] for z in zeilen(tmp_path)] == ids


def test_ids_werden_nach_neustart_durch_lesen_der_letzten_zeile_fortgesetzt(tmp_path):
    uhr = SimulierteUhr(START)
    Verlauf(tmp_path, uhr).protokolliere("user", "eins")
    Verlauf(tmp_path, uhr).protokolliere("assistant", "zwei")
    neu = Verlauf(tmp_path, uhr)  # dritter Start
    assert neu.protokolliere("user", "drei") == f"{TAG}-0003"
    assert [z["id"] for z in zeilen(tmp_path)] == [f"{TAG}-000{i}" for i in (1, 2, 3)]


def test_neuer_tag_beginnt_wieder_bei_eins(tmp_path):
    uhr = SimulierteUhr(START)
    v = Verlauf(tmp_path, uhr)
    v.protokolliere("user", "heute")
    uhr.vorspulen(timedelta(days=1))
    morgen = (START + timedelta(days=1)).date().isoformat()
    assert v.protokolliere("user", "morgen") == f"{morgen}-0001"


def test_abschnitt_wechselt_nur_mit_neuer_abschnitt_und_ueberlebt_den_neustart(tmp_path):
    uhr = SimulierteUhr(START)
    v = Verlauf(tmp_path, uhr)
    assert v.neuer_abschnitt() == f"{TAG}-01"  # nichts geschrieben: kein Sprung
    v.protokolliere("user", "a")
    v.protokolliere("assistant", "b")
    assert v.neuer_abschnitt() == f"{TAG}-02"
    assert v.neuer_abschnitt() == f"{TAG}-02"  # noch leer: kein weiterer Sprung
    v.protokolliere("user", "c")
    assert [z["abschnitt"] for z in zeilen(tmp_path)] == [f"{TAG}-01", f"{TAG}-01", f"{TAG}-02"]
    neu = Verlauf(tmp_path, uhr)
    neu.protokolliere("user", "d")
    assert zeilen(tmp_path)[-1]["abschnitt"] == f"{TAG}-02"
    assert neu.neuer_abschnitt() == f"{TAG}-03"


def test_antwort_traegt_zu_art_thema_tags_und_tags_quelle(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    u = v.protokolliere("user", "Wie richte ich einen Cronjob ein?")
    a = v.protokolliere("assistant", "Mit crontab -e.", zu=u, art="frage", thema="Cronjob",
                        tags=["technik/linux", "cronjob"], tags_quelle="modell")
    user, antwort = zeilen(tmp_path)
    assert antwort["id"] == a and antwort["zu"] == u
    assert (antwort["art"], antwort["thema"]) == ("frage", "Cronjob")
    assert antwort["tags"] == ["technik/linux", "cronjob"] and antwort["tags_quelle"] == "modell"
    assert "tags" not in user and "zu" not in user and "art" not in user


def test_tags_quelle_nur_aus_der_festen_liste(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    v.protokolliere("assistant", "x", tags=["a-b"], tags_quelle="modell")
    v.protokolliere("assistant", "y", tags=["a-b"], tags_quelle="lokal")
    v.protokolliere("assistant", "z", tags=["a-b"], tags_quelle="befehl")
    v.protokolliere("assistant", "w", tags=["a-b"], tags_quelle="irgendwas")
    assert [z.get("tags_quelle") for z in zeilen(tmp_path)] == ["modell", "lokal", "befehl", None]
    assert "tags" not in zeilen(tmp_path)[-1]  # ohne gültige Quelle keine Tags


def test_aufraeumen_im_orchestrator_beginnt_einen_neuen_abschnitt(tmp_path):
    from jarvis.core.gedaechtnis import Gedaechtnis

    uhr = SimulierteUhr(START)
    v = Verlauf(tmp_path, uhr)
    g = Gedaechtnis(tmp_path, uhr, lambda t: "Es ging um etwas.")
    o, *_ = bauen(gueltig("Es ist zehn."), gueltig("Gleich elf."), verlauf=v, gedaechtnis=g)
    list(o.bearbeite(Anfrage("Wie spät ist es?"), Abbruchsignal()))
    uhr.vorspulen(timedelta(seconds=g.e.pause_s + 1))
    assert o.pflege() is True
    list(o.bearbeite(Anfrage("Und jetzt?"), Abbruchsignal()))
    assert [z["abschnitt"] for z in zeilen(tmp_path)] == [f"{TAG}-01"] * 2 + [f"{TAG}-02"] * 2


# --- Kriterium 2: rückwärts lesbar, nur anhängen ---------------------------------------------------------------------


def test_altbestand_ohne_neue_felder_wird_gelesen_und_nie_umgeschrieben(tmp_path):
    uhr = SimulierteUhr(START)
    ordner = tmp_path / "wortlaut"
    ordner.mkdir()
    alt = ('{"ts": "2026-12-18T09:00:00+01:00", "rolle": "user", "text": "Alte Frage"}\n'
           '{"ts": "2026-12-18T09:00:02+01:00", "rolle": "assistant", "text": "Alte Antwort"}\n')
    datei = ordner / f"{TAG}.jsonl"
    datei.write_text(alt, encoding="utf-8")
    v = Verlauf(tmp_path, uhr)
    markdown, _ = v.zeigen("heute")
    assert "Alte Frage" in markdown and "Alte Antwort" in markdown
    neu = v.protokolliere("user", "Neue Frage", tags=["a-b"], tags_quelle="lokal")
    inhalt = datei.read_text(encoding="utf-8")
    assert inhalt.startswith(alt)  # bestehende Zeilen unverändert, nur angehängt
    assert neu == f"{TAG}-0001"  # Altzeilen ohne id zählen nicht
    assert "Neue Frage" in v.zeigen("heute")[0]


# --- Kriterium 3: Anzeige und Suche geben die Felder nie aus -------------------------------------------------------


def test_zeigen_und_suchen_geben_die_metadaten_nie_aus(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    u = v.protokolliere("user", "Wie richte ich einen Cronjob ein?")
    v.protokolliere("assistant", "Mit crontab bearbeiten.", zu=u, art="frage", tags=["geheimtag", "technik/zwerg"],
                    tags_quelle="modell")
    markdown, sprech = v.zeigen("heute")
    such_markdown, such_sprech = v.suchen("Cronjob")
    for text in (markdown, sprech, such_markdown, such_sprech):
        for verboten in ("geheimtag", "technik/zwerg", f"{TAG}-0001", f"{TAG}-0002", f"{TAG}-01", "tags_quelle",
                         '"zu"', "abschnitt"):
            assert verboten not in text
    assert "Cronjob" in markdown and "Cronjob" in such_markdown


def test_tags_sind_nicht_suchbar(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    v.protokolliere("assistant", "Es gibt Kaffee.", tags=["nurimtag"], tags_quelle="modell")
    assert v.suchen("nurimtag")[1] == "Dazu habe ich nichts gefunden."


# --- Kriterium 4: Befehle bekommen feste Tags --------------------------------------------------------------------


def test_befehl_ohne_modell_bekommt_feste_tags_aus_der_befehlskonfiguration(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    o, fake, *_ = bauen(verlauf=v)
    list(o.bearbeite(Anfrage("lauter"), Abbruchsignal()))
    assert fake.aufrufe == 0  # ohne Modellaufruf
    (zeile,) = zeilen(tmp_path)
    assert zeile["text"] == "lauter" and zeile["rolle"] == "user"
    assert zeile["art"] == "befehl" and zeile["tags"] == ["befehl/lauter"] and zeile["tags_quelle"] == "befehl"


def test_befehlsname_mit_unterstrich_wird_zum_tag_mit_bindestrich(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    o, *_ = bauen(verlauf=v)
    list(o.bearbeite(Anfrage("Anzeige schließen"), Abbruchsignal()))
    assert zeilen(tmp_path)[0]["tags"] == ["befehl/anzeige-schliessen"]


def test_aeusserung_ohne_antwort_bleibt_ohne_tags(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    v.protokolliere("user", "Abgebrochene Frage")
    (zeile,) = zeilen(tmp_path)
    assert "tags" not in zeile and "tags_quelle" not in zeile


def test_modellantwort_wird_mit_zu_und_gemeinsamem_abschnitt_protokolliert(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    o, *_ = bauen(gueltig("Es ist zehn."), verlauf=v)
    list(o.bearbeite(Anfrage("Wie spät ist es?"), Abbruchsignal()))
    user, antwort = zeilen(tmp_path)
    assert antwort["zu"] == user["id"] and antwort["abschnitt"] == user["abschnitt"]


# --- Kriterium 5: Ablage unter wortlaut/, Übernahme alter Dateien ---------------------------------------------------


def test_wortlaut_liegt_ausserhalb_von_verlauf_und_folgt_jarvis_home(tmp_path):
    wurzel = pfade.jarvis_home()
    v = Verlauf(wurzel, SimulierteUhr(START))
    v.protokolliere("user", "Hallo")
    assert (wurzel / "wortlaut" / f"{TAG}.jsonl").is_file()
    assert not (wurzel / "verlauf" / "wortlaut").exists()


def test_uebernahme_alter_dateien_ist_idempotent_und_ueberschreibt_nichts(tmp_path):
    alt = tmp_path / "verlauf" / "wortlaut"
    alt.mkdir(parents=True)
    (alt / "2026-12-16.jsonl").write_text('{"rolle": "user", "text": "vorgestern"}\n', encoding="utf-8")
    (alt / "2026-12-17.jsonl").write_text('{"rolle": "user", "text": "alt gestern"}\n', encoding="utf-8")
    neu = tmp_path / "wortlaut"
    neu.mkdir()
    (neu / "2026-12-17.jsonl").write_text('{"rolle": "user", "text": "neu gestern"}\n', encoding="utf-8")
    uhr = SimulierteUhr(START)
    Verlauf(tmp_path, uhr)
    assert (neu / "2026-12-16.jsonl").read_text(encoding="utf-8") == '{"rolle": "user", "text": "vorgestern"}\n'
    assert "neu gestern" in (neu / "2026-12-17.jsonl").read_text(encoding="utf-8")  # nichts überschrieben
    assert (alt / "2026-12-17.jsonl").exists()  # kollidierende Datei bleibt liegen
    Verlauf(tmp_path, uhr)  # zweiter Start ändert nichts
    assert sorted(p.name for p in neu.iterdir()) == ["2026-12-16.jsonl", "2026-12-17.jsonl"]
    assert "vorgestern" in Verlauf(tmp_path, uhr).zeigen("woche")[0]


def test_alter_ordner_ohne_kollision_wird_leer_entfernt(tmp_path):
    alt = tmp_path / "verlauf" / "wortlaut"
    alt.mkdir(parents=True)
    (alt / "2026-12-16.jsonl").write_text("{}\n", encoding="utf-8")
    Verlauf(tmp_path, SimulierteUhr(START))
    assert not alt.exists() and (tmp_path / "wortlaut" / "2026-12-16.jsonl").is_file()


# --- Kriterium 6: Schwärzung und Rechte unverändert; kein Geheimnis in Tags -----------------------------------------


def test_schwaerzung_wirkt_auf_text_und_thema_des_wortlauts(tmp_path):
    schluessel = "sk-" + "ant-" + "test-0123456789abcdefghij"
    s = Schwaerzer()
    s.registriere(schluessel)
    v = Verlauf(tmp_path, SimulierteUhr(START), s)
    v.protokolliere("assistant", f"Schlüssel {schluessel}", thema=f"Thema {schluessel}", tags=["a-b"],
                    tags_quelle="modell")
    for datei in tmp_path.rglob("*"):
        if datei.is_file():
            assert schluessel not in datei.read_text(encoding="utf-8", errors="ignore")


def test_wortlaut_wird_nie_gesichert(tmp_path):
    from datetime import datetime

    from jarvis import sicherung

    Verlauf(tmp_path / "daten", SimulierteUhr(START)).protokolliere("user", "geheim")
    (tmp_path / "daten" / "memory").mkdir()
    (tmp_path / "daten" / "memory" / "MEMORY.md").write_text("x\n", encoding="utf-8")
    ziel = tmp_path / "ziel"
    ziel.mkdir()
    stand = sicherung.sichere(tmp_path / "daten", ziel, datetime(2026, 12, 18, 3))
    assert not any("wortlaut" in str(p.relative_to(stand)) for p in stand.rglob("*"))


def test_konfigurierte_tags_eines_befehls_ersetzen_den_vorgabenamen(tmp_path):
    from dataclasses import replace

    from jarvis.config.schema import Befehl
    from tests.test_orchestrator import KONF

    befehle = dict(KONF.befehle.befehle)
    befehle["lauter"] = Befehl(woerter=("lauter",), tags=("technik/audio", "lautstaerke"))
    konf = replace(KONF.befehle, befehle=befehle)
    from jarvis.core.antwortmodus import Antwortmodus
    from jarvis.core.befehle import Befehlssatz
    from tests.fakes import FakeSprecher

    satz = Befehlssatz(konf, Antwortmodus(KONF.antwort), FakeSprecher(), lambda inhalt: True)
    assert satz.tags_fuer("lauter") == ["technik/audio", "lautstaerke"]
    assert satz.tags_fuer("leiser") == ["befehl/leiser"]
