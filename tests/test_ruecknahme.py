"""TASK-130: Rücknahme (Schreiber, Kommandozeile, Sprachbefehl), Prüflauf nach dem Schreiben, Notbremse.

Alles in tmp_path, mit Fake-Modell und simulierter Uhr; kein Netz, kein Schlüssel.
"""

from __future__ import annotations

import json
from datetime import timedelta

import pytest

from jarvis.config import lade
from jarvis.core import gedaechtnis_schreiber as modul
from jarvis.core.antwortmodus import Antwortmodus
from jarvis.core.befehle import Befehlssatz
from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import (
    LaufUnbekannt,
    LaufUngueltig,
    RuecknahmeUnmoeglich,
    Schreiber,
    schreibsperre,
)
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.notbremse import Notbremse
from jarvis.core.prompt import Beitrag
from jarvis.gk import __main__ as einstieg
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from jarvis.sec.schwaerzung import Schwaerzer
from tests.fakes import FakeSprecher
from tests.hilfen import SimulierteUhr
from tests.test_befehle import Anzeige
from tests.test_dialog import START

A = "brain/memory/themen/memory_cronjob-einrichten.md"
B = "brain/memory/themen/memory_neues-thema.md"
DIALOG = [Beitrag("user", "a"), Beitrag("assistant", "b")]


def _thema(titel="Cronjob einrichten", **felder):
    op = {"op": "thema_anlegen", "titel": titel, "tags": [], "kurz": "Nächtliche Sicherung."}
    op.update(felder)
    return op


def _baum(wurzel):
    """Alle Dateien außerhalb von ``.gk`` mit Inhalt (für den Byte-Vergleich)."""
    ergebnis = {}
    for pfad in sorted(wurzel.rglob("*")):
        rel = pfad.relative_to(wurzel).as_posix()
        if pfad.is_file() and not rel.startswith(("brain/.gk/", "gk/")) and rel != "index.sqlite":  # Index: abgeleitet
            ergebnis[rel] = pfad.read_bytes()
    return ergebnis


def _journal(wurzel):
    zeilen = []
    for datei in sorted((wurzel / "brain" / ".gk" / "journal").glob("*.jsonl")):
        zeilen += [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines()]
    return zeilen


class Aufbau:
    def __init__(self, tmp_path):
        self.wurzel = tmp_path
        self.uhr = SimulierteUhr(START)
        self.s = Schreiber(tmp_path, self.uhr, Schwaerzer(), modell="fake")
        with self.s.lauf() as lauf:  # Ausgangslage: ein Thema, das der Mensch auch kennt, ein Profil, eine Notiz
            lauf.fuehre_aus([_thema()], set())
            lauf.schreibe("memory/users/stefan.md", "# Stefan\n- Hund: Bello\n")
            lauf.schreibe("memory/alt.md", "Alte Notiz.\n")
        for plan in (tmp_path / "brain" / ".gk" / "plaene").glob("*.json"):
            plan.unlink()  # die Ausgangslage stammt nicht von der Gedächtnis-KI
        self.uhr.vorspulen(60)

    def lauf_mit_aenderungen(self) -> str:
        """Ein Lauf der Gedächtnis-KI: ändert eine Datei, legt zwei neu an, entfernt eine."""
        with self.s.lauf() as lauf:
            lauf.fuehre_aus([
                {"op": "fakt_hinzufuegen", "thema": "memory_cronjob-einrichten", "text": "Läuft um drei.",
                 "quelle": "a"},
                _thema("Neues Thema", ref="n"),
                {"op": "fakt_hinzufuegen", "thema": "n", "text": "Erster Fakt.", "quelle": "a"},
            ], {"a"})
            lauf.schreibe("memory/users/stefan.md", "# Stefan\n- Hund: Bello\n- Katze: Mimi\n")
            lauf.entferne("memory/alt.md")
            kennung = lauf.id
        self.uhr.vorspulen(60)
        return kennung


@pytest.fixture
def aufbau(tmp_path):
    return Aufbau(tmp_path)


# ── Kriterium 1: Rücknahme eines Laufs ──────────────────────────────────────────────────────────


def test_ruecknahme_stellt_den_baum_byte_gleich_wieder_her(aufbau):
    vorher = _baum(aufbau.wurzel)
    kennung = aufbau.lauf_mit_aenderungen()
    assert _baum(aufbau.wurzel) != vorher
    assert (aufbau.wurzel / B).exists() and not (aufbau.wurzel / "memory" / "alt.md").exists()
    ergebnis = aufbau.s.zuruecknehmen(kennung)
    assert _baum(aufbau.wurzel) == vorher  # geändert, neu, entfernt: alles wie vor dem Lauf
    assert ergebnis.status == "ok" and not ergebnis.konflikte
    assert ergebnis.dateien >= 3 and ergebnis.papierkorb == 1


