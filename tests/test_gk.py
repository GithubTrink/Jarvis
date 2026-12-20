"""TASK-119: Arbeiter-Prozess (ARCH-052) mit Auftragsordner und Fake-Modell; Kern legt Aufträge ab, Frist und Rückfall.

Alles in tmp_path, ohne Netz, ohne OpenRouter-Schlüssel (Konzept §4.3, §7.4, §12.2).
"""

from __future__ import annotations

import json
import os
import re
import socket
import threading
import time
from pathlib import Path

from jarvis.config.laden import lade
from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.prompt import Beitrag
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

DIALOG = [Beitrag("user", "a"), Beitrag("assistant", "b")]


def aufbau(tmp_path, text="Es ging um den Cronjob.\nMERKEN: Der Hund heißt Bello.", **kw):
    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(tmp_path / "gk", uhr, **kw)
    g = Gedaechtnis(tmp_path, uhr, lambda t: text, auftraege=ordner)
    return g, ordner, uhr


def arbeiter(tmp_path, uhr, name="a1", planer=fake_planer):
    return Arbeiter(tmp_path, uhr, planer, name=name)


def dateien(ordner):
    return sorted(p.name for p in ordner.glob("*.json")) if ordner.is_dir() else []


# ── Kriterium 1: eigener Prozess, Kern importiert nichts aus jarvis.gk ─────────────────────────


def test_kern_importiert_nichts_aus_dem_arbeiter():
    kern = Path(__file__).resolve().parents[1] / "src" / "jarvis" / "core"
    for datei in kern.glob("*.py"):
        assert not re.search(r"^\s*(from|import)\s+jarvis\.gk\b", datei.read_text(encoding="utf-8"), re.M), datei.name


def test_kern_mit_nicht_startendem_arbeiter_arbeitet_wie_vorher(tmp_path):
    g, ordner, _ = aufbau(tmp_path)  # kein Herzschlag = kein Arbeiter
    assert g.aufraeumen(DIALOG) is not None
    assert (tmp_path / "brain" / "verlauf" / "2026" / "2026-12-17.md").exists()
    assert "Bello" in _eingang(tmp_path)  # TASK-152: Vorschlag statt Profil
    assert not (tmp_path / "memory" / "users" / "stefan.md").exists()
    assert dateien(ordner.offen) == []


def test_arbeiter_main_laeuft_mit_niedriger_prioritaet_und_beendet_sich_nach_einem_durchgang(tmp_path, monkeypatch):
    from jarvis.gk import __main__ as einstieg
    aufrufe = []
    monkeypatch.setattr(os, "nice", lambda n: aufrufe.append(n) or n)
    assert einstieg.main(["--wurzel", str(tmp_path), "--einmal"]) == 0
    assert aufrufe and aufrufe[0] >= 5
    assert (tmp_path / "gk" / "herzschlag").exists()


# ── Kriterium 2: Kopplung nur über Dateien ─────────────────────────────────────────────────────


def test_auftrag_wird_temporaer_geschrieben_dann_umbenannt_uebernahme_und_ergebnis(tmp_path, monkeypatch):
    g, ordner, uhr = aufbau(tmp_path)
    a = arbeiter(tmp_path, uhr)
    a.herzschlag()
    gesehen = []
    echt = os.replace
    monkeypatch.setattr(os, "replace", lambda q, z: (gesehen.append(os.path.basename(q)), echt(q, z))[1])
    g.aufraeumen(DIALOG)
    assert gesehen and gesehen[0].startswith(".")
    assert len(dateien(ordner.offen)) == 1
    assert a.lauf_einmal() == 1
    assert dateien(ordner.offen) == [] and len(dateien(ordner.in_arbeit)) == 1  # belegt, bis der Kern abholt
    assert len(dateien(ordner.ergebnisse)) == 1
    g.gk_pflege()
    assert dateien(ordner.in_arbeit) == [] and dateien(ordner.ergebnisse) == [] and len(dateien(ordner.erledigt)) == 1
    assert (tmp_path / "gk" / "herzschlag").exists()


