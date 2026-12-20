"""TASK-157 und TASK-159: Härtung der Rücknahme (SEC-F-60, -63, -65, F-03) und Leistung von ``Schreiber.laeufe``
(SEC-F-62). Alles in tmp_path, Fake-Modell, simulierte Uhr."""

from __future__ import annotations

import json
import time

import pytest

from jarvis.core import gedaechtnis_schreiber as modul
from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import RuecknahmeUnmoeglich, SperreBelegt, schreibsperre
from jarvis.core.notbremse import Notbremse
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_ruecknahme import (
    A,
    Aufbau,
    B,
    _arbeiter_mit_auftrag,
    _baum,
    _cli,
    _journal,
)

EINGANG = "brain/memory/_eingang/vorschlaege.md"


@pytest.fixture
def aufbau(tmp_path):
    return Aufbau(tmp_path)


def _konflikt_und_gesperrter_eingang(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    pfad = aufbau.wurzel / A
    pfad.write_text(pfad.read_text(encoding="utf-8") + "\nMeine Zeile.\n", encoding="utf-8")
    eingang = aufbau.wurzel / EINGANG
    eingang.parent.mkdir(parents=True, exist_ok=True)
    eingang.write_text("---\ngesperrt: true\n---\n# Meine Vorschläge\n", encoding="utf-8")
    return kennung, eingang.read_bytes()


def _anzahl_notbremse(wurzel):
    return json.loads((wurzel / "gk" / "notbremse.json").read_text(encoding="utf-8"))["anzahl"]


# ── SEC-F-60: keine Teilwirkung ohne Marke ──────────────────────────────────────────────────────


def test_gesperrter_eingang_mit_konflikt_endet_teilweise_mit_marke_und_zaehlung(aufbau):
    kennung, eingang = _konflikt_und_gesperrter_eingang(aufbau)
    ergebnis = aufbau.s.zuruecknehmen(kennung)  # kein MenschGewinnt nach der Wirkung
    assert ergebnis.status == "teilweise" and ergebnis.konflikte == (A,) and not ergebnis.vorschlag_abgelegt
    assert (aufbau.wurzel / EINGANG).read_bytes() == eingang  # der gesperrte Eingang bleibt, wie er ist
    assert any(z["op"] == "zuruecknehmen" and z["datei"] == "" and z["status"] == "teilweise"
               and z["ursprung"] == kennung for z in _journal(aufbau.wurzel))
    assert _anzahl_notbremse(aufbau.wurzel) == 1
    assert not (aufbau.wurzel / B).exists()  # der Rest des Laufs ist zurückgenommen
    status = {i.lauf: i.status for i in aufbau.s.laeufe(10)}
    assert status[kennung] == "zurueckgenommen"  # der Lauf gilt nicht mehr als zurücknehmbar


def test_cli_meldet_teilweise_ruecknahme_mit_exit_0_und_konfliktzahl(aufbau, monkeypatch, capsys):
    kennung, _ = _konflikt_und_gesperrter_eingang(aufbau)
    assert _cli(aufbau, monkeypatch, "--zuruecknehmen", kennung) == 0
    ausgabe = capsys.readouterr().out
    assert "Zurückgenommen" in ausgabe and "1 von Hand geänderte" in ausgabe


def test_sprachbefehl_nennt_bei_gesperrtem_eingang_keinen_vorschlag_und_keine_falsche_ursache(aufbau):
    _konflikt_und_gesperrter_eingang(aufbau)
    g = Gedaechtnis(aufbau.wurzel, aufbau.uhr, lambda t: "x")
    antwort = g.zuruecknehmen_letzten()
    assert "nicht angefasst" in antwort
    assert "Vorschlag im Eingang" not in antwort and "nicht mehr aufbewahrt" not in antwort


@pytest.mark.parametrize("inhalt", ['{"tag": "HEUTE", "anzahl": null}', '{"tag": "HEUTE", "anzahl": "x"}',
                                    '{"tag": "HEUTE", "anzahl": true}', '{"tag": "HEUTE", "anzahl": [1]}',
                                    '{"tag": "HEUTE", "anzahl": 1.5}'])
def test_kaputte_notbremse_json_bricht_die_ruecknahme_nicht_nach_der_wirkung_ab(aufbau, inhalt):
    kennung = aufbau.lauf_mit_aenderungen()
    heute = aufbau.uhr.jetzt().date().isoformat()
    datei = aufbau.wurzel / "gk" / "notbremse.json"
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(inhalt.replace("HEUTE", heute), encoding="utf-8")
    vorher = _baum(aufbau.wurzel)
    ergebnis = aufbau.s.zuruecknehmen(kennung)
    assert ergebnis.status == "ok" and _baum(aufbau.wurzel) != vorher
    assert any(z["op"] == "zuruecknehmen" and z["datei"] == "" and z["status"] == "ok" for z in _journal(aufbau.wurzel))
    assert _anzahl_notbremse(aufbau.wurzel) == 1  # ungültiger Zähler gilt als 0


def test_notbremse_ist_robust_gegen_falsche_typen_in_der_datei(tmp_path):
    uhr = SimulierteUhr(START)
    bremse = Notbremse(tmp_path / "gk", uhr)
    datei = tmp_path / "gk" / "notbremse.json"
    datei.parent.mkdir(parents=True)
    heute = uhr.jetzt().date().isoformat()
    datei.write_text(json.dumps({"tag": heute, "anzahl": None, "aus_am": 5, "gemeldet": "ja"}), encoding="utf-8")
    assert bremse.aktiv() is False
    assert bremse.zaehle_ruecknahme() is False
    assert json.loads(datei.read_text(encoding="utf-8"))["anzahl"] == 1


def test_zaehlfehler_der_notbremse_laesst_die_ruecknahme_gelten(aufbau, monkeypatch):
    kennung = aufbau.lauf_mit_aenderungen()

    def kaputt(self):
        raise OSError("Platte voll")

    monkeypatch.setattr(Notbremse, "zaehle_ruecknahme", kaputt)
    ergebnis = aufbau.s.zuruecknehmen(kennung)
    assert ergebnis.status == "ok" and ergebnis.notbremse is False
    assert any(z["op"] == "zuruecknehmen" and z["datei"] == "" for z in _journal(aufbau.wurzel))


def test_pruefung_mit_scheiternder_ruecknahme_meldet_nicht_zurueckgenommen(tmp_path, monkeypatch):
    uhr = SimulierteUhr(START)
    a, ordner, _ = _arbeiter_mit_auftrag(tmp_path, uhr)
    monkeypatch.setattr(modul.Lauf, "pruefe_geschriebene", lambda self: [("brain/memory/x.md", "kaputt")])

    def unmoeglich(self, ursprung):
        raise RuecknahmeUnmoeglich("Der Vorzustand ist nicht mehr aufbewahrt")

    monkeypatch.setattr(modul.Lauf, "zuruecknehmen", unmoeglich)
    a.lauf_einmal()
    hinweise = " ".join(ordner.hinweise_abholen())
    assert "Prüfung" in hinweise and "wurde zurückgenommen" not in hinweise
    assert "nicht zurückgenommen" in hinweise and "Verfahren" in hinweise


# ── SEC-F-63: Symlinks auf jedem Pfadteil ───────────────────────────────────────────────────────


def test_ruecknahme_schreibt_nie_durch_einen_symlinkordner(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    brain = aufbau.wurzel / "brain"
    ziel = brain / ".obsidian" / "t"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    (brain / "memory" / "themen").rename(ziel)
    (brain / "memory" / "themen").symlink_to(ziel, target_is_directory=True)
    vorher = {p.relative_to(brain / ".obsidian"): p.read_bytes() for p in (brain / ".obsidian").rglob("*")
              if p.is_file()}
    alles = _baum(aufbau.wurzel)
    with pytest.raises(RuecknahmeUnmoeglich):
        aufbau.s.zuruecknehmen(kennung)
    assert {p.relative_to(brain / ".obsidian"): p.read_bytes() for p in (brain / ".obsidian").rglob("*")
            if p.is_file()} == vorher
    assert _baum(aufbau.wurzel) == alles  # keine Teilwirkung
    assert not any(z["op"] == "zuruecknehmen" for z in _journal(aufbau.wurzel))


# ── SEC-F-65: Rücknahme einer Rücknahme ─────────────────────────────────────────────────────────


def _ruecknahmelauf(wurzel):
    return next(z["lauf"] for z in _journal(wurzel) if z["op"] == "zuruecknehmen")


def test_ruecknahme_eines_ruecknahmelaufs_wird_abgelehnt_ohne_marke_und_zaehlung(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen(kennung)
    rueck = _ruecknahmelauf(aufbau.wurzel)
    nachher, zeilen = _baum(aufbau.wurzel), len(_journal(aufbau.wurzel))
    with pytest.raises(RuecknahmeUnmoeglich, match="ohne Änderungen"):
        aufbau.s.zuruecknehmen(rueck)
    assert _baum(aufbau.wurzel) == nachher and _anzahl_notbremse(aufbau.wurzel) == 1
    assert len(_journal(aufbau.wurzel)) == zeilen  # auch keine Marke


def test_cli_ruecknahme_eines_ruecknahmelaufs_ist_exit_1_ohne_zaehlung(aufbau, monkeypatch, capsys):
    kennung = aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen(kennung)
    rueck = _ruecknahmelauf(aufbau.wurzel)
    assert _cli(aufbau, monkeypatch, "--zuruecknehmen", rueck) == 1
    assert "Lauf ohne Änderungen" in capsys.readouterr().err
    assert _anzahl_notbremse(aufbau.wurzel) == 1


def test_lauf_ohne_aenderungen_ist_nicht_zurueckzunehmen(aufbau):
    with aufbau.s.lauf() as lauf:
        lauf.fuehre_aus([{"op": "fakt_hinzufuegen", "thema": "memory_gibtsnicht", "text": "x", "quelle": "a"}], {"a"})
        kennung = lauf.id
    with pytest.raises(RuecknahmeUnmoeglich, match="ohne Änderungen"):
        aufbau.s.zuruecknehmen(kennung)
    assert not (aufbau.wurzel / "gk" / "notbremse.json").exists()


# ── F-03 (PO 2026-12-20): Sprachbefehl nur für Themendateien und Register ───────────────────────


def test_sprachbefehl_nimmt_nur_themendateien_und_register_zurueck_und_nennt_was_bleibt(aufbau):
    vorher_a = (aufbau.wurzel / A).read_bytes()
    kennung = aufbau.lauf_mit_aenderungen()
    g = Gedaechtnis(aufbau.wurzel, aufbau.uhr, lambda t: "x")
    antwort = g.zuruecknehmen_letzten()
    assert (aufbau.wurzel / A).read_bytes() == vorher_a and not (aufbau.wurzel / B).exists()  # Themen zurück
    assert "Katze" in (aufbau.wurzel / "memory" / "users" / "stefan.md").read_text(encoding="utf-8")  # Profil bleibt
    assert not (aufbau.wurzel / "memory" / "alt.md").exists()  # nicht angefasst
    assert "bleibt" in antwort and "Profil" in antwort and "Papierkorb" in antwort
    ruecknahme = [z for z in _journal(aufbau.wurzel) if z["op"] == "zuruecknehmen" and z["datei"] == ""]
    assert ruecknahme and ruecknahme[-1]["ursprung"] == kennung
    assert any(i.lauf == kennung and i.status == "teilweise_zurueckgenommen" for i in aufbau.s.laeufe(5))  # F-04


def test_juengsten_ruecknahme_meldet_geblieben_und_kommandozeile_nimmt_alles_zurueck(aufbau):
    vorher = _baum(aufbau.wurzel)
    aufbau.lauf_mit_aenderungen()
    ergebnis = aufbau.s.zuruecknehmen_juengsten()
    assert set(ergebnis.geblieben) == {"memory/users/stefan.md", "memory/alt.md"}
    assert _baum(aufbau.wurzel) != vorher  # nur ein Teil ist zurück
    ganz = Aufbau(aufbau.wurzel.parent / "zwei")
    vorher2 = _baum(ganz.wurzel)
    kennung = ganz.lauf_mit_aenderungen()
    assert ganz.s.zuruecknehmen(kennung).geblieben == () and _baum(ganz.wurzel) == vorher2  # Kommandozeile: alles


def test_pruefung_nimmt_weiter_den_ganzen_lauf_zurueck(tmp_path, monkeypatch):
    uhr = SimulierteUhr(START)
    a, _, _ = _arbeiter_mit_auftrag(tmp_path, uhr)
    monkeypatch.setattr(modul.Lauf, "pruefe_geschriebene", lambda self: [("brain/memory/x.md", "kaputt")])
    vorher = _baum(tmp_path)
    a.lauf_einmal()
    assert _baum(tmp_path) == vorher  # auch Verlauf und Profil


# ── TASK-159 (SEC-F-62): Leistung von ``laeufe`` ────────────────────────────────────────────────


def _langes_journal(aufbau, laeufe, zeilen_je_lauf=10):
    ordner = aufbau.wurzel / "brain" / ".gk"
    (ordner / "journal").mkdir(parents=True, exist_ok=True)
    (ordner / "plaene").mkdir(parents=True, exist_ok=True)
    with (ordner / "journal" / "2026-01-01.jsonl").open("w", encoding="utf-8") as datei:
        for n in range(laeufe):
            kennung = f"20260101T{n // 3600 % 24:02d}{n // 60 % 60:02d}{n % 60:02d}-{n:06x}"
            for nr in range(zeilen_je_lauf):
                datei.write(json.dumps({"lauf": kennung, "nr": nr, "zeit": "2026-01-01T00:00:00", "op": "schreiben",
                                        "datei": f"memory/x{nr}.md", "vorher_sha": "a", "nachher_sha": "b",
                                        "modell": "fake", "status": "ok"}) + "\n")
            (ordner / "plaene" / f"{kennung}-1.json").write_text("{}", encoding="utf-8")


@pytest.fixture(scope="module")
def lange_journale(tmp_path_factory):
    """Der teure Aufbau läuft einmal je Modul: je Größe ein Baum mit langem Journal (nur gelesen)."""
    baeume = {}
    for n in (500, 2000, 4000):
        baum = Aufbau(tmp_path_factory.mktemp(f"journal{n}"))
        _langes_journal(baum, n)
        baeume[n] = baum
    return baeume


@pytest.mark.zeit
def test_laeufe_waechst_nicht_quadratisch_bei_langem_journal(lange_journale):
    start = time.perf_counter()
    infos = lange_journale[4000].s.laeufe(100_000)
    assert time.perf_counter() - start < 1.0
    assert len(infos) >= 4000 and all(a.lauf >= b.lauf for a, b in zip(infos, infos[1:], strict=False))
    assert any(i.dateien == 10 and i.ki for i in infos)


@pytest.mark.zeit
def test_laeufe_waechst_linear_mit_der_zahl_der_laeufe(lange_journale):
    """Vierfache Läufe dürfen nicht sechzehnfache Zeit kosten (vorher O(Läufe x Zeilen))."""
    def gemessen(n):
        start = time.perf_counter()
        lange_journale[n].s.laeufe(100_000)
        return time.perf_counter() - start

    klein = min(gemessen(500) for _ in range(3))
    gross = min(gemessen(2000) for _ in range(2))
    assert gross < klein * 9


def test_juengsten_ruecknahme_wertet_das_journal_nicht_unter_der_schreibsperre_aus(aufbau, monkeypatch):
    aufbau.lauf_mit_aenderungen()
    echt = modul.Schreiber.laeufe
    belegt = []

    def pruefend(self, anzahl=20):
        try:
            with schreibsperre(self.wurzel, frist=0.05):
                belegt.append(False)
        except SperreBelegt:
            belegt.append(True)
        return echt(self, anzahl)

    monkeypatch.setattr(modul.Schreiber, "laeufe", pruefend)
    assert aufbau.s.zuruecknehmen_juengsten() is not None
    assert belegt and not any(belegt)


def test_juengsten_ruecknahme_ueberspringt_lauf_der_zwischenzeitlich_zurueckgenommen_wurde(aufbau, monkeypatch):
    kennung = aufbau.lauf_mit_aenderungen()
    echt = modul.Schreiber.laeufe

    def mit_wettlauf(self, anzahl=20):
        infos = echt(self, anzahl)
        self.zuruecknehmen(kennung)  # ein anderer Prozess war schneller
        return infos

    monkeypatch.setattr(modul.Schreiber, "laeufe", mit_wettlauf)
    ergebnis = aufbau.s.zuruecknehmen_juengsten()
    assert ergebnis is None or ergebnis.status == "schon_zurueckgenommen"


# ── Korrekturrunde 1 (F-01 / SEC-F-66): Sprachbefehl wählt nur Läufe mit Wirkung im Umfang ──────


def _lauf_nur_profil(aufbau) -> str:
    """Ein KI-Lauf (Plan vorhanden), der nur das Profil ändert, also nichts in Themen oder Register."""
    with aufbau.s.lauf() as lauf:
        lauf.fuehre_aus([{"op": "fakt_hinzufuegen", "thema": "memory_gibtsnicht", "text": "x", "quelle": "a"}], {"a"})
        lauf.schreibe("memory/users/stefan.md", "# Stefan\n- Hund: Bello\n- Katze: Mimi\n")
        kennung = lauf.id
    aufbau.uhr.vorspulen(60)
    return kennung


def test_sprachbefehl_ignoriert_lauf_ohne_aenderung_in_themen_und_register(aufbau):
    kennung = _lauf_nur_profil(aufbau)
    zeilen = len(_journal(aufbau.wurzel))
    assert aufbau.s.zuruecknehmen_juengsten() is None
    assert len(_journal(aufbau.wurzel)) == zeilen  # keine Marke
    assert not (aufbau.wurzel / "gk" / "notbremse.json").exists()  # keine Zählung
    assert "Katze" in (aufbau.wurzel / "memory" / "users" / "stefan.md").read_text(encoding="utf-8")
    ganz = aufbau.s.zuruecknehmen(kennung)  # die Kommandozeile nimmt den ganzen Lauf weiter zurück
    assert ganz.status == "ok" and ganz.dateien == 1
    assert "Katze" not in (aufbau.wurzel / "memory" / "users" / "stefan.md").read_text(encoding="utf-8")


def test_sprachbefehl_nimmt_den_juengsten_lauf_mit_wirkung_im_umfang(aufbau):
    aelter = aufbau.lauf_mit_aenderungen()
    juenger = _lauf_nur_profil(aufbau)
    ergebnis = aufbau.s.zuruecknehmen_juengsten()
    assert ergebnis is not None and ergebnis.lauf == aelter
    assert not any(i.lauf == juenger and i.status == "zurueckgenommen" for i in aufbau.s.laeufe(5))


def test_zuruecknehmen_mit_umfang_ohne_treffer_ist_unmoeglich_ohne_marke_und_zaehlung(aufbau):
    kennung = _lauf_nur_profil(aufbau)
    zeilen = len(_journal(aufbau.wurzel))
    with pytest.raises(RuecknahmeUnmoeglich, match="ohne Änderungen"), aufbau.s.lauf() as neuer:
        neuer.zuruecknehmen(kennung, nur=modul._ist_thema_oder_register)
    assert len(_journal(aufbau.wurzel)) == zeilen
    assert not (aufbau.wurzel / "gk" / "notbremse.json").exists()
