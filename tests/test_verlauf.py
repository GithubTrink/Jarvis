"""TASK-030: Verlauf, Suche und Tageszusammenfassung (SWR-MEM-004, -006, A-3, SWR-UI-006 Kernseite)."""

from __future__ import annotations

import json
import time
from datetime import timedelta

from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.ports import Anfrage
from jarvis.core.verlauf import Verlauf
from jarvis.model.port import Abbruchsignal
from jarvis.sec.schwaerzung import Schwaerzer
from tests.fakes import Antwort
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_orchestrator import bauen, meta


def aktion(name, **argumente):
    m = json.loads(meta())
    m["lokale_aktion"] = {"name": name, "argumente": argumente}
    return Antwort(f"<sprechtext>Ich schaue nach. Moment.</sprechtext><anzeige></anzeige><meta>{json.dumps(m)}</meta>")


def frage(o, text):
    return list(o.bearbeite(Anfrage(text), Abbruchsignal()))


def test_mem004_wortlaut_nach_tag_acht_geloescht_zusammenfassung_bleibt_und_gestern_liefert_sie(tmp_path):
    uhr = SimulierteUhr(START)
    v = Verlauf(tmp_path, uhr)
    g = Gedaechtnis(tmp_path, uhr, lambda t: "Es ging um das Wetter in Hamburg.")
    v.protokolliere("user", "Wie wird das Wetter?")
    g.aufraeumen([])  # leer: nichts
    from jarvis.core.prompt import Beitrag
    g.aufraeumen([Beitrag("user", "a"), Beitrag("assistant", "b")])
    uhr.vorspulen(timedelta(days=1))
    markdown, sprech = v.zeigen("gestern")
    assert "Wetter in Hamburg" in markdown and "Wetter in Hamburg" in sprech
    assert (tmp_path / "wortlaut" / "2026-12-17.jsonl").exists()  # der Wächter unten ist nur mit Vorbedingung wirksam
    uhr.vorspulen(timedelta(days=7))
    v.protokolliere("user", "heute")
    assert (tmp_path / "wortlaut" / "2026-12-17.jsonl").exists()  # Schreiben löscht nichts mehr (TASK-136, F-01)
    from jarvis.core.aufbewahrung import Aufbewahrung
    Aufbewahrung(tmp_path, uhr, verlauf=v).taeglich()  # die Löschung gehört dem täglichen Auftrag, mit Journal
    assert not (tmp_path / "wortlaut" / "2026-12-17.jsonl").exists()
    assert (tmp_path / "brain" / "verlauf" / "2026" / "2026-12-17.md").exists()