def test_genau_ein_bearbeiter_je_auftrag(tmp_path):
    g, ordner, uhr = aufbau(tmp_path)
    a1, a2 = arbeiter(tmp_path, uhr, "a1"), arbeiter(tmp_path, uhr, "a2")
    a1.herzschlag()
    g.aufraeumen(DIALOG)
    start = threading.Barrier(2)
    erg = []

    def los(a):
        start.wait()
        erg.append(a.nimm_naechsten())

    ts = [threading.Thread(target=los, args=(a,)) for a in (a1, a2)]
    [t.start() for t in ts]
    [t.join(5) for t in ts]
    assert sorted(x is not None for x in erg) == [False, True]


def test_ergebnis_zu_nicht_mehr_gehaltenem_auftrag_wird_verworfen(tmp_path):
    g, ordner, uhr = aufbau(tmp_path, frist_s=180)
    a = arbeiter(tmp_path, uhr)
    a.herzschlag()
    g.aufraeumen(DIALOG)
    auftrag = a.nimm_naechsten()
    uhr.vorspulen(200)  # Frist abgelaufen: der Kern holt den Auftrag zurück
    g.gk_pflege()
    assert not a.liefere(auftrag, {"status": "ok"})  # nicht mehr gehalten: nichts geschrieben
    assert dateien(ordner.ergebnisse) == []
    (ordner.ergebnisse / f"{auftrag['id']}.json").write_text('{"status": "ok"}', encoding="utf-8")  # böswillig
    g.gk_pflege()
    assert dateien(ordner.ergebnisse) == []


# ── Kriterium 3: Kern wartet nie ───────────────────────────────────────────────────────────────


def test_aufraeumen_kehrt_mit_haengendem_arbeiter_sofort_zurueck(tmp_path):
    g, ordner, uhr = aufbau(tmp_path)
    arbeiter(tmp_path, uhr).herzschlag()  # lebt, bearbeitet aber nie
    beginn = time.monotonic()
    assert g.aufraeumen(DIALOG) is not None
    assert time.monotonic() - beginn < 1.0
    assert len(dateien(ordner.offen)) == 1
    assert not (tmp_path / "brain" / "verlauf").exists()  # der Kern schreibt bei lebendem Arbeiter nicht in den Vault


def test_merk_dir_wirkt_sofort_auch_bei_lebendem_arbeiter(tmp_path):
    g, _, uhr = aufbau(tmp_path)
    arbeiter(tmp_path, uhr).herzschlag()
    assert g.merke("Der Hund heißt Bello")
    assert "Bello" in (tmp_path / "memory" / "users" / "stefan.md").read_text(encoding="utf-8")


# ── Kriterium 4: Rückfall ──────────────────────────────────────────────────────────────────────


def _rueckfall_geprueft(tmp_path, g):
    notiz = (tmp_path / "brain" / "verlauf" / "2026" / "2026-12-17.md").read_text(encoding="utf-8")
    assert notiz.count("Es ging um den Cronjob.") == 1
    profil = _eingang(tmp_path)  # TASK-152: Merkpunkt aus der Zusammenfassung ist Vorschlag, nicht Profil
    assert profil.count("Bello") == 1
    assert "quelle: rueckfall" in (tmp_path / "brain" / "memory" / "_eingang" / "unsortiert.md").read_text(
        encoding="utf-8")


def test_rueckfall_bei_fehlendem_herzschlag_nach_90_sekunden(tmp_path):
    g, ordner, uhr = aufbau(tmp_path)
    a = arbeiter(tmp_path, uhr)
    a.herzschlag()
    g.aufraeumen(DIALOG)
    uhr.vorspulen(60)
    g.gk_pflege()
    assert len(dateien(ordner.offen)) == 1  # noch kein Rückfall: der Herzschlag ist erst 60 s alt
    uhr.vorspulen(60)
    g.gk_pflege()
    assert dateien(ordner.offen) == [] and len(dateien(ordner.erledigt)) == 1
    _rueckfall_geprueft(tmp_path, g)
    g.gk_pflege()  # nichts wird doppelt verarbeitet
    _rueckfall_geprueft(tmp_path, g)


def test_rueckfall_nach_ablauf_der_frist_trotz_lebendem_herzschlag(tmp_path):
    g, ordner, uhr = aufbau(tmp_path, frist_s=180)
    a = arbeiter(tmp_path, uhr)
    a.herzschlag()
    g.aufraeumen(DIALOG)
    for _ in range(7):
        uhr.vorspulen(30)
        a.herzschlag()
        g.gk_pflege()
    _rueckfall_geprueft(tmp_path, g)


