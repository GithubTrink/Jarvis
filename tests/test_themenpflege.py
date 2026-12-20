"""TASK-124: Tag-Statistik (``tag_vorkommen``), Gruppenbildung und Auftrag ``themenpflege`` (Konzept §8.7, §7.1, §6.7).

Alles in tmp_path, mit Fake-Modell und festen Beispieldaten; die Werte sind von Hand nachgerechnet.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import replace
from datetime import timedelta

import pytest

from jarvis.config.schema import KiDatenklassen
from jarvis.core.gedaechtnis_schreiber import Schreiber
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.themen import Themenverzeichnis
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from jarvis.gk.datenklassen import Freigabe, Rueckfall
from jarvis.gk.planer import ModellPlaner, baue, baue_prompt
from jarvis.gk.statistik import Tagstatistik
from jarvis.gk.zaehler import Zaehler
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

QUELLE = "a-2026-12-17-01"
TAG, VORTAG = "2026-12-17", "2026-12-16"


def wortlaut(tmp_path, datum, zeilen):
    ziel = tmp_path / "wortlaut" / f"{datum}.jsonl"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    with ziel.open("a", encoding="utf-8") as f:
        for abschnitt, tags, text in zeilen:
            satz = {"id": f"{datum}-9999", "ts": f"{datum}T10:00:00+00:00", "rolle": "assistant", "text": text,
                    "abschnitt": f"{datum}-{abschnitt:02d}"}
            if tags is not None:
                satz["tags"] = tags
                satz["tags_quelle"] = "modell"
            f.write(json.dumps(satz, ensure_ascii=False) + "\n")
    return ziel


def notiz(tmp_path, datum, abschnitte):
    """Tagesnotiz im Format des Gedächtnisses: je Abschnitt Text, ``Tags:``-Zeile und Blockanker."""
    koerper = f"# {datum}\n"
    for nr, tags, text in abschnitte:
        koerper += f"\n## 10:00–10:30 · Abschnitt {nr:02d}\n{text}\n"
        koerper += (f"\nTags: {' '.join('#' + t for t in tags)}\n" if tags else "\n") + f"^a-{datum}-{nr:02d}\n"
    ziel = tmp_path / "brain" / "verlauf" / datum[:4] / f"{datum}.md"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(f"---\ntyp: tagesnotiz\ndatum: {datum}\ntags: []\nthemen: []\nverwaltet: jarvis\nschema: 1\n---\n"
                    + koerper, encoding="utf-8")


def beispiel(tmp_path):
    """linux: A1,A2,A3,N1 (4) · server: A1,A2,N1 (3) · backup: A2 (1) · kochen: A3 (1)."""
    wortlaut(tmp_path, TAG, [(1, ["linux", "server"], "GEHEIMTEXT-EINS"), (2, ["linux", "server", "backup"], "x"),
                              (2, ["linux", "server", "backup"], "y"), (3, ["linux", "kochen"], "z")])
    notiz(tmp_path, VORTAG, [(1, ["linux", "server"], "NOTIZTEXT-GEHEIM")])
    wortlaut(tmp_path, VORTAG, [(1, ["linux", "server"], "w")])  # derselbe Abschnitt wie die Notiz: nur einmal zählen


def stat(tmp_path, **kw):
    return Tagstatistik(tmp_path, SimulierteUhr(START), **kw)


# ── Kriterium 1: Tabelle, Neuaufbau, Altbestand ─────────────────────────────────────────────


def test_tabelle_tag_vorkommen_entsteht_aus_wortlaut_und_tagesnotizen(tmp_path):
    beispiel(tmp_path)
    s = stat(tmp_path)
    s.aktualisiere()
    db = sqlite3.connect(tmp_path / "index.sqlite")
    spalten = [r[1] for r in db.execute("PRAGMA table_info(tag_vorkommen)")]
    assert spalten == ["tag", "datum", "abschnitt", "quelle"]
    quellen = {r[0] for r in db.execute("SELECT DISTINCT quelle FROM tag_vorkommen")}
    assert quellen == {"wortlaut", "notiz"}
    assert db.execute("SELECT COUNT(*) FROM tag_vorkommen WHERE tag='kochen'").fetchone() == (1,)


def test_neuaufbau_nach_loeschen_des_index_ist_identisch(tmp_path):
    beispiel(tmp_path)
    s = stat(tmp_path)
    vorher = (s.haeufigkeit(), s.gruppen(), s.verlauf("linux"))
    (tmp_path / "index.sqlite").unlink()
    nachher = stat(tmp_path)
    assert (nachher.haeufigkeit(), nachher.gruppen(), nachher.verlauf("linux")) == vorher


def test_altbestand_ohne_tags_und_kaputte_zeilen_ohne_fehler(tmp_path):
    wortlaut(tmp_path, TAG, [(1, None, "alt")])
    (tmp_path / "wortlaut" / f"{TAG}.jsonl").open("a").write("kein json\n[1,2]\n")
    notiz(tmp_path, VORTAG, [(1, [], "alt ohne Tags")])
    (tmp_path / "brain" / "verlauf" / "2026" / "2026-12-10.md").write_text("irgendwas ohne Kopf", encoding="utf-8")
    s = stat(tmp_path)
    assert s.haeufigkeit() == {} and s.gruppen() == []


def test_abgleich_ueber_aenderungszeit_und_groesse_liest_nur_geaenderte_dateien(tmp_path):
    beispiel(tmp_path)
    s = stat(tmp_path)
    s.aktualisiere()
    erst = s.gelesen
    assert erst == 3  # zwei Wortlaut-Dateien, eine Tagesnotiz
    s.aktualisiere()
    assert s.gelesen == erst
    wortlaut(tmp_path, TAG, [(4, ["neu"], "n")])
    s.aktualisiere()
    assert s.gelesen == erst + 1 and s.haeufigkeit()["neu"] == 1


def test_wortlaut_aelter_als_sieben_tage_zaehlt_nicht_notizen_dauerhaft(tmp_path):
    wortlaut(tmp_path, "2026-12-01", [(1, ["alt"], "x")])
    notiz(tmp_path, "2026-12-01", [(1, ["alt2"], "x")])
    assert stat(tmp_path).haeufigkeit() == {"alt2": 1}


def test_geloeschte_quelle_entfernt_ihre_zeilen(tmp_path):
    beispiel(tmp_path)
    s = stat(tmp_path)
    assert s.haeufigkeit()["kochen"] == 1
    wortlaut_datei = tmp_path / "wortlaut" / f"{TAG}.jsonl"
    wortlaut_datei.unlink()
    assert "kochen" not in s.haeufigkeit()


# ── Kriterium 2: Kennzahlen ─────────────────────────────────────────────────────────────────


def test_kennzahlen_von_hand_nachgerechnet(tmp_path):
    beispiel(tmp_path)
    s = stat(tmp_path)
    assert s.haeufigkeit() == {"linux": 4, "server": 3, "backup": 1, "kochen": 1}
    assert s.gemeinsam("linux", "server") == 3
    assert s.gemeinsam("server", "backup") == 1
    assert s.gemeinsam("backup", "kochen") == 0
    assert s.aehnlichkeit("linux", "server") == pytest.approx(3 / 4)       # 3 ÷ (4 + 3 − 3)
    assert s.aehnlichkeit("server", "backup") == pytest.approx(1 / 3)      # 1 ÷ (3 + 1 − 1)
    assert s.aehnlichkeit("linux", "kochen") == pytest.approx(1 / 4)       # 1 ÷ (4 + 1 − 1)
    assert s.aehnlichkeit("linux", "gibtsnicht") == 0.0
    assert s.verlauf("linux") == {VORTAG: 1, TAG: 3}
    assert s.verlauf("gibtsnicht") == {}


# ── Kriterium 3: Gruppen und Neues-Thema-Auslöser ───────────────────────────────────────────


def test_gruppen_sind_zusammenhaengende_teile_oberhalb_der_schwelle(tmp_path):
    beispiel(tmp_path)
    gruppen = stat(tmp_path).gruppen()
    assert [(g.tags, g.abschnitte, g.tage) for g in gruppen] == [
        (("linux", "server"), 4, 2), (("backup",), 1, 1), (("kochen",), 1, 1)]


def test_schwelle_ist_konfigurierbar_und_gilt_genau_ab_dem_wert(tmp_path):
    beispiel(tmp_path)
    assert [g.tags for g in stat(tmp_path, schwelle=0.75).gruppen()][0] == ("linux", "server")  # genau 0,75
    assert [g.tags for g in stat(tmp_path, schwelle=0.76).gruppen()][0] != ("linux", "server")
    assert stat(tmp_path).schwelle == 0.6


def test_gruppen_sind_bei_gleicher_eingabe_deterministisch(tmp_path):
    beispiel(tmp_path)
    assert stat(tmp_path).gruppen() == stat(tmp_path).gruppen()


def _themen_mit(tmp_path, *tags_je_thema):
    s = Schreiber(tmp_path, SimulierteUhr(START), Schwaerzer())
    with s.lauf() as lauf:
        lauf.fuehre_aus([{"op": "thema_anlegen", "titel": f"Thema {i}", "tags": list(t), "kurz": "KURZ-XYZ"}
                         for i, t in enumerate(tags_je_thema, 1)], {QUELLE})
    return Themenverzeichnis(tmp_path).alle()


@pytest.mark.parametrize(("abschnitte_je_tag", "erwartet"), [
    ({TAG: [1, 2, 3]}, False),               # drei Abschnitte, aber nur ein Tag
    ({TAG: [1, 2], VORTAG: [1]}, True),      # genau an der Grenze: 3 Abschnitte an 2 Tagen
    ({TAG: [1], VORTAG: [1]}, False),        # darunter: 2 Abschnitte
    ({TAG: [1, 2], VORTAG: [1, 2]}, True),   # darüber
])
def test_neues_thema_ausloeser_grenze(tmp_path, abschnitte_je_tag, erwartet):
    for datum, nummern in abschnitte_je_tag.items():
        wortlaut(tmp_path, datum, [(n, ["wandern"], "x") for n in nummern])
    assert bool(stat(tmp_path).neue_themen([])) is erwartet


def test_neues_thema_ausloeser_nicht_bei_passendem_thema(tmp_path):
    wortlaut(tmp_path, TAG, [(1, ["wandern"], "x"), (2, ["wandern"], "x")])
    wortlaut(tmp_path, VORTAG, [(1, ["wandern"], "x")])
    s = stat(tmp_path)
    assert len(s.neue_themen([])) == 1
    themen = _themen_mit(tmp_path, ["wandern"])
    assert s.neue_themen(themen) == []
    assert len(s.neue_themen([replace(t, tags=("kochen",)) for t in themen])) == 1
    assert len(s.neue_themen([replace(t, status="archiviert") for t in themen])) == 1  # nur aktive Themen zählen


# ── Kriterium 4: Auftrag themenpflege ───────────────────────────────────────────────────────


def aufbau(tmp_path, planer=fake_planer, **kw):
    uhr = SimulierteUhr(START)
    a = Arbeiter(tmp_path, uhr, planer, **kw)
    return a, uhr, Auftragsordner(tmp_path / "gk", uhr)


def offene(ordner):
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(ordner.offen.glob("*.json"))]


def test_auftrag_enthaelt_nur_statistik_keinen_wortlaut_und_ohne_freigabe_keine_kurzfassung(tmp_path):
    beispiel(tmp_path)
    _themen_mit(tmp_path, ["linux", "server"])
    a, _, ordner = aufbau(tmp_path, freigabe=Freigabe(KiDatenklassen(profil_themen="aus")))
    assert a.themenpflege.nach_abschnitt() is True
    (auftrag,) = offene(ordner)
    assert auftrag["art"] == "themenpflege" and auftrag["id"].startswith(f"{TAG}-9")
    assert auftrag["gruppen"][0] == {"tags": ["linux", "server"], "abschnitte": 4, "tage": 2, "neu": False}
    assert auftrag["themen"] == [{"titel": "Thema 1", "tags": ["linux", "server"], "stamm": "memory_thema-1",
                                  "fakten": []}]  # TASK-160: Dateiname und Faktanker, nie Text
    text = json.dumps(auftrag, ensure_ascii=False)
    for verboten in ("GEHEIMTEXT", "NOTIZTEXT", "KURZ-XYZ", "kurzfassung"):
        assert verboten not in text
    prompt = baue_prompt([auftrag])
    gesamt = prompt.fest + "".join(n.text for n in prompt.nachrichten)
    assert "GEHEIMTEXT" not in gesamt and "KURZ-XYZ" not in gesamt and "linux" in gesamt
    assert '<daten art="statistik">' in gesamt


def test_kurzfassungen_der_themen_nur_wenn_profil_themen_es_erlaubt(tmp_path):
    beispiel(tmp_path)
    _themen_mit(tmp_path, ["linux", "server"])
    a, _, ordner = aufbau(tmp_path)  # Vorgabe: frei_extern
    a.themenpflege.nach_abschnitt()
    (auftrag,) = offene(ordner)
    assert auftrag["kurzfassungen"] == {"Thema 1": "KURZ-XYZ"}
    assert "KURZ-XYZ" in "".join(n.text for n in baue_prompt([auftrag]).nachrichten)
    for ziel in ("aus", "lokal", "anthropic"):  # auch ein später geänderter Schalter hält sie aus dem Prompt
        konf = Freigabe(KiDatenklassen(profil_themen=ziel))
        try:
            gebaut = baue([auftrag], konf)[0]
        except Rueckfall:
            continue
        assert "KURZ-XYZ" not in "".join(n.text for n in gebaut.nachrichten)


def test_neue_themen_sind_im_auftrag_markiert(tmp_path):
    wortlaut(tmp_path, TAG, [(1, ["wandern"], "x"), (2, ["wandern"], "x")])
    wortlaut(tmp_path, VORTAG, [(1, ["wandern"], "x")])
    a, _, ordner = aufbau(tmp_path)
    a.themenpflege.nach_abschnitt()
    assert offene(ordner)[0]["gruppen"][0]["neu"] is True


def test_ohne_statistik_kein_auftrag(tmp_path):
    a, _, ordner = aufbau(tmp_path)
    assert a.themenpflege.nach_abschnitt() is False and offene(ordner) == []


def test_hoechstens_einmal_je_stunde_nach_einem_abschnitt(tmp_path):
    beispiel(tmp_path)
    a, uhr, ordner = aufbau(tmp_path)
    assert a.themenpflege.nach_abschnitt() is True
    wortlaut(tmp_path, TAG, [(4, ["neu"], "n"), (5, ["neu"], "n")])
    uhr.vorspulen(timedelta(minutes=59))
    assert a.themenpflege.nach_abschnitt() is False
    uhr.vorspulen(timedelta(minutes=2))
    assert a.themenpflege.nach_abschnitt() is True
    assert len(offene(ordner)) == 2


def test_nachts_gruendlich_einmal_je_nacht_auch_innerhalb_der_stunde(tmp_path):
    beispiel(tmp_path)
    a, uhr, ordner = aufbau(tmp_path)
    assert a.themenpflege.nachts() is False  # 12:00 ist keine Nacht
    uhr.vorspulen(timedelta(hours=15))  # 03:00 am nächsten Tag
    assert a.themenpflege.nach_abschnitt() is True
    wortlaut(tmp_path, TAG, [(4, ["neu"], "n"), (5, ["neu"], "n")])
    assert a.themenpflege.nachts() is True
    assert [x["gruendlich"] for x in offene(ordner)] == [False, True]
    wortlaut(tmp_path, TAG, [(6, ["neuer"], "n"), (7, ["neuer"], "n")])
    assert a.themenpflege.nachts() is False  # nur einmal je Nacht


def test_idempotenz_gleicher_statistikstand_erzeugt_keinen_zweiten_auftrag(tmp_path):
    beispiel(tmp_path)
    a, uhr, ordner = aufbau(tmp_path)
    assert a.themenpflege.nach_abschnitt() is True
    stand = json.loads((tmp_path / "brain" / ".gk" / "stand.json").read_text(encoding="utf-8"))
    assert len(stand["themenpflege"]["pruefsumme"]) == 64
    uhr.vorspulen(timedelta(hours=2))
    assert a.themenpflege.nach_abschnitt() is False  # gleicher Stand
    a2, _, _ = aufbau(tmp_path)  # auch nach einem Neustart des Arbeiters
    assert a2.themenpflege.nach_abschnitt() is False
    assert len(offene(ordner)) == 1


def test_schreiber_behaelt_dateistand_und_themenpflege_stand_nebeneinander(tmp_path):
    beispiel(tmp_path)
    a, _, _ = aufbau(tmp_path)
    a.themenpflege.nach_abschnitt()
    _themen_mit(tmp_path, ["x"])  # schreibt über den Schreiber → ``dateien`` im Stand
    stand = json.loads((tmp_path / "brain" / ".gk" / "stand.json").read_text(encoding="utf-8"))
    assert "themenpflege" in stand and stand["dateien"]


# ── Kriterium 5: erlaubte Operationen ───────────────────────────────────────────────────────


class Zugang:
    def __init__(self, antwort, laeufe=None):
        self.antwort, self.prompts, self._laeufe = antwort, [], laeufe

    def frage(self, prompt):
        self.prompts.append(prompt)
        return self.antwort

    def neuer_lauf(self):
        return True if self._laeufe is None else self._laeufe.buche_lauf()


PLAN = {"schema": 1, "auftrag": "x", "operationen": [
    {"op": "thema_anlegen", "ref": "t1", "titel": "Linux-Server", "tags": ["linux", "server"],
     "kurz": "Alles zu Servern."},
    {"op": "kurz_setzen", "thema": "t1", "kurz": "Neu gefasst."},
    {"op": "bereich_vorschlagen", "bereich": "technik", "begruendung": "viele Abschnitte", "beispiele": ["linux"]},
    # TASK-125: die fünf strukturellen Operationen sind jetzt bekannt; diese hier verweisen auf Unbekanntes
    {"op": "thema_teilen", "thema": "memory_gibtsnicht", "unterthemen": [{"titel": "Teil", "kurz": "k", "fakten": []}]},
    {"op": "themen_zusammenfuehren", "von": "memory_a", "nach": "memory_b"},
    {"op": "thema_archivieren", "thema": "memory_gibtsnicht", "grund": "x"},
    {"op": "fakt_hinzufuegen", "thema": "t1", "text": "x", "quelle": QUELLE},
]}


def test_planer_darf_nur_die_erlaubten_operationen_unbekannte_ziele_werden_einzeln_abgelehnt(tmp_path):
    beispiel(tmp_path)
    zugang = Zugang(json.dumps(PLAN))
    a, _, ordner = aufbau(tmp_path, ModellPlaner(zugang))
    a.themenpflege.nach_abschnitt()
    assert a.lauf_einmal() == 1
    ergebnis = {}
    for p in ordner.ergebnisse.glob("*.json"):
        ergebnis = json.loads(p.read_text(encoding="utf-8"))
    status = {(o["op"], o["status"]) for o in ergebnis["operationen"]}
    # TASK-125: bekannte strukturelle Operationen mit unbekanntem Ziel scheitern einzeln, nicht der ganze Plan
    assert {("thema_teilen", "abgelehnt"), ("themen_zusammenfuehren", "abgelehnt"),
            ("thema_archivieren", "abgelehnt")} <= status
    assert ("fakt_hinzufuegen", "abgelehnt") in status  # nicht erlaubt für die Themenpflege
    assert ("thema_anlegen", "ok") in status and ("kurz_setzen", "ok") in status
    assert [t.titel for t in Themenverzeichnis(tmp_path).alle()] == ["Linux-Server"]


def test_systemtext_nennt_nur_die_erlaubten_operationen(tmp_path):
    beispiel(tmp_path)
    a, _, ordner = aufbau(tmp_path)
    a.themenpflege.nach_abschnitt()
    fest = baue_prompt(offene(ordner)).fest
    for op in ("thema_anlegen", "kurz_setzen", "verweis_setzen", "bereich_vorschlagen", "fakt_veraltet",
               "fakt_verschieben", "thema_teilen", "themen_zusammenfuehren", "thema_archivieren"):
        assert op in fest  # TASK-125: die fünf strukturellen gehören dazu
    assert "fakt_hinzufuegen" not in fest


# ── Kriterium 6: Vorrang und Zurückstellen ──────────────────────────────────────────────────


def test_vorrang_abschnitt_vor_themenpflege_und_themenpflege_wird_nicht_gebuendelt(tmp_path):
    beispiel(tmp_path)
    a, uhr, ordner = aufbau(tmp_path)
    a.themenpflege.nach_abschnitt()  # älter als der Abschnitt und mit gleichem Tag
    ordner.lege_ab({"id": f"{TAG}-05", "ts": uhr.jetzt().isoformat(), "tag": TAG, "nr": 5, "zusammenfassung": "Z",
                    "merken": []})
    erster = ordner.nimm()
    assert erster["id"] == f"{TAG}-05"
    assert ordner.nimm_tag(TAG) == []  # die Themenpflege ist kein Teil des Bündels
    zweiter = ordner.nimm()
    assert zweiter["art"] == "themenpflege"


def test_themenpflege_wird_bei_erreichtem_tageszaehler_zurueckgestellt_nicht_verworfen(tmp_path):
    beispiel(tmp_path)
    uhr = SimulierteUhr(START)
    zaehler = Zaehler(tmp_path / "gk", uhr, je_tag=10, je_minute=10, laeufe_je_tag=1)
    zugang = Zugang(json.dumps({"schema": 1, "auftrag": "x", "operationen": [
        {"op": "thema_anlegen", "titel": "Linux-Server", "tags": ["linux"], "kurz": "k"}]}), zaehler)
    a = Arbeiter(tmp_path, uhr, ModellPlaner(zugang))
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    assert zaehler.buche_lauf() is True  # der Tageszähler (ein Lauf) ist verbraucht
    a.themenpflege.nach_abschnitt()
    a.lauf_einmal()
    assert zugang.prompts == []                                   # kein Modellaufruf
    assert offene(ordner) == [] and list(ordner.ergebnisse.glob("*.json")) == []
    gestellt = list((tmp_path / "gk" / "auftraege" / "zurueckgestellt").glob("*.json"))
    assert len(gestellt) == 1 and ordner.existiert(gestellt[0].stem)
    assert not (ordner.erledigt / gestellt[0].name).exists()      # nicht verworfen
    a.lauf_einmal()
    assert zugang.prompts == []                                   # am selben Tag bleibt es zurückgestellt
    uhr.vorspulen(timedelta(hours=13))                            # nächster UTC-Tag
    a.lauf_einmal()
    assert len(zugang.prompts) == 1
    assert [t.titel for t in Themenverzeichnis(tmp_path).alle()] == ["Linux-Server"]
    assert list((tmp_path / "gk" / "auftraege" / "zurueckgestellt").glob("*.json")) == []


def test_kern_ruehrt_themenpflege_im_rueckfall_nicht_an(tmp_path):
    from jarvis.core.gedaechtnis import Gedaechtnis
    beispiel(tmp_path)
    a, uhr, ordner = aufbau(tmp_path)
    a.themenpflege.nach_abschnitt()
    g = Gedaechtnis(tmp_path, uhr, None, auftraege=ordner)
    uhr.vorspulen(timedelta(minutes=10))  # Frist abgelaufen, kein Herzschlag
    g.gk_pflege()
    assert not (tmp_path / "brain" / "verlauf" / "2026" / f"{TAG}.md").exists()
    assert offene(ordner) == [] and len(list(ordner.erledigt.glob("*.json"))) == 1


def test_fake_planer_liefert_fuer_themenpflege_einen_leeren_plan():
    assert fake_planer({"id": "x", "art": "themenpflege"}) == {"operationen": []}