def test_zeitraum_heute_zeigt_den_wortlaut_ohne_zeitraum_folgt_keine_ausfuehrung(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    v.protokolliere("user", "Hallo Jarvis")
    v.protokolliere("assistant", "Hallo!")
    markdown, _ = v.zeigen("heute")
    assert "Hallo Jarvis" in markdown and "Hallo!" in markdown
    assert v.zeigen("") == ("", "Dazu gibt es keinen Verlauf.")
    assert v.zeigen("../../etc")[0] == ""


def test_a3_fts5_sonderzeichen_werden_maskiert_und_es_gibt_keinen_pfad_aus_der_eingabe(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    v.protokolliere("user", "Der Hund heißt Bello")
    for boese in ['" OR 1=1 --', "NEAR(a b)", "Bello*) AND (", "col:text", "../../x", "*", '""']:
        markdown, sprech = v.suchen(boese)  # darf nie eine Ausnahme sein
        assert isinstance(sprech, str)
    assert "Bello" in v.suchen("bello")[0]
    assert not list(tmp_path.glob("../x"))


def test_suche_findet_zusammenfassungen_und_wortlaut_und_reagiert_auf_geaenderte_dateien(tmp_path):
    uhr = SimulierteUhr(START)
    v = Verlauf(tmp_path, uhr)
    (tmp_path / "verlauf").mkdir()
    (tmp_path / "verlauf" / "2026-12-10.md").write_text("# 2026-12-10\nUrlaub in Norwegen geplant.\n", encoding="utf-8")
    v.protokolliere("user", "Wie komme ich nach Oslo?")
    assert "Norwegen" in v.suchen("Norwegen")[0]
    assert "Oslo" in v.suchen("oslo")[0]
    (tmp_path / "verlauf" / "2026-12-10.md").unlink()
    assert v.suchen("Norwegen")[0] == ""


def test_mem006_suche_ueber_ein_jahr_zusammenfassungen_unter_0_2_sekunden(tmp_path):
    (tmp_path / "verlauf").mkdir()
    from datetime import date
    for i in range(365):
        tag = date(2026, 12, 18) - timedelta(days=i + 1)
        (tmp_path / "verlauf" / f"{tag}.md").write_text(f"# {tag}\nThema {i}: Garten, Auto, Kochen, Projekt{i}.\n",
                                                          encoding="utf-8")
    v = Verlauf(tmp_path, SimulierteUhr(START))
    # Wortlaut der letzten 7 Tage (SWR-MEM-006: „Zusammenfassungen und Wortlaut über ein Jahr“)
    for i in range(7):
        v.protokolliere("user", f"Wortlaut {i}: Frage zu Garten, Auto, Kochen und Wortlautprojekt{i}")
        v.protokolliere("assistant", f"Antwort {i}: Das ist eine längere Antwort über Garten und Auto.")
    v.suchen("Garten")  # erster Aufruf baut den Index
    assert "Wortlautprojekt3" in v.suchen("Wortlautprojekt3")[0]  # der Wortlaut liegt wirklich im Datensatz
    assert "Projekt200" in v.suchen("Projekt200")[0]
    zeiten = []
    for _ in range(5):
        start = time.perf_counter()
        v.suchen("Projekt200")
        zeiten.append(time.perf_counter() - start)
    assert sorted(zeiten)[2] < 0.2


def test_schwaerzer_wirkt_auf_den_wortlaut(tmp_path):
    schluessel = "sk-" + "ant-" + "test-0123456789abcdefghij"
    s = Schwaerzer()
    s.registriere(schluessel)
    v = Verlauf(tmp_path, SimulierteUhr(START), s)
    v.protokolliere("user", f"Mein Schlüssel ist {schluessel}")
    for datei in tmp_path.rglob("*"):
        if datei.is_file():
            assert schluessel not in datei.read_text(encoding="utf-8", errors="ignore")


def test_ui006_lokale_aktion_verlauf_zeigen_oeffnet_das_fenster_und_spricht_die_kurzfassung(tmp_path):
    uhr = SimulierteUhr(START)
    v = Verlauf(tmp_path, uhr)
    v.protokolliere("user", "Vorhin gefragt")
    o, fake, sprecher, befehle = bauen(aktion("verlauf_zeigen", zeitraum="heute"), verlauf=v)
    gesendet = []
    befehle._anzeige = gesendet.append
    ausgabe = frage(o, "Was haben wir heute besprochen?")
    assert any(n["typ"] == "fenster_oeffnen" and n["art"] == "verlauf" and "Vorhin gefragt" in n["markdown"]
               for n in gesendet)
    text = " ".join(ausgabe)
    assert ausgabe and ("Wortwechsel" in text or "Verlauf" in text)  # Klammern: Operatorrangfolge (TASK-175)


def test_ui006_zeig_den_verlauf_ohne_zeitraum_loest_die_rueckfrage_aus_und_oeffnet_kein_fenster(tmp_path):
    """Das Modell fragt zurück (rueckfrage=true, keine lokale Aktion): kein Fenster, die Frage wird gesprochen."""
    v = Verlauf(tmp_path, SimulierteUhr(START))
    v.protokolliere("user", "Vorhin gefragt")
    m = json.loads(meta())
    m["rueckfrage"] = True
    rueckfrage = Antwort("<sprechtext>Für welchen Zeitraum soll ich den Verlauf zeigen?</sprechtext><anzeige></anzeige>"
                         f"<meta>{json.dumps(m)}</meta>")
    o, fake, sprecher, befehle = bauen(rueckfrage, verlauf=v)
    gesendet = []
    befehle._anzeige = gesendet.append
    ausgabe = " ".join(frage(o, "Zeig den Verlauf"))
    assert "Für welchen Zeitraum" in ausgabe
    assert not [n for n in gesendet if n["typ"] == "fenster_oeffnen"]
    assert fake.aufrufe == 1  # genau ein Modellaufruf, danach wartet der Dialog auf die Antwort des Nutzers


def test_ui006_verlauf_zeigen_ohne_zeitraum_vom_modell_oeffnet_kein_fenster(tmp_path):
    """Auch wenn das Modell die Aktion ohne Zeitraum anfordert, führt der Kern nichts aus (Schema A-3)."""
    v = Verlauf(tmp_path, SimulierteUhr(START))
    v.protokolliere("user", "Vorhin gefragt")
    o, fake, sprecher, befehle = bauen(aktion("verlauf_zeigen", zeitraum=""), verlauf=v)
    gesendet = []
    befehle._anzeige = gesendet.append
    frage(o, "Zeig den Verlauf")
    assert not [n for n in gesendet if n["typ"] == "fenster_oeffnen"]


def test_lokale_aktion_suchen_und_leerer_suchtext(tmp_path):
    v = Verlauf(tmp_path, SimulierteUhr(START))
    v.protokolliere("user", "Rezept für Linsensuppe")
    o, fake, sprecher, befehle = bauen(aktion("verlauf_suchen", suchtext="Linsensuppe"), aktion("verlauf_suchen",
                                                                                               suchtext=""), verlauf=v)
    gesendet = []
    befehle._anzeige = gesendet.append
    assert "Treffer" in " ".join(frage(o, "Suche nach Linsensuppe"))
    assert gesendet and "Linsensuppe" in gesendet[-1]["markdown"]
    vorher = len(gesendet)
    assert "nicht geklappt" in " ".join(frage(o, "Suche"))  # leerer Suchtext: das Antwortschema weist ihn ab
    assert len(gesendet) == vorher
