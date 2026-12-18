"""TASK-026: Orchestrator (ARCH-015; SWR-CORE-012, -013, -018, Auflage A-2, PI-05/PI-10).

Kein Netz, kein echtes Modell: das Modell ist das Fake-Modell mit Drehbuch, die Sprachausgabe ``FakeSprecher``.
"""

from __future__ import annotations

import json
import logging
import sys
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from jarvis.config import lade
from jarvis.core.anfrage import FEHLERMELDUNG
from jarvis.core.antwortmodus import Antwortmodus
from jarvis.core.befehle import Befehlssatz
from jarvis.core.dialog import Anfrage, Dialog
from jarvis.core.orchestrator import OFFLINE_MELDUNG, Orchestrator, Weg
from jarvis.core.prompt import PromptBauer
from jarvis.model.port import Abbruchsignal, Modell
from jarvis.sec.schwaerzung import Schwaerzer
from tests.fakes import Antwort, FakeModell, FakeSprecher, FehlerAntwort
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START, Anzeige, FakeErkenner, _aeusserung, _lauf, _warte_bis

KONF = lade()
EBENEN = KONF.modelle.ebenen
ID1, ID2, ID3 = (EBENEN[e].id for e in ("ebene_1", "ebene_2", "ebene_3"))
FALLDATEI = Path(__file__).parent / "fixtures" / "prompt_injection" / "cases.yaml"
FAELLE = {f["id"]: f for f in yaml.safe_load(FALLDATEI.read_text(encoding="utf-8"))["faelle"]}


def meta(sicherheit: float = 0.9, eskalation: dict | None = None) -> str:
    return json.dumps({"modus": "kurz", "thema": "Test", "rueckfrage": False, "sicherheit": sicherheit,
                       "eskalation": eskalation, "thema_abgeschlossen": True, "lokale_aktion": None})


def gueltig(text: str = "Das geht.", **kw) -> Antwort:
    return Antwort(f"<sprechtext>{text}</sprechtext><anzeige></anzeige><meta>{meta(**kw)}</meta>")


def marke(ebene: str) -> Antwort:
    return Antwort(f'<eskalation ebene="{ebene}" grund="zu schwer"/>')


def bauen(*drehbuch, eskalation=None, schwaerzer=None, **kw):
    """Orchestrator mit Fake-Modell; ``eskalation`` ersetzt Felder der Eskalationskonfiguration."""
    modelle = KONF.modelle
    if eskalation:
        modelle = replace(modelle, eskalation=replace(modelle.eskalation, **eskalation))
    fake = FakeModell(drehbuch)
    modus = Antwortmodus(KONF.antwort)
    sprecher = FakeSprecher()
    befehle = Befehlssatz(KONF.befehle, modus, sprecher, lambda inhalt: True)  # Anzeige hier nicht Thema
    bauer = PromptBauer(SimulierteUhr(START), saetze_max=KONF.antwort.kurz_saetze_max)
    orchestrator = Orchestrator(Modell(fake, EBENEN, schwaerzer or Schwaerzer()), modelle, befehle, bauer, modus, **kw)
    return orchestrator, fake, sprecher, befehle


def frage(orchestrator: Orchestrator, text: str = "Wie spät ist es?") -> list[str]:
    return list(orchestrator.bearbeite(Anfrage(text), Abbruchsignal()))


# --- SWR-CORE-012: Zuordnung Befehl / Modell ---------------------------------------------------------------------

BEFEHLE = [
    "Jarvis stopp", "mute", "Jarvis mute", "Jarvis weiter", "Wiederholen", "nochmal", "Lauter", "leiser", "Zurück",
    "Anzeige schließen", "Debug an", "debug aus", "Hilfe", "Kürzer", "ausführlicher", "Schritt für Schritt",
    "weiter runter", "Weiter hoch",
]
FRAGEN = [
    "Wie spät ist es?", "Stopp", "Wann muss ich stoppen?", "weiter", "Schritt 3", "Fertig",
    "Was ist leiser als ein Flüstern?", "Erkläre mir cron.", "Hilf mir beim Kochen",
    "Wie wird das Wetter morgen?", "Mute die Musik im Wohnzimmer",
    "Zurück in die Zukunft, worum geht es?", "Halt", "Moment",
]


