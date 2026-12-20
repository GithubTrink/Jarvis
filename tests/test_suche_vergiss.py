"""TASK-132: Suche über Themen und Tags, „Vergiss …“ über Themendateien (Konzept §9.13, ARCH-011)."""

from __future__ import annotations

import json
import sqlite3
import threading

from jarvis import sicherung
from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import Grenzen, Schreiber, schreibsperre
from jarvis.core.verlauf import Verlauf
from jarvis.gk.statistik import Tagstatistik
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_gedaechtnis import frage
from tests.test_orchestrator import bauen, gueltig

THEMEN = "brain/memory/themen"
QUELLE = "a-2026-12-17-01"


def anlegen(wurzel, ops):
    s = Schreiber(wurzel, SimulierteUhr(START), Schwaerzer(), grenzen=Grenzen())
    with s.lauf() as lauf:
        return lauf.fuehre_aus(ops, {QUELLE})


def thema(titel, tags=("technik/linux",), kurz="Kurzfassung."):
    return {"op": "thema_anlegen", "titel": titel, "tags": list(tags), "kurz": kurz}


def fakt(name, text):
    return {"op": "fakt_hinzufuegen", "thema": f"memory_{name.lower()}", "text": text, "quelle": QUELLE}


def register(wurzel, **tags):
    """Tag-Register (``brain/.gk/tags.json``); nur Tags des Registers sind über den Wortlaut suchbar."""
    ziel = wurzel / "brain" / ".gk" / "tags.json"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    eintraege = {n: {"status": "aktiv", "synonyme": [], "thema": None, "erst": "2026-12-01", "zuletzt": "2026-12-17",
                     "anzahl": 3, "quelle": "dialog", **felder} for n, felder in tags.items()}
    ziel.write_text(json.dumps({"schema": 1, "tags": eintraege}), encoding="utf-8")


def aufbau(wurzel):
    uhr = SimulierteUhr(START)
    return Verlauf(wurzel, uhr), uhr


def zeilen_index(wurzel):
    db = sqlite3.connect(wurzel / "index.sqlite")
    try:
        return (sorted(db.execute("SELECT text, datum, art, quelle FROM suche").fetchall()),
                sorted(db.execute("SELECT name, stand FROM quellen").fetchall()))
    finally:
        db.close()


# ── Kriterium 1: Quellenart t, Kopfdaten nicht als Fließtext, Archiv/Eingang gekennzeichnet, Neuaufbau ────


def test_themendatei_ist_im_index_kopfdaten_und_anker_nicht(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    v, _ = aufbau(tmp_path)
    markdown, _ = v.suchen("Router")
    assert "Router" in markdown and "Thema" in markdown and "^f-" not in markdown
    assert v.suchen("jarvis")[0] == ""  # ``verwaltet: jarvis`` steht im Kopf, nicht im Fließtext
    assert v.suchen("aktiv")[0] == ""
    assert {art for _, _, art, _ in zeilen_index(tmp_path)[0]} == {"t"}


def test_archiv_und_eingang_sind_auffindbar_und_gekennzeichnet(tmp_path):
    anlegen(tmp_path, [thema("Neu"), fakt("Neu", "Das Zebra lebt im Zoo")])
    quelle = (tmp_path / THEMEN / "memory_neu.md").read_text(encoding="utf-8")
    for ordner, wort in (("_archiv", "Giraffe"), ("_eingang", "Pinguin")):
        (tmp_path / "brain" / "memory" / ordner).mkdir(parents=True)
        (tmp_path / "brain" / "memory" / ordner / "memory_x.md").write_text(
            quelle.replace("Zebra", wort), encoding="utf-8")
    v, _ = aufbau(tmp_path)
    assert "Archiv" in v.suchen("Giraffe")[0] and "Eingang" in v.suchen("Pinguin")[0]
    assert "Archiv" not in v.suchen("Zebra")[0] and "Eingang" not in v.suchen("Zebra")[0]


def test_neuaufbau_aus_den_dateien_ergibt_denselben_index(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller"),
                       thema("Urlaub", ("familie/urlaub",)), fakt("Urlaub", "Das Hotel liegt am Meer")])
    v, _ = aufbau(tmp_path)
    v.protokolliere("user", "Wie wird das Wetter in Hamburg?")
    v.suchen("Router")
    erster = zeilen_index(tmp_path)
    (tmp_path / "index.sqlite").unlink()
    v2, _ = aufbau(tmp_path)
    v2.suchen("Router")
    assert zeilen_index(tmp_path) == erster


