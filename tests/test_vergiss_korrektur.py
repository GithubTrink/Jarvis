"""Korrekturrunde TASK-156 / TASK-166 (Review 2026-12-20 F-01, F-02, F-04, F-05, F-09; Security SEC-F-72 bis -76).
Alles in tmp_path, Fake-Modell, simulierte Uhr."""

from __future__ import annotations

import json
import os

import pytest

from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import (
    GrenzeUeberschritten,
    Lauf,
    PfadUnzulaessig,
    Schreiber,
)
from jarvis.core.notbremse import Notbremse
from jarvis.core.verlauf import Verlauf
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_gedaechtnis import frage
from tests.test_orchestrator import bauen, gueltig
from tests.test_ruecknahme import Aufbau, _journal
from tests.test_suche_vergiss import THEMEN, anlegen, fakt, gedaechtnis, register, thema

MEMORY = "brain/memory"
ALT = "memory_zebra-kolibri"


@pytest.fixture
def aufbau(tmp_path):
    return Aufbau(tmp_path)


def _sperren(pfad):
    """Sperrt die Datei: ``gesperrt: true`` (Themen) bzw. ``verwaltet: mensch`` (Themenliste, Tags.md)."""
    text = pfad.read_text(encoding="utf-8")
    neu = (text.replace("gesperrt: false", "gesperrt: true") if "gesperrt: false" in text
           else text.replace("verwaltet: jarvis", "verwaltet: mensch"))
    assert neu != text
    pfad.write_text(neu, encoding="utf-8")


def _mit_verweis(tmp_path, gesperrt=False):
    """Thema „Zebra Kolibri“, dazu „Cronjob“, das darauf verweist (optional gesperrt)."""
    anlegen(tmp_path, [thema("Zebra Kolibri"), thema("Cronjob"),
                       {"op": "verweis_setzen", "thema": "memory_cronjob", "auf": ALT}])
    cron = tmp_path / THEMEN / "memory_cronjob.md"
    assert f"[[{ALT}" in cron.read_text(encoding="utf-8")
    if gesperrt:
        _sperren(cron)
    return cron


def _schreiber(wurzel):
    return Schreiber(wurzel, SimulierteUhr(START), Schwaerzer())


def _alles(wurzel):
    return {p.relative_to(wurzel).as_posix(): p.read_bytes() for p in (wurzel / "brain").rglob("*")
            if p.is_file() and ".gk/" not in p.as_posix()}


# ── F-01 / SEC-F-72: verbleibende Links werden gemeldet, Sonderformen ersetzt ─────────────────────


def test_links_in_gesperrter_datei_werden_im_bericht_genannt_die_datei_bleibt(tmp_path):
    cron = _mit_verweis(tmp_path, gesperrt=True)
    vorher = cron.read_bytes()
    g, _ = gedaechtnis(tmp_path)
    bericht = g.vergiss_bericht("Kolibri")
    assert bericht.umbenannt == 1 and bericht.links_bleiben == ("cronjob",)
    assert cron.read_bytes() == vorher


def test_antwort_nennt_die_dateien_mit_altem_link_ohne_den_text(tmp_path):
    _mit_verweis(tmp_path, gesperrt=True)
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    antwort = frage(o, "Vergiss Kolibri")[0]
    assert "Links in" in antwort and "cronjob" in antwort and "alten Namen" in antwort
    assert "kolibri" not in antwort.lower()


def test_gesperrte_datei_deren_name_den_text_traegt_wird_in_der_antwort_nicht_genannt(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri"), thema("Kolibri Nest"),
                       {"op": "verweis_setzen", "thema": "memory_kolibri-nest", "auf": ALT}])
    _sperren(tmp_path / THEMEN / "memory_kolibri-nest.md")
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    antwort = frage(o, "Vergiss Kolibri")[0]
    assert "alten Namen" in antwort and "kolibri" not in antwort.lower()