def test_rueckfall_wenn_der_arbeiter_kein_modell_meldet(tmp_path):
    g, ordner, uhr = aufbau(tmp_path)
    a = arbeiter(tmp_path, uhr, planer=lambda auftrag: None)  # kein Modell verfügbar
    a.herzschlag()
    g.aufraeumen(DIALOG)
    assert a.lauf_einmal() == 1
    g.gk_pflege()
    _rueckfall_geprueft(tmp_path, g)
    assert dateien(ordner.in_arbeit) == [] and dateien(ordner.ergebnisse) == []


def test_zweiter_auftrag_desselben_abschnitts_geht_nicht_verloren(tmp_path):
    g, ordner, uhr = aufbau(tmp_path)
    arbeiter(tmp_path, uhr).herzschlag()
    g.aufraeumen(DIALOG)
    uhr.vorspulen(700)
    arbeiter(tmp_path, uhr).herzschlag()
    g.aufraeumen(DIALOG)
    assert len(dateien(ordner.offen)) == 2


# ── Kriterium 5: aktiv: false ──────────────────────────────────────────────────────────────────


def test_aktiv_ist_in_der_vorgabe_aus():
    konf = lade(Path("/nonexistent-jarvis-test"))
    assert konf.gedaechtnis_ki.aktiv is False
    assert konf.gedaechtnis_ki.frist_s == 180 and konf.gedaechtnis_ki.herzschlag_ablauf_s == 90


# ── Kriterium 6/7: Fake-Modell, kein Netz, Laufzeitzustand ─────────────────────────────────────


def test_arbeiter_fuehrt_den_testplan_ueber_den_schreiber_aus_ohne_netz(tmp_path, monkeypatch):
    def gesperrt(*a, **k):
        raise AssertionError("Netzzugriff nicht erlaubt")

    monkeypatch.setattr(socket.socket, "connect", gesperrt)
    monkeypatch.setattr(socket, "create_connection", gesperrt)
    g, ordner, uhr = aufbau(tmp_path)
    a = arbeiter(tmp_path, uhr)
    a.herzschlag()
    g.aufraeumen(DIALOG)
    assert a.lauf_einmal() == 1
    g.gk_pflege()  # Ergebnis abholen
    notiz = (tmp_path / "brain" / "verlauf" / "2026" / "2026-12-17.md").read_text(encoding="utf-8")
    assert "Es ging um den Cronjob." in notiz and "^a-2026-12-17-01" in notiz
    themen = list((tmp_path / "brain" / "memory" / "themen").glob("memory_*.md"))
    assert len(themen) == 1  # Test-Plan: ein Thema mit einem Fakt aus dem Auftrag
    assert "Bello" in themen[0].read_text(encoding="utf-8")
    assert "Bello" in _eingang(tmp_path)  # TASK-152: Vorschlag statt Profil
    assert dateien(ordner.ergebnisse) == [] and len(dateien(ordner.erledigt)) == 1
    zeilen = [json.loads(z) for p in (tmp_path / "brain" / ".gk" / "journal").glob("*.jsonl")
              for z in p.read_text(encoding="utf-8").splitlines()]
    assert any(z["modell"] == "fake" for z in zeilen)


def test_arbeiter_schreibt_nur_in_gk_und_ueber_den_schreiber_in_den_vault(tmp_path):
    g, ordner, uhr = aufbau(tmp_path)
    a = arbeiter(tmp_path, uhr)
    a.herzschlag()
    g.aufraeumen(DIALOG)
    a.lauf_einmal()
    oben = {p.name for p in tmp_path.iterdir()} - {"xdg"}  # xdg: Konfigurationsordner der Testumgebung
    # ``index.sqlite``: abgeleiteter Suchindex mit der Tag-Statistik (TASK-124), jederzeit neu aufbaubar
    assert oben <= {"gk", "brain", "memory", "index.sqlite"}
    assert not any(p.name == "wortlaut" for p in tmp_path.iterdir())