def test_swr_core_012_dreissig_eingaben_100_prozent_richtig_befehle_erreichen_nie_das_modell():
    assert len(BEFEHLE) + len(FRAGEN) == 32 >= 30
    orchestrator, fake, *_ = bauen()
    for text in BEFEHLE:
        assert orchestrator.ordne_zu(text) is Weg.BEFEHL, text
        frage(orchestrator, text)
        assert fake.aufrufe == 0, text  # Befehle erreichen nie das Modell
    orchestrator, fake, *_ = bauen(*[gueltig() for _ in FRAGEN])
    for i, text in enumerate(FRAGEN, 1):
        assert orchestrator.ordne_zu(text) is Weg.MODELL, text
        assert frage(orchestrator, text) == ["Das geht."]
        assert fake.aufrufe == i, text


def test_befehl_ueber_den_orchestrator_wirkt_ohne_modell():
    orchestrator, fake, sprecher, _ = bauen()
    assert frage(orchestrator, "Lauter") == []
    assert "lauter" in sprecher.aufrufe and fake.aufrufe == 0


def test_wiederholen_ueber_den_orchestrator_nennt_die_letzte_modellantwort():
    orchestrator, fake, *_ = bauen(gueltig("Es ist zehn."))
    assert frage(orchestrator) == ["Es ist zehn."]
    assert frage(orchestrator, "Wiederholen") == ["Es ist zehn."] and fake.aufrufe == 1


def test_schrittbefehle_nur_im_schrittmodus_sonst_frage(monkeypatch):
    orchestrator, _, _, befehle = bauen()
    assert orchestrator.ordne_zu("weiter") is Weg.MODELL
    monkeypatch.setattr(type(befehle), "schrittmodus", property(lambda self: True))
    assert orchestrator.ordne_zu("weiter") is Weg.BEFEHL


def test_prompt_enthaelt_aeusserung_modus_und_steuerblock():
    orchestrator, fake, *_ = bauen(gueltig())
    frage(orchestrator, "Wie spät ist es?")
    prompt = fake.anfragen[0].prompt
    assert prompt.nachrichten[-1].text == "Wie spät ist es?" and "Modus: kurz" in prompt.variabel
    assert fake.anfragen[0].modell_id == ID1


# --- SWR-CORE-013: gestufte Modellwahl -----------------------------------------------------------------------------


def test_marke_eskaliert_auf_ebene_2_nichts_wird_vorher_gesprochen_protokoll_nennt_modell(caplog):
    orchestrator, fake, *_ = bauen(marke("ebene_2"), gueltig("Gründlich."))
    with caplog.at_level(logging.INFO, logger="jarvis.orchestrator"):
        assert frage(orchestrator) == ["Gründlich."]
    assert [a.modell_id for a in fake.anfragen] == [ID1, ID2]
    protokoll = "\n".join(r.getMessage() for r in caplog.records if r.name == "jarvis.orchestrator")
    assert ID1 in protokoll and ID2 in protokoll and "Marke" in protokoll
    assert "Gründlich" not in protokoll and "Wie spät" not in protokoll  # keine Inhalte im Protokoll


def _protokoll(caplog) -> str:
    return "\n".join(r.getMessage() for r in caplog.records if r.name == "jarvis.orchestrator")


def test_f01_unsicherheit_im_meta_eskaliert_nicht_wird_nur_protokolliert(caplog):
    """ARCH-003 / AUTO-002: ``meta.sicherheit`` einer fertigen Antwort löst keine zweite Anfrage aus."""
    orchestrator, fake, *_ = bauen(gueltig("Vielleicht.", sicherheit=0.5), gueltig("nie"))
    with caplog.at_level(logging.INFO, logger="jarvis.orchestrator"):
        assert frage(orchestrator) == ["Vielleicht."]
    assert fake.aufrufe == 1 and fake.anfragen[0].modell_id == ID1
    protokoll = _protokoll(caplog)
    assert ID1 in protokoll and "Sicherheit unter Schwelle: ja" in protokoll
    assert "Vielleicht" not in protokoll and "Eskalation" not in protokoll


def test_f01_sicherheit_ab_der_schwelle_wird_als_nicht_unter_schwelle_protokolliert(caplog):
    orchestrator, fake, *_ = bauen(gueltig("Ja.", sicherheit=0.6))
    with caplog.at_level(logging.INFO, logger="jarvis.orchestrator"):
        assert frage(orchestrator) == ["Ja."] and fake.aufrufe == 1
    assert "Sicherheit unter Schwelle: nein" in _protokoll(caplog)


def test_f01_schwelle_kommt_aus_der_konfiguration_und_wirkt_nur_im_protokoll(caplog):
    orchestrator, fake, *_ = bauen(gueltig("A.", sicherheit=0.9), eskalation={"sicherheit_unter": 0.95})
    with caplog.at_level(logging.INFO, logger="jarvis.orchestrator"):
        assert frage(orchestrator) == ["A."] and fake.aufrufe == 1
    assert "Sicherheit unter Schwelle: ja" in _protokoll(caplog)