def test_geaenderte_themendatei_wird_neu_gelesen_geloeschte_verschwindet(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    v, _ = aufbau(tmp_path)
    assert v.suchen("Router")[0]
    (tmp_path / THEMEN / "memory_cronjob.md").unlink()
    assert v.suchen("Router")[0] == ""


# ── Kriterium 2: Suche nach Tag ───────────────────────────────────────────────────────────────────


def test_suche_nach_tag_liefert_wortlaut_und_thema_ohne_interne_felder(tmp_path):
    anlegen(tmp_path, [thema("Cronjob", ("technik/linux",)), fakt("Cronjob", "Nachts um drei")])
    register(tmp_path, **{"technik/linux": {}})
    v, _ = aufbau(tmp_path)
    kennung = v.protokolliere("user", "Wie sichere ich Daten?", tags=["technik/linux"], tags_quelle="modell")
    v.protokolliere("assistant", "Mit rsync.", zu=kennung, art="antwort", tags=["technik/linux"],
                    tags_quelle="modell")
    markdown, sprech = v.suchen("Was haben wir zu Linux besprochen?")
    assert "Cronjob" in markdown and "17.12.2026" in markdown and sprech.startswith("Ich habe")
    for intern in (kennung, "tags_quelle", "modell", "abschnitt", "2026-12-17-0"):
        assert intern not in markdown
    assert v.suchen("Wie sichere ich Daten?")[0]  # der Fließtext bleibt wie bisher auffindbar


def test_suche_nach_tag_findet_auch_tagesnotizen_aus_der_tag_statistik(tmp_path):
    notiz = tmp_path / "brain" / "verlauf" / "2026" / "2026-12-16.md"
    notiz.parent.mkdir(parents=True)
    notiz.write_text("---\ntyp: tagesnotiz\n---\n## Abend\nEs ging um Sicherungen.\nTags: #technik/linux\n"
                     "^a-2026-12-16-1\n", encoding="utf-8")
    register(tmp_path, **{"technik/linux": {}})
    v, uhr = aufbau(tmp_path)
    assert v.suchen("Linux")[0] == ""  # ohne Lauf des Arbeiters gibt es die Tabelle nicht; die Suche baut sie nie
    Tagstatistik(tmp_path, uhr).aktualisiere()
    markdown, _ = v.suchen("Linux")
    assert "16.12.2026" in markdown and "Tagesnotiz" in markdown and "2026-12-16-1" not in markdown


def test_tags_ausserhalb_des_registers_sind_ueber_den_wortlaut_nicht_suchbar(tmp_path):
    register(tmp_path, **{"technik/linux": {}})
    v, _ = aufbau(tmp_path)
    v.protokolliere("assistant", "Es gibt Kaffee.", tags=["nurimtag"], tags_quelle="modell")
    assert v.suchen("nurimtag")[0] == ""


def test_synonym_wird_beim_lesen_aufgeloest_alte_zeilen_bleiben_auffindbar(tmp_path):
    register(tmp_path, **{"technik/linux": {"synonyme": ["gnulinux"]}, "gnulinux": {"status": "ersetzt"}})
    v, _ = aufbau(tmp_path)
    v.protokolliere("assistant", "Es gibt Kaffee.", tags=["gnulinux"], tags_quelle="modell")
    assert "17.12.2026" in v.suchen("Linux")[0] and "17.12.2026" in v.suchen("gnulinux")[0]


# ── Kriterium 6: inkrementell, ohne Schreibsperre ─────────────────────────────────────────────────


def test_500_themendateien_werden_nur_bei_aenderung_neu_gelesen(tmp_path):
    anlegen(tmp_path, [thema("Basis"), fakt("Basis", "Grundstein")])
    vorlage = (tmp_path / THEMEN / "memory_basis.md").read_text(encoding="utf-8")
    for i in range(500):
        (tmp_path / THEMEN / f"memory_t{i:03d}.md").write_text(vorlage.replace("Grundstein", f"Fakt{i:03d}"),
                                                              encoding="utf-8")
    v, _ = aufbau(tmp_path)
    v.suchen("Fakt007")
    assert v.gelesen == 501
    v.suchen("Fakt008")
    assert v.gelesen == 501
    ziel = tmp_path / THEMEN / "memory_t042.md"
    ziel.write_text(ziel.read_text(encoding="utf-8").replace("Fakt042", "Neuwort042"), encoding="utf-8")
    assert v.suchen("Neuwort042")[0]
    assert v.gelesen == 502


def test_zweite_suche_liest_keine_themen_und_wortlautdateien_erneut(tmp_path, monkeypatch):
    """Korrekturrunde F-01: gezählt werden alle tatsächlichen Dateilesungen, nicht nur der Index-Abgleich."""
    from pathlib import Path
    anlegen(tmp_path, [thema("Basis"), fakt("Basis", "Grundstein")])
    vorlage = (tmp_path / THEMEN / "memory_basis.md").read_text(encoding="utf-8")
    for i in range(500):
        (tmp_path / THEMEN / f"memory_t{i:03d}.md").write_text(vorlage.replace("Grundstein", f"Fakt{i:03d}"),
                                                              encoding="utf-8")
    register(tmp_path, **{"technik/linux": {}})
    v, _ = aufbau(tmp_path)
    for tag in ("2026-12-15", "2026-12-16", "2026-12-17"):
        v._wortlaut.mkdir(parents=True, exist_ok=True)
        (v._wortlaut / f"{tag}.jsonl").write_text(json.dumps({"id": f"{tag}-1", "rolle": "user", "text": "Hallo",
                                                              "tags": ["technik/linux"]}) + "\n", encoding="utf-8")
    v.suchen("linux")
    gelesen: list[str] = []
    original = Path.read_text

    def zaehlend(self, *a, **k):
        if self.suffix in (".md", ".jsonl") and "brain/memory" in str(self) or self.suffix == ".jsonl":
            gelesen.append(self.name)
        return original(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", zaehlend)
    antwort = v.suchen("linux")
    assert antwort[0]
    assert gelesen == []


def test_suche_laeuft_ohne_schreibsperre_und_aendert_nichts_am_gedaechtnis(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    vorher = {p: p.read_bytes() for p in (tmp_path / "brain").rglob("*") if p.is_file()}
    v, _ = aufbau(tmp_path)
    ergebnis = []
    with schreibsperre(tmp_path):
        t = threading.Thread(target=lambda: ergebnis.append(v.suchen("Router")))
        t.start()
        t.join(5)
    assert not t.is_alive() and ergebnis and "Router" in ergebnis[0][0]
    assert {p: p.read_bytes() for p in (tmp_path / "brain").rglob("*") if p.is_file()} == vorher


# ── Kriterium 3: „Vergiss …“ wirkt auf Themendateien ──────────────────────────────────────────────


def gedaechtnis(wurzel):
    uhr = SimulierteUhr(START)
    return Gedaechtnis(wurzel, uhr, None), uhr


def test_vergiss_verschiebt_fakt_zeilen_in_den_papierkorb_und_erzeugt_die_themenliste_neu(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller"),
                       fakt("Cronjob", "Die Sicherung läuft nachts")])
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss("Router Keller") == 1
    text = (tmp_path / THEMEN / "memory_cronjob.md").read_text(encoding="utf-8")
    assert "Router" not in text and "Die Sicherung läuft nachts" in text and "## Fakten" in text
    korb = list((tmp_path / "brain" / ".gk" / "papierkorb").rglob("memory_cronjob.md.entfernt.txt"))
    assert len(korb) == 1 and "Router" in korb[0].read_text(encoding="utf-8")
    assert list((tmp_path / "brain" / ".gk" / "versionen").rglob("memory_cronjob.md"))
    ops = [z for z in (tmp_path / "brain" / ".gk" / "journal").glob("*.jsonl")][0].read_text(encoding="utf-8")
    assert "zeilen_entfernen" in ops and "hub_erzeugen" in ops
    hub = (tmp_path / "brain" / "memory" / "MEMORY.md").read_text(encoding="utf-8")
    assert "[[memory_cronjob" in hub or "Cronjob" in hub


def test_vergiss_lässt_themenliste_und_kopfdaten_der_themen_unberuehrt(tmp_path):
    anlegen(tmp_path, [thema("Cronjob", kurz="Sicherung sichern."), fakt("Cronjob", "Der Router steht im Keller")])
    g, _ = gedaechtnis(tmp_path)
    g.hub_aktualisieren()
    assert g.vergiss("Router") == 1
    text = (tmp_path / THEMEN / "memory_cronjob.md").read_text(encoding="utf-8")
    assert "Sicherung sichern." in text  # eine Kurzfassung ohne den Text bleibt (TASK-156)
    assert "- [[" in (tmp_path / "brain" / "memory" / "MEMORY.md").read_text(encoding="utf-8")


def test_gesperrte_themendatei_bleibt_unveraendert_rueckgabe_minus_eins(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    ziel = tmp_path / THEMEN / "memory_cronjob.md"
    ziel.write_text(ziel.read_text(encoding="utf-8").replace("gesperrt: false", "gesperrt: true"), encoding="utf-8")
    vorher = ziel.read_bytes()
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss("Router") == -1
    assert ziel.read_bytes() == vorher
    assert not list((tmp_path / "brain" / ".gk" / "papierkorb").rglob("*.entfernt.txt"))


def test_handgeaenderte_themendatei_bleibt_unveraendert_rueckgabe_minus_eins(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    ziel = tmp_path / THEMEN / "memory_cronjob.md"
    ziel.write_text(ziel.read_text(encoding="utf-8") + "\nVon Hand ergänzt.\n", encoding="utf-8")
    vorher = ziel.read_bytes()
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss("Router") == -1
    assert ziel.read_bytes() == vorher


def test_gesperrte_datei_verhindert_nicht_das_entfernen_in_den_anderen(tmp_path):
    anlegen(tmp_path, [thema("Alt"), fakt("Alt", "Der Router steht im Keller"),
                       thema("Neu"), fakt("Neu", "Der Router hat Strom")])
    gesperrt = tmp_path / THEMEN / "memory_alt.md"
    gesperrt.write_text(gesperrt.read_text(encoding="utf-8").replace("gesperrt: false", "gesperrt: true"),
                        encoding="utf-8")
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss("Router") == 1
    assert "Router" in gesperrt.read_text(encoding="utf-8")
    assert "Router" not in (tmp_path / THEMEN / "memory_neu.md").read_text(encoding="utf-8")


def test_vergiss_entfernt_auch_aus_dem_archiv(tmp_path):
    anlegen(tmp_path, [thema("Neu"), fakt("Neu", "Der Router steht im Keller")])
    (tmp_path / "brain" / "memory" / "_archiv").mkdir(parents=True)
    arch = tmp_path / "brain" / "memory" / "_archiv" / "memory_alt.md"
    arch.write_text((tmp_path / THEMEN / "memory_neu.md").read_text(encoding="utf-8"), encoding="utf-8")
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss("Router") == 2
    assert "Router" not in arch.read_text(encoding="utf-8")


# ── Kriterium 4: ehrliche Antwort ─────────────────────────────────────────────────────────────────


def test_antwort_nennt_wo_entfernt_wurde_und_was_bestehen_bleibt(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    frage(o, "Merk dir, dass der Router blau ist.")
    antwort = frage(o, "Vergiss Router")[0]
    assert antwort.startswith("Vergessen.")
    assert "Profil" in antwort and "Themen" in antwort
    for bleibt in ("Tagesnotizen", "Papierkorb", "30 Tage", "Vorzustände", "Sicherungen", "Pläne"):
        assert bleibt in antwort


def test_antwort_nennt_nur_den_ort_an_dem_etwas_entfernt_wurde(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    nur_themen = frage(o, "Vergiss Router")[0]
    assert "Themen" in nur_themen and "Profil" not in nur_themen
    frage(o, "Merk dir, dass der Hund Bello heißt.")
    nur_profil = frage(o, "Vergiss Bello")[0]
    assert "Profil" in nur_profil and "Themen" not in nur_profil.split("Bestehen")[0]


def test_antwort_bei_gesperrter_themendatei_sagt_nichts_entfernt(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    ziel = tmp_path / THEMEN / "memory_cronjob.md"
    ziel.write_text(ziel.read_text(encoding="utf-8").replace("gesperrt: false", "gesperrt: true"), encoding="utf-8")
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    assert "nichts entfernt" in frage(o, "Vergiss Router")[0]


def test_antwort_wenn_nichts_gespeichert_bleibt_wie_bisher(tmp_path):
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    assert frage(o, "Vergiss das Einhorn") == ["Dazu habe ich nichts gespeichert."]


# ── Kriterium 5: Index nach „Vergiss“ ─────────────────────────────────────────────────────────────


def test_nach_vergiss_ist_der_fakt_im_index_nicht_mehr_auffindbar(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    g, _ = gedaechtnis(tmp_path)
    v, _ = aufbau(tmp_path)
    assert "Router" in v.suchen("Keller")[0]
    assert g.vergiss("Router") == 1
    assert v.suchen("Keller")[0] == "" and v.suchen("Router")[0] == ""
    assert not any("Router" in z[0] for z in zeilen_index(tmp_path)[0])


def test_sicherungsstand_enthaelt_keine_index_datei(tmp_path):
    wurzel, ziel = tmp_path / "daten", tmp_path / "ziel"
    anlegen(wurzel, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    v, uhr = aufbau(wurzel)
    v.suchen("Router")
    assert (wurzel / "index.sqlite").exists()
    ziel.mkdir()
    stand = sicherung.sichere(wurzel, ziel, uhr.jetzt())
    namen = {p.name for p in stand.rglob("*") if p.is_file()}
    assert "index.sqlite" not in namen and "memory_cronjob.md" in namen


def test_themendatei_mit_bom_indiziert_den_kopf_nicht_und_titel_wird_maskiert(tmp_path):
    """SEC-F-58."""
    anlegen(tmp_path, [thema("Basis"), fakt("Basis", "Grundstein")])
    datei = tmp_path / THEMEN / "memory_basis.md"
    text = datei.read_text(encoding="utf-8").replace('kurz: "Kurzfassung."', 'kurz: "bomkopf"')
    datei.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))
    v, _ = aufbau(tmp_path)
    assert not v.suchen("bomkopf")[0] and v.suchen("Grundstein")[0]
    treffer = v._trefferzeile("2026-12-17", "t", "t:memory_basis", "a <b>x</b>")
    assert "<b>" not in treffer


# ── TASK-156: „Vergiss“ bereinigt auch Widersprüche, Eingang, Kurzfassung und Titel; der Wortlaut bleibt ──────


def wortlaut_schreiben(wurzel, text):
    ordner = wurzel / "wortlaut"
    ordner.mkdir(parents=True, exist_ok=True)
    zeile = {"id": "2026-12-17-1", "rolle": "user", "text": text}
    (ordner / "2026-12-17.jsonl").write_text(json.dumps(zeile) + "\n", encoding="utf-8")


def eingang_vorschlag(wurzel, text):
    s = Schreiber(wurzel, SimulierteUhr(START), Schwaerzer(), grenzen=Grenzen())
    with s.lauf() as lauf:
        lauf.vorschlag_ablegen("profil_ergaenzen", {"text": text}, "Profil gesperrt")


def test_vergiss_entfernt_widerspruch_eingang_kurzfassung_und_titel_der_wortlaut_bleibt(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri", kurz="Das Zebra Kolibri im Zoo."),
                       fakt("Zebra-Kolibri", "Zebra Kolibri frisst Heu"),
                       {"op": "widerspruch_melden", "thema": "memory_zebra-kolibri",
                        "text": "Zebra Kolibri ist angeblich blau", "quelle": QUELLE}])
    eingang_vorschlag(tmp_path, "Zebra Kolibri mag Wasser")
    wortlaut_schreiben(tmp_path, "Merk dir Zebra Kolibri heißt Karl")
    g, _ = gedaechtnis(tmp_path)
    v, _ = aufbau(tmp_path)
    assert v.suchen("Kolibri")[0] != ""
    bericht = g.vergiss_bericht("Zebra Kolibri")
    assert bericht.eingang == 1 and bericht.themen >= 4  # Fakt, Widerspruch, Kurzfassung, Titel
    for pfad in (tmp_path / THEMEN).glob("*.md"):
        assert "Kolibri" not in pfad.read_text(encoding="utf-8")
    assert "Kolibri" not in (tmp_path / "brain" / "memory" / "_eingang" / "vorschlaege.md").read_text(encoding="utf-8")
    markdown = v.suchen("Kolibri")[0]
    assert "Wortlaut" in markdown and "Thema" not in markdown and "Eingang" not in markdown
    assert not any(art in ("t", "ta", "te") and "Kolibri" in text for text, _, art, _ in zeilen_index(tmp_path)[0])


def test_vergiss_bereinigt_nur_die_kurzfassung_und_antwortet_nicht_nichts_gespeichert(tmp_path):
    anlegen(tmp_path, [thema("Cronjob", kurz="Der Pinguin wohnt im Keller."),
                       fakt("Cronjob", "Die Sicherung läuft nachts")])
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    antwort = frage(o, "Vergiss Pinguin")[0]
    assert antwort.startswith("Vergessen.") and "nichts gespeichert" not in antwort
    text = (tmp_path / THEMEN / "memory_cronjob.md").read_text(encoding="utf-8")
    assert "Pinguin" not in text and "Die Sicherung läuft nachts" in text
    hub = tmp_path / "brain" / "memory" / "MEMORY.md"
    assert not hub.exists() or "Pinguin" not in hub.read_text(encoding="utf-8")
    assert "kurz:" in text and "## Kurzfassung" in text  # Schema bleibt gültig


def test_antwort_nennt_wortlaut_und_wie_er_entfernt_wird(tmp_path):
    anlegen(tmp_path, [thema("Cronjob"), fakt("Cronjob", "Der Router steht im Keller")])
    eingang_vorschlag(tmp_path, "Router noch ein Vorschlag")
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    antwort = frage(o, "Vergiss Router")[0]
    assert "Wortlaut" in antwort and "Lösche den Verlauf" in antwort
    assert "Eingang" in antwort.split("Bestehen")[0]


def test_vergiss_laesst_gesperrten_titel_und_kurzfassung_unberuehrt(tmp_path):
    anlegen(tmp_path, [thema("Cronjob", kurz="Der Pinguin wohnt im Keller.")])
    ziel = tmp_path / THEMEN / "memory_cronjob.md"
    ziel.write_text(ziel.read_text(encoding="utf-8").replace("gesperrt: false", "gesperrt: true"), encoding="utf-8")
    vorher = ziel.read_bytes()
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss("Pinguin") == -1
    assert ziel.read_bytes() == vorher


# ── TASK-156 (SEC-F-68, PO 2026-12-20 Variante a): „Vergiss“ benennt Themendateien um, deren Name den Text trägt ──

def _ohne_text(wurzel, wort):
    """Das Wort steht weder in einem Dateinamen noch im Inhalt von Themen, MEMORY.md, Tags.md oder stand.json."""
    memory = wurzel / "brain" / "memory"
    namen = [p.name for p in memory.rglob("*.md") if "_eingang" not in p.parts]
    inhalte = [p.read_text(encoding="utf-8") for p in memory.rglob("*.md")]
    inhalte.append((wurzel / "brain" / ".gk" / "stand.json").read_text(encoding="utf-8"))
    assert not [n for n in namen if wort in n.lower()]
    assert not [i for i in inhalte if wort in i.lower()]


def test_vergiss_benennt_themendatei_um_und_pflegt_links_hub_stand_index_und_stamm(tmp_path):
    from jarvis.core.themen import Themenverzeichnis
    anlegen(tmp_path, [thema("Zebra Kolibri"), fakt("Zebra-Kolibri", "Zebra Kolibri frisst Heu"),
                       {"op": "thema_anlegen", "titel": "Katze", "kurz": "Eine Katze.", "tags": ["technik/linux"],
                        "oberthema": "memory_zebra-kolibri"},
                       thema("Cronjob"), fakt("Cronjob", "Die Sicherung läuft nachts"),
                       {"op": "verweis_setzen", "thema": "memory_cronjob", "auf": "memory_zebra-kolibri"}])
    register(tmp_path, linux={"thema": "memory_zebra-kolibri"})
    g, _ = gedaechtnis(tmp_path)
    v, _ = aufbau(tmp_path)
    assert v.suchen("Kolibri")[0] != ""
    bericht = g.vergiss_bericht("Zebra Kolibri")
    assert bericht.umbenannt == 2  # das Thema und das Unterthema (dessen Name trägt den Text ebenfalls)
    stamme = sorted(t.stamm for t in Themenverzeichnis(tmp_path).alle())
    assert len(stamme) == 3 and "memory_cronjob" in stamme and not any("kolibri" in s for s in stamme)
    _ohne_text(tmp_path, "kolibri")
    cron = (tmp_path / THEMEN / "memory_cronjob.md").read_text(encoding="utf-8")
    ziel = next(s for s in stamme if s.startswith("memory_entfernt"))
    assert f"[[{ziel}]]" in cron  # der Verweis folgt dem neuen Namen
    assert (tmp_path / THEMEN / f"{ziel}.md").is_file()
    hub = (tmp_path / "brain" / "memory" / "MEMORY.md").read_text(encoding="utf-8")
    assert ziel in hub
    assert json.loads((tmp_path / "brain" / ".gk" / "tags.json").read_text(encoding="utf-8"))["tags"]["linux"][
        "thema"] == ziel
    markdown = v.suchen("Kolibri")[0]  # gleicht den Index mit den Dateien ab
    assert "Thema" not in markdown
    assert not any("kolibri" in text.lower() or "kolibri" in name.lower()
                   for text, _, art, name in zeilen_index(tmp_path)[0] if art in ("t", "ta", "te"))
    assert not any("kolibri" in name.lower() for name, _ in zeilen_index(tmp_path)[1])


def test_umbenannte_namen_sind_im_vault_eindeutig_auch_im_archiv(tmp_path):
    anlegen(tmp_path, [thema("Zebra Eins"), thema("Zebra Zwei"), thema("Altes"),
                       {"op": "thema_archivieren", "thema": "memory_altes", "grund": "alt"}])
    (tmp_path / "brain" / "memory" / "_archiv" / "memory_entfernt-1.md").write_text(
        (tmp_path / "brain" / "memory" / "_archiv" / "memory_altes.md").read_text(encoding="utf-8"), encoding="utf-8")
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss_bericht("Zebra").umbenannt == 2
    namen = sorted(p.stem for p in (tmp_path / THEMEN).glob("*.md"))
    assert namen == ["memory_entfernt-2", "memory_entfernt-3"]


def test_gesperrte_datei_wird_nicht_umbenannt_antwort_sagt_es(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri"), thema("Zebra Fink")])
    gesperrt = tmp_path / THEMEN / "memory_zebra-kolibri.md"
    gesperrt.write_text(gesperrt.read_text(encoding="utf-8").replace("gesperrt: false", "gesperrt: true"),
                        encoding="utf-8")
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    antwort = frage(o, "Vergiss Zebra")[0]
    assert gesperrt.is_file() and not (tmp_path / THEMEN / "memory_zebra-fink.md").exists()
    assert "umbenannt" in antwort.lower() and "Name" in antwort and "bleibt" in antwort


def test_nur_gesperrte_datei_mit_text_im_namen_meldet_ehrlich_dass_der_name_bleibt(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri")])
    gesperrt = tmp_path / THEMEN / "memory_zebra-kolibri.md"
    gesperrt.write_text(gesperrt.read_text(encoding="utf-8").replace("gesperrt: false", "gesperrt: true"),
                        encoding="utf-8")
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    antwort = frage(o, "Vergiss Kolibri")[0]
    assert gesperrt.is_file() and "nichts gespeichert" not in antwort and "Name" in antwort


def test_von_hand_geaenderte_datei_mit_text_im_namen_wird_nicht_umbenannt(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri")])
    ziel = tmp_path / THEMEN / "memory_zebra-kolibri.md"
    ziel.write_text(ziel.read_text(encoding="utf-8") + "\nvon Hand\n", encoding="utf-8")
    g, _ = gedaechtnis(tmp_path)
    assert g.vergiss_bericht("Kolibri").name_bleibt == 1
    assert ziel.is_file()


def test_antwort_nennt_umbenennung(tmp_path):
    anlegen(tmp_path, [thema("Zebra Kolibri")])
    g, _ = gedaechtnis(tmp_path)
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    antwort = frage(o, "Vergiss Kolibri")[0]
    assert antwort.startswith("Vergessen.") and "umbenannt" in antwort.lower()