def test_der_arbeiter_hat_keinen_openrouter_schluessel_und_keinen_netzcode():
    quelle = (Path(__file__).resolve().parents[1] / "src" / "jarvis" / "gk")
    for datei in quelle.glob("*.py"):
        text = datei.read_text(encoding="utf-8")
        assert "OPENROUTER" not in text and not re.search(r"^\s*(from|import)\s+(httpx|requests|urllib|socket)\b",
                                                          text, re.M), datei.name


# ── Nachbesserung Kritiker F-01 / Security SEC-F-04: Frist, Idempotenz, Herzschlag ─────────────


def _profil(tmp_path):
    # TASK-152 (SEC-F-31): Merkpunkte aus Zusammenfassungen sind Vorschlag im Eingang, nicht Profil
    return _eingang(tmp_path)


def _eingang(tmp_path):
    datei = tmp_path / "brain" / "memory" / "_eingang" / "vorschlaege.md"
    return datei.read_text(encoding="utf-8") if datei.is_file() else ""


def _journalzeilen(tmp_path):
    return [z for z in _eingang(tmp_path).splitlines() if "Merkpunkt aus Zusammenfassung" in z]


def test_frist_laeuft_ab_waehrend_der_arbeiter_plant_dann_schreibt_nur_der_rueckfall(tmp_path):
    g, ordner, uhr = aufbau(tmp_path, frist_s=180)

    def langsam(auftrag):
        uhr.vorspulen(200)
        g.gk_pflege()  # der Kern holt den Auftrag nach der Frist selbst zurück
        return fake_planer(auftrag)

    a = arbeiter(tmp_path, uhr, planer=langsam)
    a.herzschlag()
    g.aufraeumen(DIALOG)
    a.bearbeite(a.nimm_naechsten())
    assert _profil(tmp_path).count("Der Hund heißt Bello") == 1
    assert sum("Bello" in z for z in _journalzeilen(tmp_path)) == 1
    assert not list((tmp_path / "brain" / "memory" / "themen").glob("*.md"))  # kein Thema trotz Rückfall
    assert dateien(ordner.ergebnisse) == []


def test_zweimal_bearbeiteter_auftrag_schreibt_je_merkpunkt_genau_einmal(tmp_path):
    g, ordner, uhr = aufbau(tmp_path)
    a = arbeiter(tmp_path, uhr)
    a.herzschlag()
    g.aufraeumen(DIALOG)
    auftrag = a.nimm_naechsten()
    a.bearbeite(auftrag)
    a.bearbeite(auftrag)
    assert _profil(tmp_path).count("Der Hund heißt Bello") == 1
    assert sum("Bello" in z for z in _journalzeilen(tmp_path)) == 1
    assert len(list((tmp_path / "brain" / "memory" / "themen").glob("*.md"))) == 1


def test_herzschlag_wird_je_auftrag_erneuert(tmp_path):
    g, ordner, uhr = aufbau(tmp_path)
    a = arbeiter(tmp_path, uhr, planer=lambda auftrag: (uhr.vorspulen(60), fake_planer(auftrag))[1])
    a.herzschlag()
    g.aufraeumen(DIALOG)
    uhr.vorspulen(700)
    a.herzschlag()
    g.aufraeumen(DIALOG)
    assert a.lauf_einmal() == 2
    assert ordner.lebt()  # ohne Erneuerung je Auftrag wären nach 120 s über 90 s vergangen


def test_rueckfall_bei_gesperrtem_profil_wiederholt_sich_nicht_bei_jeder_pflege(tmp_path):
    (tmp_path / "memory" / "users").mkdir(parents=True)
    (tmp_path / "memory" / "users" / "stefan.md").write_text("---\ngesperrt: true\n---\nVon Hand.\n", encoding="utf-8")
    g, ordner, uhr = aufbau(tmp_path, frist_s=180)
    a = arbeiter(tmp_path, uhr)
    a.herzschlag()
    g.aufraeumen(DIALOG)
    for _ in range(7):
        uhr.vorspulen(30)
        a.herzschlag()
        g.gk_pflege()
    g.gk_pflege()
    vorschlaege = (tmp_path / "brain" / "memory" / "_eingang" / "vorschlaege.md").read_text(encoding="utf-8")
    assert vorschlaege.count("Bello") == 1
    assert len(dateien(ordner.erledigt)) == 1