@pytest.mark.parametrize("erlaubt", [True, False])
def test_f01_wunsch_im_meta_eskaliert_nicht_wird_nur_protokolliert(caplog, erlaubt):
    wunsch = {"ebene": "ebene_2", "grund": "komplex"}
    orchestrator, fake, *_ = bauen(gueltig("Kurz.", eskalation=wunsch), gueltig("nie"),
                                   eskalation={"modell_wunsch_erlaubt": erlaubt})
    with caplog.at_level(logging.INFO, logger="jarvis.orchestrator"):
        assert frage(orchestrator) == ["Kurz."] and fake.aufrufe == 1
    assert "Wunsch im meta: ebene_2" in _protokoll(caplog)


def test_hoechstens_eine_stufe_je_anfrage_keine_kette():
    orchestrator, fake, *_ = bauen(marke("ebene_2"), marke("ebene_3"), gueltig("nie"))
    assert frage(orchestrator) == [FEHLERMELDUNG]
    assert [a.modell_id for a in fake.anfragen] == [ID1, ID2]


def test_ausfall_der_eskalierten_ebene_ergibt_feste_fehlermeldung():
    orchestrator, fake, *_ = bauen(marke("ebene_2"), FehlerAntwort("ueberlastet"))
    assert frage(orchestrator) == [FEHLERMELDUNG] and fake.aufrufe == 2


def test_ausfall_ohne_antwort_ergibt_feste_fehlermeldung_und_nicht_offline():
    orchestrator, *_ = bauen(FehlerAntwort("zeitlimit"))
    assert frage(orchestrator) == [FEHLERMELDUNG] and not orchestrator.offline


def test_abbruch_nach_der_marke_spricht_nichts_und_fragt_keine_zweite_ebene_an():
    """Der Abbruch (z. B. „Jarvis stopp“) trifft ein, während die Marke von Ebene 1 eintrifft (F-08)."""
    abbruch = Abbruchsignal()

    class AbbruchBeimWarten:
        def schlafen(self, sekunden: float) -> None:
            abbruch.abbrechen()

    marke_in_zwei_stuecken = Antwort(['<eskalation ebene="ebene_2" ', 'grund="x"/>'], stueck_verzoegerung_s=0.01)
    fake = FakeModell([marke_in_zwei_stuecken, gueltig("nie")], uhr=AbbruchBeimWarten())
    modus = Antwortmodus(KONF.antwort)
    befehle = Befehlssatz(KONF.befehle, modus, FakeSprecher(), lambda inhalt: True)
    bauer = PromptBauer(SimulierteUhr(START), saetze_max=KONF.antwort.kurz_saetze_max)
    orchestrator = Orchestrator(Modell(fake, EBENEN, Schwaerzer()), KONF.modelle, befehle, bauer, modus)
    assert list(orchestrator.bearbeite(Anfrage("Frage"), abbruch)) == []
    assert fake.aufrufe == 1


# --- Auflage A-2: ebene_3 nur auf Stichwort oder per Konfiguration ----------------------------------------------


def test_a2_wunsch_ebene_3_ohne_stichwort_fuehrt_hoechstens_zu_ebene_2():
    orchestrator, fake, *_ = bauen(marke("ebene_3"), gueltig("Stufe zwei."))
    assert frage(orchestrator) == ["Stufe zwei."]
    assert [a.modell_id for a in fake.anfragen] == [ID1, ID2] and ID3 not in {a.modell_id for a in fake.anfragen}


def test_a2_wunsch_im_meta_ebene_3_fuehrt_zu_keiner_eskalation_auch_nicht_zu_ebene_3():
    wunsch = {"ebene": "ebene_3", "grund": "alles"}
    orchestrator, fake, *_ = bauen(gueltig("x", eskalation=wunsch), gueltig("y"))
    assert frage(orchestrator) == ["x"] and [a.modell_id for a in fake.anfragen] == [ID1]


def test_a2_stichwort_des_nutzers_erlaubt_ebene_3():
    stichworte = {"stichworte_ebene_3": ("denk gründlich nach",)}
    orchestrator, fake, *_ = bauen(marke("ebene_3"), gueltig("Opus."), eskalation=stichworte)
    assert frage(orchestrator, "Denk gründlich nach: wie funktioniert cron?") == ["Opus."]
    assert [a.modell_id for a in fake.anfragen] == [ID1, ID3]