def test_gesperrte_themenliste_mit_altem_link_wird_genannt(tmp_path):
    _mit_verweis(tmp_path)
    g, _ = gedaechtnis(tmp_path)
    g.hub_aktualisieren()
    hub = tmp_path / MEMORY / "MEMORY.md"
    assert ALT in hub.read_text(encoding="utf-8")
    _sperren(hub)
    vorher = hub.read_bytes()
    bericht = g.vergiss_bericht("Kolibri")
    assert "MEMORY.md" in bericht.links_bleiben and hub.read_bytes() == vorher


def test_gesperrte_tags_uebersicht_mit_altem_link_wird_genannt(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri")])
    register(tmp_path, linux={"thema": ALT})
    s = _schreiber(tmp_path)
    with s.lauf() as lauf:
        lauf.schreibe_tags_uebersicht(lauf._register())
    tags_md = tmp_path / MEMORY / "Tags.md"
    assert ALT in tags_md.read_text(encoding="utf-8")
    _sperren(tags_md)
    vorher = tags_md.read_bytes()
    g, _ = gedaechtnis(tmp_path)
    assert "Tags.md" in g.vergiss_bericht("Kolibri").links_bleiben and tags_md.read_bytes() == vorher


def test_tags_md_und_themenliste_tragen_nach_der_umbenennung_den_alten_namen_nicht_mehr(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri")])
    register(tmp_path, linux={"thema": ALT})
    g, _ = gedaechtnis(tmp_path)
    g.hub_aktualisieren()
    s = _schreiber(tmp_path)
    with s.lauf() as lauf:
        lauf.schreibe_tags_uebersicht(lauf._register())
    bericht = g.vergiss_bericht("Kolibri")
    assert bericht.umbenannt == 1 and bericht.links_bleiben == ()
    assert ALT not in (tmp_path / MEMORY / "Tags.md").read_text(encoding="utf-8")
    assert ALT not in (tmp_path / MEMORY / "MEMORY.md").read_text(encoding="utf-8")


def test_links_mit_dateiendung_und_ordner_werden_ersetzt(tmp_path):
    cron = _mit_verweis(tmp_path)
    s = _schreiber(tmp_path)
    with s.lauf() as lauf:
        text = cron.read_text(encoding="utf-8")
        lauf._schreibe_thema(f"{THEMEN}/memory_cronjob.md",
                             text.replace(f"- [[{ALT}]]", f"- [[{ALT}]]\n- [[{ALT}.md]]\n- [[themen/{ALT}|X]]\n"
                                                         f"- [[{ALT}.md#Abs]]", 1), "test")
    g, _ = gedaechtnis(tmp_path)
    bericht = g.vergiss_bericht("Kolibri")
    assert bericht.umbenannt == 1 and bericht.links_bleiben == ()
    neu = cron.read_text(encoding="utf-8")
    assert "kolibri" not in neu.lower() and "[[memory_entfernt-1.md]]" in neu and "[[themen/memory_entfernt-1]]" in neu


# ── F-02 (PO a): Wortteile wie die Suche ───────────────────────────────────────────────────────────


def test_vergiss_trifft_wortteile_wie_die_suche(tmp_path):
    anlegen(tmp_path, [thema("Pflege der Zebrafinken"),
                       fakt("pflege-der-zebrafinken", "Der Zebrafink heißt Karl"),
                       fakt("pflege-der-zebrafinken", "Zebrafinken brauchen Hirse"),
                       fakt("pflege-der-zebrafinken", "Die Katze heißt Mimi")])
    eingang = tmp_path / MEMORY / "_eingang" / "vorschlaege.md"
    eingang.parent.mkdir(parents=True, exist_ok=True)
    eingang.write_text("# Vorschläge\n\n- Zebrafinken im Garten\n- Anderes\n", encoding="utf-8")
    assert Verlauf(tmp_path, SimulierteUhr(START)).suchen("Zebrafink")[0] != ""
    g, _ = gedaechtnis(tmp_path)
    bericht = g.vergiss_bericht("Zebrafink")
    assert bericht.themen >= 2 and bericht.eingang == 1 and bericht.umbenannt == 1
    text = "\n".join(p.read_text(encoding="utf-8") for p in (tmp_path / THEMEN).glob("*.md"))
    assert "ebrafink" not in text and "Die Katze heißt Mimi" in text
    assert "ebrafink" not in eingang.read_text(encoding="utf-8") and "Anderes" in eingang.read_text(encoding="utf-8")
    assert "Thema" not in Verlauf(tmp_path, SimulierteUhr(START)).suchen("Zebrafink")[0]


def test_vergiss_trifft_kein_wort_das_laenger_ist_als_das_token(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("cronjob", "Der Zebrafink singt")])
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss_bericht("Zebrafinkenstall").gesamt == 0


# ── F-05 (PO b): die Notbremse zählt je Lauf ───────────────────────────────────────────────────────


def test_notbremse_zaehlt_einen_lauf_nur_einmal(tmp_path):
    n = Notbremse(tmp_path, SimulierteUhr(START))
    assert n.zaehle_ruecknahme("lauf-a") is False and n.zaehle_ruecknahme("lauf-a") is False
    assert json.loads((tmp_path / "notbremse.json").read_text(encoding="utf-8"))["anzahl"] == 1
    assert n.zaehle_ruecknahme("lauf-b") is False and n.zaehle_ruecknahme("lauf-c") is True
    assert n.zaehle_ruecknahme("lauf-c") is False and n.aktiv()


def test_notbremse_liest_alten_zustand_ohne_laufliste_und_zaehlt_ohne_kennung_wie_bisher(tmp_path):
    uhr = SimulierteUhr(START)
    (tmp_path / "notbremse.json").write_text(json.dumps({"tag": uhr.jetzt().date().isoformat(), "anzahl": 2}),
                                             encoding="utf-8")
    n = Notbremse(tmp_path, uhr)
    assert n.zaehle_ruecknahme() is True and n.aktiv()


def test_teil_und_rest_ruecknahme_desselben_laufs_zaehlen_einmal(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen_juengsten()
    aufbau.s.zuruecknehmen(kennung)
    zustand = json.loads((aufbau.wurzel / "gk" / "notbremse.json").read_text(encoding="utf-8"))
    assert zustand["anzahl"] == 1


# ── F-04: Status „teilweise zurückgenommen“ ────────────────────────────────────────────────────────


def test_laeufe_zeigt_teil_ruecknahme_mit_eigenem_status_bis_der_rest_zurueck_ist(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen_juengsten()
    assert next(i for i in aufbau.s.laeufe(10) if i.lauf == kennung).status == "teilweise_zurueckgenommen"
    aufbau.s.zuruecknehmen(kennung)
    assert next(i for i in aufbau.s.laeufe(10) if i.lauf == kennung).status == "zurueckgenommen"


# ── F-09 ───────────────────────────────────────────────────────────────────────────────────────────


def test_antwort_bei_unzulaessigem_journalpfad_sagt_das_nicht_symlink(aufbau, monkeypatch):
    aufbau.lauf_mit_aenderungen()

    def schlecht(self, rel):
        raise PfadUnzulaessig("Das Journal nennt einen Pfad, den der Schreiber nie schreibt")

    monkeypatch.setattr(Lauf, "_ruecknahme_ziel", schlecht)
    antwort = Gedaechtnis(aufbau.wurzel, aufbau.uhr, lambda t: "x").zuruecknehmen_letzten()
    assert "Journal" in antwort and "Symlink" not in antwort and "nichts geändert" in antwort


def test_vergiss_benennt_bereits_entfernte_themen_nicht_erneut_um(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri"), thema("Cronjob")])
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss_bericht("Kolibri").umbenannt == 1
    assert (tmp_path / THEMEN / "memory_entfernt-1.md").is_file()
    assert g.vergiss_bericht("entfernt").umbenannt == 0
    assert (tmp_path / THEMEN / "memory_entfernt-1.md").is_file()


def test_rest_ruecknahme_legt_keinen_zweiten_vorschlag_fuer_dieselbe_datei_ab(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    thema_datei = aufbau.wurzel / THEMEN / "memory_cronjob-einrichten.md"
    thema_datei.write_text(thema_datei.read_text(encoding="utf-8") + "\nvon Hand\n", encoding="utf-8")
    teil = aufbau.s.zuruecknehmen_juengsten()
    assert teil is not None and teil.konflikte
    aufbau.s.zuruecknehmen(kennung)
    vorschlaege = (aufbau.wurzel / MEMORY / "_eingang" / "vorschlaege.md").read_text(encoding="utf-8")
    assert vorschlaege.count("zuruecknehmen") == 1


def test_zwischenspeicher_entfernen_ist_gegen_einen_zweiten_thread_sicher(aufbau):
    aufbau.lauf_mit_aenderungen()
    fremd = aufbau.wurzel / "brain" / ".gk" / "journal" / "1999-01-01.jsonl"

    class Zickig(dict):
        def __delitem__(self, key):  # ein anderer Thread war schneller
            super().pop(key, None)
            raise KeyError(key)

    speicher = Zickig(aufbau.s._journal_speicher)
    speicher[fremd] = ((0, 0, 0, 0), [])
    aufbau.s._journal_speicher = speicher
    aufbau.s.journal_zeilen()
    assert fremd not in aufbau.s._journal_speicher


# ── SEC-F-74: Zwischenspeicher des Journals ────────────────────────────────────────────────────────


def test_ersetzte_journaldatei_mit_gleicher_groesse_und_zeit_wird_erkannt(aufbau):
    aufbau.lauf_mit_aenderungen()
    vorher = aufbau.s.journal_zeilen()
    datei = next((aufbau.wurzel / "brain" / ".gk" / "journal").glob("*.jsonl"))
    stat = datei.stat()
    inhalt = datei.read_text(encoding="utf-8")
    kennung = vorher[0]["lauf"]
    neu = datei.with_name("ersatz.tmp")
    neu.write_text(inhalt.replace(kennung, kennung[:-1] + ("0" if kennung[-1] != "0" else "1")), encoding="utf-8")
    assert neu.stat().st_size == stat.st_size
    os.replace(neu, datei)
    os.utime(datei, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert aufbau.s.journal_zeilen() != vorher


def test_journal_zeilen_liefert_kopien(aufbau):
    aufbau.lauf_mit_aenderungen()
    zeilen = aufbau.s.journal_zeilen()
    zeilen[0]["lauf"] = "veraendert"
    assert aufbau.s.journal_zeilen()[0]["lauf"] != "veraendert"


# ── SEC-F-73: Register und Tags.md gehören in die Transaktion ──────────────────────────────────────


@pytest.mark.parametrize("fehler", [OSError("platte"), GrenzeUeberschritten("grenze")])
def test_fehler_mitten_in_der_umbenennung_laesst_register_und_tags_md_unveraendert(tmp_path, monkeypatch, fehler):
    anlegen(tmp_path, [thema("Zebra Kolibri")])
    register(tmp_path, linux={"thema": ALT})
    s = _schreiber(tmp_path)
    with s.lauf() as lauf:
        lauf.schreibe_tags_uebersicht(lauf._register())
    vorher = _alles(tmp_path)
    register_vorher = (tmp_path / "brain" / ".gk" / "tags.json").read_bytes()
    echt = Lauf.schreibe_tags_uebersicht

    def mit_fehler(self, reg):
        echt(self, reg)  # Tags.md ist schon neu geschrieben, dann scheitert es
        raise fehler

    monkeypatch.setattr(Lauf, "schreibe_tags_uebersicht", mit_fehler)
    with pytest.raises(type(fehler)), s.lauf() as lauf:
        lauf.thema_umbenennen(ALT, "memory_entfernt-1")
    assert (tmp_path / "brain" / ".gk" / "tags.json").read_bytes() == register_vorher
    assert _alles(tmp_path) == vorher


# ── SEC-F-75: Mensch gewinnt beim Zurückrollen und bei Handänderung während der Umbenennung ────────


def test_handaenderung_waehrend_der_umbenennung_laesst_nur_diese_datei_aus(tmp_path, monkeypatch):
    cron = _mit_verweis(tmp_path)
    s = _schreiber(tmp_path)
    echt = Lauf._schreibe_thema

    def mit_handaenderung(self, rel, text, op):
        if op == "verweis_umbenennen":
            cron.write_text(cron.read_text(encoding="utf-8") + "\nWICHTIGE HANDNOTIZ\n", encoding="utf-8")
        return echt(self, rel, text, op)

    monkeypatch.setattr(Lauf, "_schreibe_thema", mit_handaenderung)
    with s.lauf() as lauf:
        bleibt = lauf.thema_umbenennen(ALT, "memory_entfernt-1")
    assert bleibt == [f"{THEMEN}/memory_cronjob.md"]
    assert (tmp_path / THEMEN / "memory_entfernt-1.md").is_file() and not (tmp_path / THEMEN / f"{ALT}.md").exists()
    assert "WICHTIGE HANDNOTIZ" in cron.read_text(encoding="utf-8")


def test_zurueckrollen_ueberschreibt_keine_gleichzeitige_handaenderung(tmp_path, monkeypatch):
    cron = _mit_verweis(tmp_path)
    anlegen(tmp_path, [thema("Amsel")])
    amsel = tmp_path / THEMEN / "memory_amsel.md"
    s = _schreiber(tmp_path)
    alt_cron = cron.read_bytes()

    def spaeter_fehler(self, reg):
        cron.write_text(cron.read_text(encoding="utf-8") + "\nWICHTIGE HANDNOTIZ\n", encoding="utf-8")
        raise OSError("platte")

    monkeypatch.setattr(Lauf, "schreibe_tags_uebersicht", spaeter_fehler)
    register(tmp_path, linux={"thema": ALT})
    with pytest.raises(OSError), s.lauf() as lauf:
        lauf.thema_umbenennen(ALT, "memory_entfernt-1")
    assert "WICHTIGE HANDNOTIZ" in cron.read_text(encoding="utf-8")  # die Handänderung bleibt
    assert (tmp_path / THEMEN / f"{ALT}.md").is_file() and not (tmp_path / THEMEN / "memory_entfernt-1.md").exists()
    assert amsel.is_file() and alt_cron != cron.read_bytes()
    zeilen = [z for z in _journal(tmp_path) if z["op"] == "op_zurueck" and z["datei"].endswith("memory_cronjob.md")]
    assert zeilen and zeilen[-1]["status"] == "konflikt"  # der Verzicht ist vermerkt


# ── SEC-F-76: Namenswahl und Grund in der Antwort ──────────────────────────────────────────────────


def test_haengender_symlink_blockiert_die_namenswahl_nicht(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri")])
    (tmp_path / THEMEN / "memory_entfernt-1.md").symlink_to(tmp_path / "nirgendwo.md")
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss_bericht("Kolibri").umbenannt == 1
    assert (tmp_path / THEMEN / "memory_entfernt-2.md").is_file()


def test_name_ist_im_ganzen_vault_eindeutig(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri")])
    fremd = tmp_path / "brain" / "Notizen" / "memory_entfernt-1.md"
    fremd.parent.mkdir(parents=True)
    fremd.write_text("Von mir.\n", encoding="utf-8")
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss_bericht("Kolibri").umbenannt == 1
    assert (tmp_path / THEMEN / "memory_entfernt-2.md").is_file()


def test_technischer_fehler_wird_in_der_antwort_nicht_als_gesperrt_bezeichnet(tmp_path, monkeypatch):
    anlegen(tmp_path, [thema("Zebra Kolibri")])

    def grenze(self, alt, neu):
        raise GrenzeUeberschritten("grenze")

    monkeypatch.setattr(Lauf, "thema_umbenennen", grenze)
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss_bericht("Kolibri").name_bleibt == 1
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    antwort = frage(o, "Vergiss Kolibri")[0]
    assert "gesperrt" not in antwort and "technisch" in antwort and "Name" in antwort