def test_neue_datei_geht_in_den_papierkorb_und_wird_nie_geloescht(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    neu = (aufbau.wurzel / B).read_bytes()
    aufbau.s.zuruecknehmen(kennung)
    korb = aufbau.wurzel / "brain" / ".gk" / "papierkorb" / kennung / B
    assert korb.read_bytes() == neu


def test_ruecknahme_schreibt_eigene_journalzeilen_mit_ursprung(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen(kennung)
    zeilen = [z for z in _journal(aufbau.wurzel) if z["op"] == "zuruecknehmen"]
    assert zeilen and all(z["ursprung"] == kennung and z["lauf"] != kennung for z in zeilen)
    assert {z["datei"] for z in zeilen} >= {A, B, "memory/users/stefan.md", "memory/alt.md"}
    assert any(z["datei"] == "" and z["status"] == "ok" for z in zeilen)


def test_handaenderung_seit_dem_lauf_wird_nicht_ueberschrieben(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    pfad = aufbau.wurzel / A
    pfad.write_text(pfad.read_text(encoding="utf-8") + "\nMeine eigene Zeile.\n", encoding="utf-8")
    hand = pfad.read_bytes()
    ergebnis = aufbau.s.zuruecknehmen(kennung)
    assert pfad.read_bytes() == hand  # Mensch gewinnt
    assert ergebnis.status == "teilweise" and ergebnis.konflikte == (A,)
    vorschlaege = (aufbau.wurzel / "brain" / "memory" / "_eingang" / "vorschlaege.md").read_text(encoding="utf-8")
    assert A in vorschlaege and "von Hand geändert" in vorschlaege
    assert not (aufbau.wurzel / B).exists()  # der Rest des Laufs ist trotzdem zurückgenommen
    assert (aufbau.wurzel / "memory" / "alt.md").read_text(encoding="utf-8") == "Alte Notiz.\n"
    assert "Katze" not in (aufbau.wurzel / "memory" / "users" / "stefan.md").read_text(encoding="utf-8")


def test_zweite_ruecknahme_aendert_nichts_und_wird_vermerkt(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen(kennung)
    danach = _baum(aufbau.wurzel)
    ergebnis = aufbau.s.zuruecknehmen(kennung)
    assert ergebnis.status == "schon_zurueckgenommen"
    assert _baum(aufbau.wurzel) == danach
    assert any(z["op"] == "zuruecknehmen" and z["status"] == "schon_zurueckgenommen" for z in _journal(aufbau.wurzel))


def test_unbekannter_lauf_meldet_klar(aufbau):
    with pytest.raises(LaufUnbekannt):
        aufbau.s.zuruecknehmen("20261217T120000-abcdef")


@pytest.mark.parametrize("kennung", ["../x", "x", "20261217T120000-../../etc", "20261217T120000-ab/cd", "", "..",
                                     "20261217T120000"])
def test_ungueltige_laufkennung_wird_abgelehnt(aufbau, kennung):
    with pytest.raises(LaufUngueltig):
        aufbau.s.zuruecknehmen(kennung)


def test_aufbewahrt_geloeschte_vorzustaende_enden_ohne_teilwirkung(aufbau):
    import shutil
    kennung = aufbau.lauf_mit_aenderungen()
    shutil.rmtree(aufbau.wurzel / "brain" / ".gk" / "versionen" / kennung)
    nachher = _baum(aufbau.wurzel)
    with pytest.raises(RuecknahmeUnmoeglich):
        aufbau.s.zuruecknehmen(kennung)
    assert _baum(aufbau.wurzel) == nachher  # auch die neue Datei blieb, nichts zur Hälfte zurückgenommen
    assert not any(z["op"] == "zuruecknehmen" for z in _journal(aufbau.wurzel))


def test_ruecknahme_nimmt_die_schreibsperre(aufbau, monkeypatch):
    kennung = aufbau.lauf_mit_aenderungen()
    genommen = []
    echt = modul.schreibsperre

    def zaehlend(wurzel, frist=None):
        genommen.append(frist)
        return echt(wurzel, frist)

    monkeypatch.setattr(modul, "schreibsperre", zaehlend)
    aufbau.s.zuruecknehmen(kennung)
    assert len(genommen) == 1


def test_ruecknahme_blockiert_bei_belegter_sperre_mit_frist(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    with schreibsperre(aufbau.wurzel), pytest.raises(modul.SperreBelegt):
        aufbau.s.zuruecknehmen(kennung, frist=0.2)


# ── Kriterium 4: Kommandozeile ──────────────────────────────────────────────────────────────────


def _cli(aufbau, monkeypatch, *argv):
    monkeypatch.setenv("JARVIS_HOME", str(aufbau.wurzel))

    def kein_lade():
        raise AssertionError("Die Rücknahme braucht keine Konfiguration, kein Netz, keinen Schlüssel")

    monkeypatch.setattr(einstieg, "lade", kein_lade)
    monkeypatch.setattr(einstieg, "anthropic_namen", lambda: ["ANTHROPIC_API_KEY"])  # darf nicht stören
    return einstieg.main(list(argv), vorbereiten=lambda: None, uhr=aufbau.uhr)


def test_cli_laeufe_listet_zeit_modell_dateien_status_ohne_inhalte(aufbau, monkeypatch, capsys):
    kennung = aufbau.lauf_mit_aenderungen()
    assert _cli(aufbau, monkeypatch, "--laeufe") == 0
    ausgabe = capsys.readouterr().out
    assert kennung in ausgabe and "fake" in ausgabe and "ok" in ausgabe
    for inhalt in ("Katze", "Mimi", "Nächtliche", "Erster Fakt"):
        assert inhalt not in ausgabe


def test_cli_zuruecknehmen_exitcodes(aufbau, monkeypatch, capsys):
    vorher = _baum(aufbau.wurzel)
    kennung = aufbau.lauf_mit_aenderungen()
    assert _cli(aufbau, monkeypatch, "--zuruecknehmen", kennung) == 0
    assert _baum(aufbau.wurzel) == vorher
    assert _cli(aufbau, monkeypatch, "--zuruecknehmen", kennung) == 0  # idempotent
    assert _cli(aufbau, monkeypatch, "--zuruecknehmen", "20261217T120000-abcdef") == 2
    assert _cli(aufbau, monkeypatch, "--zuruecknehmen", "../x") == 1
    assert "zurückgenommen" in capsys.readouterr().out


def test_cli_exit_1_bei_unmoeglicher_ruecknahme(aufbau, monkeypatch):
    import shutil
    kennung = aufbau.lauf_mit_aenderungen()
    shutil.rmtree(aufbau.wurzel / "brain" / ".gk" / "versionen" / kennung)
    assert _cli(aufbau, monkeypatch, "--zuruecknehmen", kennung) == 1


# ── Kriterium 5: Sprachbefehl ───────────────────────────────────────────────────────────────────


KONF = lade()


def _satz(**kwargs):
    return Befehlssatz(KONF.befehle, Antwortmodus(KONF.antwort), FakeSprecher(), Anzeige(), **kwargs)


def test_befehl_gedaechtnis_zuruecknehmen_wird_erkannt_und_ruft_ohne_modell_zurueck():
    aufrufe = []
    satz = _satz(gedaechtnis_zuruecknehmen=lambda: aufrufe.append(1) or "Zurückgenommen.")
    treffer = satz.erkenne("Gedächtnis zurücknehmen")
    assert treffer is not None and treffer.name == "gedaechtnis_zuruecknehmen"
    assert satz.fuehre_aus(treffer, ()).sprechen == ("Zurückgenommen.",)
    assert aufrufe == [1]


def test_befehl_ohne_gedaechtnis_antwortet_freundlich():
    satz = _satz()
    wirkung = satz.fuehre_aus(satz.erkenne("gedächtnis zurücknehmen"), ())
    assert wirkung.sprechen and "Gedächtnis" in wirkung.sprechen[0]


def test_befehl_nur_ganze_wendung_ist_ein_befehl():
    satz = _satz()
    assert satz.erkenne("kannst du das Gedächtnis zurücknehmen") is None


def test_wirkung_nimmt_juengsten_ki_lauf_zurueck_nicht_den_merk_dir_lauf(aufbau):
    g = Gedaechtnis(aufbau.wurzel, aufbau.uhr, lambda t: "x")
    vorher = _baum(aufbau.wurzel)
    aufbau.lauf_mit_aenderungen()
    assert g.merke("Der Hund heißt Bello")  # jüngerer Lauf des Kerns, kein Lauf der Gedächtnis-KI
    mit_merk = _baum(aufbau.wurzel)
    antwort = g.zuruecknehmen_letzten()
    assert "Papierkorb" in antwort and "Dateien" in antwort
    assert "Bello" in (aufbau.wurzel / "memory" / "users" / "stefan.md").read_text(encoding="utf-8")
    assert _baum(aufbau.wurzel) != mit_merk
    # PO 2026-12-20 (TASK-157, F-03): nur Themendateien und Register gehen zurück; die vom Lauf entfernte Notiz
    # ``memory/alt.md`` und das geänderte Profil bleiben, wie der Lauf sie hinterließ (die Antwort nennt das)
    assert not (aufbau.wurzel / "memory" / "alt.md").exists() and not (aufbau.wurzel / B).exists()
    assert "Profil" in antwort and set(vorher) - {"memory/alt.md"} <= set(_baum(aufbau.wurzel))


def test_wirkung_ohne_ruecknehmbaren_lauf_ist_freundlich_und_ohne_aenderung(aufbau):
    g = Gedaechtnis(aufbau.wurzel, aufbau.uhr, lambda t: "x")
    vorher = _baum(aufbau.wurzel)
    antwort = g.zuruecknehmen_letzten()
    assert "nichts" in antwort.lower()
    assert _baum(aufbau.wurzel) == vorher
    kennung = aufbau.lauf_mit_aenderungen()
    g.zuruecknehmen_letzten()
    assert "nichts" in g.zuruecknehmen_letzten().lower()  # derselbe Lauf wird nicht zweimal zurückgenommen
    assert kennung


# ── Kriterium 6: Prüflauf nach dem Schreiben ────────────────────────────────────────────────────


def _arbeiter_mit_auftrag(tmp_path, uhr):
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    g = Gedaechtnis(tmp_path, uhr, lambda t: "Es ging um den Cronjob.\nMERKEN: Der Hund heißt Bello.", auftraege=ordner)
    a = Arbeiter(tmp_path, uhr, fake_planer, name="a1")
    a.herzschlag()
    g.aufraeumen(DIALOG)
    return a, ordner, g


def test_fehlerhafter_schreibweg_nimmt_den_ganzen_lauf_zurueck(tmp_path, monkeypatch):
    uhr = SimulierteUhr(START)
    a, ordner, g = _arbeiter_mit_auftrag(tmp_path, uhr)

    def kaputt(self, rel, text, op):  # umgeht die Schemaprüfung: das Kopfschema wird verletzt
        self.schreibe(rel, text.replace("typ: thema\n", "", 1), op, mensch_gewinnt=True)

    monkeypatch.setattr(modul.Lauf, "_schreibe_thema", kaputt)
    vorher = _baum(tmp_path)
    assert a.lauf_einmal() == 1
    assert _baum(tmp_path) == vorher  # nichts von diesem Lauf bleibt, auch Verlauf und Profil nicht
    g.gk_pflege()
    zeilen = _journal(tmp_path)
    assert any(z["status"] == "pruefung_fehlgeschlagen" for z in zeilen)
    assert any(z["op"] == "zuruecknehmen" and z["datei"] == "" for z in zeilen)
    assert any("zurückgenommen" in h or "Prüfung" in h for h in ordner.hinweise_abholen())  # Hinweis an die Anzeige
    assert ordner.rueckfall.is_dir() and list(ordner.rueckfall.glob("*.json"))  # Rückfall auf das bisherige Verfahren


def test_guter_lauf_besteht_den_pruefalauf(tmp_path):
    uhr = SimulierteUhr(START)
    a, _, _ = _arbeiter_mit_auftrag(tmp_path, uhr)
    assert a.lauf_einmal() == 1
    assert not any(z["status"] == "pruefung_fehlgeschlagen" for z in _journal(tmp_path))
    assert any(tmp_path.glob("brain/memory/themen/*.md"))


# ── Kriterium 7: Notbremse ──────────────────────────────────────────────────────────────────────


def test_notbremse_schwelle_genau_bei_zwei_zu_drei(tmp_path):
    uhr = SimulierteUhr(START)
    bremse = Notbremse(tmp_path / "gk", uhr)
    assert not bremse.zaehle_ruecknahme() and not bremse.aktiv()
    assert not bremse.zaehle_ruecknahme() and not bremse.aktiv()  # zwei Rücknahmen: noch frei
    assert bremse.zaehle_ruecknahme() and bremse.aktiv()  # die dritte schaltet ab


def test_notbremse_ueberlebt_neustart_und_endet_am_naechsten_tag(tmp_path):
    uhr = SimulierteUhr(START)
    bremse = Notbremse(tmp_path / "gk", uhr)
    for _ in range(3):
        bremse.zaehle_ruecknahme()
    assert (tmp_path / "gk" / "notbremse.json").is_file()
    neu = Notbremse(tmp_path / "gk", uhr)  # Neustart mittendrin
    assert neu.aktiv()
    uhr.vorspulen(timedelta(hours=11))  # 23:00, noch derselbe Tag
    assert neu.aktiv()
    uhr.vorspulen(timedelta(hours=2))  # Tageswechsel
    assert not neu.aktiv()
    assert not neu.zaehle_ruecknahme()  # der Zähler beginnt am neuen Tag bei null


def test_notbremse_zaehlt_je_tag_neu(tmp_path):
    uhr = SimulierteUhr(START)
    bremse = Notbremse(tmp_path / "gk", uhr)
    bremse.zaehle_ruecknahme()
    bremse.zaehle_ruecknahme()
    uhr.vorspulen(timedelta(days=1))
    assert not bremse.zaehle_ruecknahme()
    assert not bremse.aktiv()


def test_notbremse_meldung_nur_einmal(tmp_path):
    uhr = SimulierteUhr(START)
    bremse = Notbremse(tmp_path / "gk", uhr)
    for _ in range(3):
        bremse.zaehle_ruecknahme()
    assert bremse.melde_einmal() is True
    assert bremse.melde_einmal() is False
    assert Notbremse(tmp_path / "gk", uhr).melde_einmal() is False  # auch nach einem Neustart


def test_ruecknahmen_des_menschen_zaehlen_mit_und_der_arbeiter_nimmt_nichts_mehr_an(aufbau):
    for _ in range(3):
        kennung = aufbau.lauf_mit_aenderungen()
        ergebnis = aufbau.s.zuruecknehmen(kennung)
    assert ergebnis.notbremse is True
    assert Notbremse(aufbau.wurzel / "gk", aufbau.uhr).aktiv()
    # Arbeiter: offene Aufträge bleiben liegen, genau eine Meldung
    ordner = Auftragsordner(aufbau.wurzel / "gk", aufbau.uhr)
    g = Gedaechtnis(aufbau.wurzel, aufbau.uhr, lambda t: "Es ging um Wetter.", auftraege=ordner)
    a = Arbeiter(aufbau.wurzel, aufbau.uhr, fake_planer, name="a1")
    a.herzschlag()
    g.aufraeumen(DIALOG)
    assert len(list(ordner.offen.glob("*.json"))) == 1
    assert a.lauf_einmal() == 0
    assert a.lauf_einmal() == 0
    assert len(list(ordner.offen.glob("*.json"))) == 1  # nicht angenommen
    meldungen = ordner.hinweise_abholen()
    assert len([m for m in meldungen if "Notbremse" in m or "abgeschaltet" in m]) == 1
    aufbau.uhr.vorspulen(timedelta(days=1))  # am nächsten Tag läuft er von selbst wieder an
    a.herzschlag()
    assert a.lauf_einmal() == 1


def test_notbremse_greift_auch_innerhalb_einer_auftragsgruppe(aufbau, monkeypatch):
    """Korrekturrunde (F-02 Kritiker): Löst der dritte Auftrag eines Tages die Notbremse aus, bleiben die übrigen
    Aufträge derselben Gruppe liegen; es gibt genau drei Rücknahmen, nicht mehr."""
    ordner = Auftragsordner(aufbau.wurzel / "gk", aufbau.uhr)
    a = Arbeiter(aufbau.wurzel, aufbau.uhr, fake_planer, name="a1")
    a.herzschlag()
    jetzt = aufbau.uhr.jetzt()
    tag = jetzt.date().isoformat()
    for nr in range(1, 6):  # fünf Aufträge desselben Tages bilden eine Gruppe
        ordner.lege_ab({"id": f"{tag}-{nr:02d}", "ts": jetzt.isoformat(), "tag": tag, "nr": nr,
                        "zusammenfassung": f"Es ging um Wetter {nr}.", "merken": []})
    assert len(list(ordner.offen.glob("*.json"))) == 5
    monkeypatch.setattr(modul.Lauf, "pruefe_geschriebene", lambda self: [("brain/memory/x.md", "kaputt")])
    a.lauf_einmal()
    daten = json.loads((aufbau.wurzel / "gk" / "notbremse.json").read_text(encoding="utf-8"))
    assert daten["anzahl"] == 3 and Notbremse(aufbau.wurzel / "gk", aufbau.uhr).aktiv()