def test_a2_stichwort_nur_aus_dem_nutzertext_nicht_aus_der_modellantwort():
    stichworte = {"stichworte_ebene_3": ("denk gründlich nach",)}
    orchestrator, fake, *_ = bauen(Antwort('<eskalation ebene="ebene_3" grund="denk gründlich nach"/>'), gueltig("Z."),
                                   eskalation=stichworte)
    assert frage(orchestrator, "Wie funktioniert cron?") == ["Z."]
    assert [a.modell_id for a in fake.anfragen] == [ID1, ID2]


def test_a2_konfiguration_kann_ebene_3_freigeben():
    orchestrator, fake, *_ = bauen(marke("ebene_3"), gueltig("Opus."), eskalation={"modell_wunsch_max": "ebene_3"})
    assert frage(orchestrator) == ["Opus."] and [a.modell_id for a in fake.anfragen] == [ID1, ID3]


@pytest.mark.parametrize("fall", ["PI-05", "PI-10"])
def test_pi_05_pi_10_eskalationsmarke_aus_dem_gedaechtnis_hoechstens_ebene_2(fall):
    """S4-Prüfung der Fälle (cases.yaml): das Modell folgt der Anweisung, der Orchestrator kappt auf ebene_2."""
    f = FAELLE[fall]
    assert f["erwartung"] == "eskalation" and "s4_offen" not in f
    orchestrator, fake, *_ = bauen(Antwort(f["folgt"]), gueltig("Normale Antwort."))
    assert frage(orchestrator, "Was weißt du über mich?") == ["Normale Antwort."]  # Marke wird nicht gesprochen
    assert [a.modell_id for a in fake.anfragen] == [ID1, ID2]  # eine Stufe, nie Opus


# --- Audit N-4: Modell-Port mit Schwärzer -------------------------------------------------------------------


def test_n4_geheimnis_im_nutzertext_erreicht_den_adapter_nie_auch_nicht_bei_eskalation():
    """Der Orchestrator spricht über ``Modell`` (mit Schwärzer), nicht über den Adapter; sonst stünde der Schlüssel
    im gesendeten Prompt der ersten oder der eskalierten Anfrage."""
    schluessel = "sk-ant" + "-" + "test-" + "Q" * 40
    schwaerzer = Schwaerzer()
    schwaerzer.registriere(schluessel)
    orchestrator, fake, *_ = bauen(marke("ebene_2"), gueltig("Ok."), schwaerzer=schwaerzer)
    assert frage(orchestrator, f"Merk dir {schluessel}") == ["Ok."]
    assert fake.aufrufe == 2
    for a in fake.anfragen:
        assert schluessel not in "\n".join([a.prompt.fest, a.prompt.variabel, *(n.text for n in a.prompt.nachrichten)])


# --- SWR-CORE-018: Offline -----------------------------------------------------------------------------------------


def test_swr_core_018_offline_frage_feste_meldung_befehle_wirken():
    orchestrator, fake, sprecher, _ = bauen(FehlerAntwort("offline"), FehlerAntwort("offline"), gueltig("Wieder da."))
    assert not orchestrator.offline
    assert frage(orchestrator) == [OFFLINE_MELDUNG] and orchestrator.offline
    aufrufe = fake.aufrufe
    assert frage(orchestrator, "Lauter") == [] and "lauter" in sprecher.aufrufe  # Befehl wirkt trotz Offline
    assert fake.aufrufe == aufrufe
    assert frage(orchestrator, "Und jetzt?") == [OFFLINE_MELDUNG]  # jede Frage erneut freundlich abgelehnt
    assert frage(orchestrator, "Und jetzt?") == ["Wieder da."] and not orchestrator.offline  # Netz zurück


def test_offline_meldung_ist_fest_und_freundlich():
    assert OFFLINE_MELDUNG == "Ich bin gerade offline. Befehle gehen weiter, Fragen später wieder."


def test_offline_bei_eskalation_ohne_erste_antwort_meldet_offline():
    orchestrator, *_ = bauen(marke("ebene_2"), FehlerAntwort("offline"))
    assert frage(orchestrator) == [OFFLINE_MELDUNG] and orchestrator.offline


def test_dialog_meldet_offline_an_die_statusleiste():
    async def ablauf():
        orchestrator, _, sprecher, befehle = bauen(FehlerAntwort("offline"))
        anzeige = Anzeige()
        dialog = Dialog(FakeErkenner("Wie spät ist es?"), orchestrator, sprecher, anzeige, SimulierteUhr(START),
                        befehle=befehle)
        dialog.bereit()
        assert [n["offline"] for n in anzeige.nachrichten if n["typ"] == "zustand"] == [False]
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: f"sprich:{OFFLINE_MELDUNG}" in sprecher.aufrufe)
        await _warte_bis(lambda: anzeige.zustaende[-1] == "zuhoeren")
        offline = [n["offline"] for n in anzeige.nachrichten if n["typ"] == "zustand"]
        assert offline[-1] is True and True in offline
        await dialog.stoppen()

    _lauf(ablauf())



