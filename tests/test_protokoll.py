"""TASK-028 / SWR-MEM-007: Anfrageprotokoll, ein Eintrag je Anfrage."""

from __future__ import annotations

import json
from datetime import timedelta

from jarvis.core.ports import Anfrage
from jarvis.core.protokoll import Anfrageprotokoll
from jarvis.model.port import Abbruchsignal
from jarvis.sec.schwaerzung import Schwaerzer
from tests.fakes import FehlerAntwort
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_orchestrator import KONF, bauen, gueltig, marke


def eintraege(wurzel):
    zeilen = []
    for datei in sorted((wurzel / "protokoll").glob("*.jsonl")):
        zeilen += [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines()]
    return zeilen


def frage(o, text):
    return list(o.bearbeite(Anfrage(text), Abbruchsignal()))


def test_mem007_jede_anfrage_erzeugt_genau_einen_eintrag_mit_den_feldern(tmp_path):
    p = Anfrageprotokoll(tmp_path, SimulierteUhr(START), preise=KONF.preise)
    o, *_ = bauen(gueltig("Antwort."), protokoll=p)
    frage(o, "Wie spät ist es?")
    frage(o, "Jarvis stopp")  # Befehl
    e = eintraege(tmp_path)
    assert [x["weg"] for x in e] == ["modell", "befehl"]
    m = e[0]
    assert m["art"] == "anfrage" and m["ergebnis"] == "ok" and m["kategorie"] == "dialog"
    assert m["modell"].startswith("ebene_1 (") and m["tokens"]["ausgabe"] == 20 and m["kosten_status"] == "geschaetzt"
    assert m["kosten_usd"] > 0 and m["dauer_ms"]["gesamt"] >= 0 and m["eskaliert_von"] is None
    assert "Wie spät" not in json.dumps(m) and "Antwort." not in json.dumps(m)  # kein Inhalt


def test_eskalation_fehler_und_offline_werden_vermerkt(tmp_path):
    p = Anfrageprotokoll(tmp_path, SimulierteUhr(START), preise=KONF.preise)
    o, *_ = bauen(marke("ebene_2"), gueltig("Besser."), FehlerAntwort("offline"), protokoll=p)
    frage(o, "Schwere Frage")
    frage(o, "Noch eine")
    e = eintraege(tmp_path)
    assert e[0]["eskaliert_von"] == "ebene_1" and e[0]["modell"].startswith("ebene_2")
    assert e[1]["weg"] == "offline_meldung" and e[1]["ergebnis"] == "fehler:offline"


def test_nach_acht_tagen_sind_eintraege_geloescht(tmp_path):
    uhr = SimulierteUhr(START)
    p = Anfrageprotokoll(tmp_path, uhr)
    p.schreibe(weg="befehl", ergebnis="ok")
    uhr.vorspulen(timedelta(days=8))
    p.schreibe(weg="befehl", ergebnis="ok")
    assert len(list((tmp_path / "protokoll").glob("*.jsonl"))) == 1


def test_a9_testschluessel_steht_nicht_im_protokoll(tmp_path):
    schluessel = "sk-" + "ant-" + "test-0123456789abcdefghij"
    s = Schwaerzer()
    s.registriere(schluessel)
    Anfrageprotokoll(tmp_path, SimulierteUhr(START), s).schreibe(weg="modell", ergebnis=f"fehler:{schluessel}")
    for datei in tmp_path.rglob("*"):
        if datei.is_file():
            assert schluessel not in datei.read_text(encoding="utf-8")


def test_abgebrochene_anfrage_schreibt_trotzdem_einen_eintrag(tmp_path):
    p = Anfrageprotokoll(tmp_path, SimulierteUhr(START))
    o, *_ = bauen(gueltig("Erster Satz. Zweiter Satz."), protokoll=p)
    abbruch = Abbruchsignal()
    erzeuger = o.bearbeite(Anfrage("Frage"), abbruch)
    next(erzeuger)
    abbruch.abbrechen() if hasattr(abbruch, "abbrechen") else None
    erzeuger.close()
    assert len(eintraege(tmp_path)) == 1