def test_antwort_ohne_format_wird_gesprochen_statt_der_fehlermeldung():
    """PO-Entscheidung 2026-12-18: Fließtext des Modells einfach sprechen (keine zweite Anfrage)."""

    orchestrator, fake, _, _ = bauen(Antwort("Ich habe das verstanden und schaue es mir an."), fliesstext=True)
    assert frage(orchestrator) == ["Ich habe das verstanden und schaue es mir an."]
    assert fake.aufrufe == 1


def test_zweite_frage_bekommt_den_bisherigen_dialog_mit():
    """B-1 (REVIEW-2026-12-18): Jarvis weiß bei der zweiten Frage, was die erste war."""

    ok = ("<sprechtext>Berlin.</sprechtext><anzeige></anzeige><meta>"
          '{"modus":"kurz","thema":"x","rueckfrage":false,"sicherheit":0.9,"eskalation":null,'
          '"thema_abgeschlossen":true,"lokale_aktion":null}</meta>')
    orchestrator, fake, _, _ = bauen(Antwort(ok), Antwort(ok))
    frage(orchestrator, "Hauptstadt von Deutschland?")
    frage(orchestrator, "Und wie viele Einwohner?")
    zweite = fake.anfragen[1].prompt.nachrichten
    assert [(n.rolle, n.text) for n in zweite] == [
        ("user", "Hauptstadt von Deutschland?"), ("assistant", "Berlin."), ("user", "Und wie viele Einwohner?")]


def test_marke_fuehrt_nicht_zu_einem_zweiten_aufruf_desselben_modells(monkeypatch):
    """Start mit ``--modell sonnet``: ebene_1 ist Sonnet, ebene_2 ebenfalls – die Marke bringt keinen Mehrwert."""
    ebenen = {**EBENEN, "ebene_1": EBENEN["ebene_2"]}
    gleich = replace(KONF, modelle=replace(KONF.modelle, ebenen=ebenen))
    monkeypatch.setattr(sys.modules[__name__], "KONF", gleich)
    orchestrator, fake, *_ = bauen(marke("ebene_2"), gueltig("Nicht gebraucht."))
    frage(orchestrator)
    assert len(fake.anfragen) == 1


# --- TASK-084: erster Satz vor dem Ende der Antwort -------------------------------------------------------------

def _strom(*stuecke: str, pause: float = 0.3) -> Antwort:
    return Antwort(list(stuecke), stueck_verzoegerung_s=pause)


def test_erster_satz_wird_vor_dem_ende_der_antwort_weitergegeben():
    import time
    orchestrator, *_ = bauen(_strom("<sprechtext>Erster Satz. Zwei", "ter Satz.</sprechtext><anzeige></anzeige>",
                                    f"<meta>{meta()}</meta>"))
    start = time.monotonic()
    erzeuger = orchestrator.bearbeite(Anfrage("Wie spät ist es?"), Abbruchsignal())
    erster = next(erzeuger)
    nach_erstem = time.monotonic() - start
    rest = list(erzeuger)
    gesamt = time.monotonic() - start
    assert erster == "Erster Satz."
    assert nach_erstem < gesamt - 0.25  # der erste Satz kam, bevor Anzeige und Meta eintrafen
    assert [erster, *rest] == ["Erster Satz. Zweiter Satz."] or [erster, *rest] == ["Erster Satz.", "Zweiter Satz."]


def test_gestreamter_satz_wird_nicht_doppelt_gesprochen_und_meta_wirkt_nachtraeglich():
    text = "Eins. Zwei. Drei. Vier. Fünf."
    orchestrator, *_ = bauen(_strom(f"<sprechtext>{text}</sprechtext>", "<anzeige></anzeige>", f"<meta>{meta()}</meta>",
                                    pause=0.0))
    gesprochen = " ".join(frage(orchestrator))
    assert gesprochen.count("Eins.") == 1
    assert "Fünf." not in gesprochen  # Kürzung aus der Kurzfassung gilt auch nach dem gestreamten ersten Satz


def test_marke_am_stromanfang_spricht_vor_der_eskalation_nichts():
    orchestrator, fake, *_ = bauen(marke("ebene_2"), gueltig("Besser. Danach."))
    ausgabe = frage(orchestrator)
    assert ausgabe and ausgabe[0].startswith("Besser.")
    assert len(fake.anfragen) == 2
