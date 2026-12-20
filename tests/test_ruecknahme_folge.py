"""TASK-166, TASK-163, TASK-164, TASK-165: Folgearbeiten zur Rücknahme (K F-01 Punkt 3, F-08, F-10; SEC-F-70, -71).
Alles in tmp_path, Fake-Modell, simulierte Uhr."""

from __future__ import annotations

import contextlib
import json
import shutil

import pytest

from jarvis.core import gedaechtnis_schreiber as modul
from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import Schreiber
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.prompt import Beitrag
from jarvis.core.verlauf import Verlauf
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START
from tests.test_gedaechtnis import frage
from tests.test_operationen_teil2 import A, _fakt, _lauf, anker
from tests.test_orchestrator import bauen, gueltig
from tests.test_ruecknahme import Aufbau, _baum, _journal
from tests.test_themenpflege_planer import _vorbereiten


@pytest.fixture
def aufbau(tmp_path):
    return Aufbau(tmp_path)


def _anzahl_notbremse(wurzel):
    return json.loads((wurzel / "gk" / "notbremse.json").read_text(encoding="utf-8"))["anzahl"]


# ── TASK-166: der Rest eines gemischten Laufs bleibt für die Kommandozeile zurücknehmbar ─────────


def test_rest_nach_teil_ruecknahme_per_sprachbefehl_ist_per_kommandozeile_zurueckzunehmen(aufbau):
    vorher = _baum(aufbau.wurzel)
    kennung = aufbau.lauf_mit_aenderungen()
    teil = aufbau.s.zuruecknehmen_juengsten()
    assert teil is not None and set(teil.geblieben) == {"memory/users/stefan.md", "memory/alt.md"}
    rest = aufbau.s.zuruecknehmen(kennung)  # Kommandozeile: nimmt den Rest
    assert rest.status == "ok" and rest.geblieben == ()
    assert rest.dateien == 2 and rest.papierkorb == 0  # nur Profil und Notiz, Themen nicht noch einmal
    assert _baum(aufbau.wurzel) == vorher
    assert _anzahl_notbremse(aufbau.wurzel) == 1  # Notbremse zählt je Lauf, nicht je Rücknahme (PO 2026-12-20)
    assert aufbau.s.zuruecknehmen(kennung).status == "schon_zurueckgenommen"  # danach ist alles zurück
    assert _anzahl_notbremse(aufbau.wurzel) == 1


def test_teil_marke_im_journal_nennt_den_umfang(aufbau):
    aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen_juengsten()
    marken = [z for z in _journal(aufbau.wurzel) if z["op"] == "zuruecknehmen" and z["datei"] == ""]
    assert len(marken) == 1 and marken[0]["umfang"] == "teil"


def test_zweiter_sprachbefehl_nach_teil_ruecknahme_findet_nichts_und_zaehlt_nicht(aufbau):
    aufbau.lauf_mit_aenderungen()
    assert aufbau.s.zuruecknehmen_juengsten() is not None
    zeilen = len(_journal(aufbau.wurzel))
    assert aufbau.s.zuruecknehmen_juengsten() is None
    assert len(_journal(aufbau.wurzel)) == zeilen and _anzahl_notbremse(aufbau.wurzel) == 1


def test_vollstaendige_ruecknahme_traegt_keinen_teil_umfang(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen(kennung)
    marken = [z for z in _journal(aufbau.wurzel) if z["op"] == "zuruecknehmen" and z["datei"] == ""]
    assert len(marken) == 1 and "umfang" not in marken[0]


def test_umfang_ohne_rest_wird_nach_teil_marke_als_schon_zurueckgenommen_gemeldet(aufbau):
    """Zweiter Sprachbefehl auf denselben Lauf (Wettlauf): nichts im Umfang übrig, aber die Marke gibt es."""
    kennung = aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen_juengsten()
    with aufbau.s.lauf() as neuer:
        assert neuer.zuruecknehmen(kennung, nur=modul._ist_thema_oder_register).status == "schon_zurueckgenommen"


def test_handaenderung_im_rest_bleibt_bei_der_kommandozeile(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    aufbau.s.zuruecknehmen_juengsten()
    profil = aufbau.wurzel / "memory" / "users" / "stefan.md"
    profil.write_text(profil.read_text(encoding="utf-8") + "- Vogel: Piep\n", encoding="utf-8")
    hand = profil.read_bytes()
    rest = aufbau.s.zuruecknehmen(kennung)
    assert rest.status == "teilweise" and rest.konflikte == ("memory/users/stefan.md",)
    assert profil.read_bytes() == hand and (aufbau.wurzel / "memory" / "alt.md").exists()  # Notiz ist zurück


# ── TASK-163: ehrliche Antworten des Sprachbefehls (SEC-F-70) ───────────────────────────────────


def _antwort(aufbau) -> str:
    return Gedaechtnis(aufbau.wurzel, aufbau.uhr, lambda t: "x").zuruecknehmen_letzten()


def test_antwort_bei_fehlendem_vorzustand_nennt_die_nicht_aufbewahrten_staende(aufbau):
    kennung = aufbau.lauf_mit_aenderungen()
    shutil.rmtree(aufbau.wurzel / "brain" / ".gk" / "versionen" / kennung)
    assert "nicht mehr aufbewahrt" in _antwort(aufbau)


def test_antwort_bei_symlink_nennt_den_symlink_nicht_die_aufbewahrung(aufbau):
    aufbau.lauf_mit_aenderungen()
    brain = aufbau.wurzel / "brain"
    ziel = brain / ".obsidian" / "t"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    (brain / "memory" / "themen").rename(ziel)
    (brain / "memory" / "themen").symlink_to(ziel, target_is_directory=True)
    antwort = _antwort(aufbau)
    assert "nicht mehr aufbewahrt" not in antwort
    assert "Verknüpfung" in antwort or "Symlink" in antwort


def test_antwort_bei_lauf_ohne_aenderungen_sagt_das(aufbau, monkeypatch):
    kennung = aufbau.lauf_mit_aenderungen()

    def mit_leerem_lauf(self, *, frist=None):  # die Auswahl liefert einen Lauf, der unter der Sperre nichts zu tun hat
        with self.lauf(frist=frist) as neuer:
            monkeypatch.setattr(modul, "_ist_aenderung", lambda z: False)
            try:
                return neuer.zuruecknehmen(kennung, nur=modul._ist_thema_oder_register)
            finally:
                monkeypatch.undo()

    monkeypatch.setattr(Schreiber, "zuruecknehmen_juengsten", mit_leerem_lauf)
    antwort = _antwort(aufbau)
    assert "nicht mehr aufbewahrt" not in antwort and "nichts" in antwort.lower()


def test_zwei_aufrufe_auf_denselben_lauf_der_zweite_meldet_schon_zurueckgenommen(aufbau, monkeypatch):
    kennung = aufbau.lauf_mit_aenderungen()
    echt = Schreiber.lauf
    zustand = {"einmal": False}

    @contextlib.contextmanager
    def mit_wettlauf(self, modell=None, *, frist=None):
        if not zustand["einmal"]:
            zustand["einmal"] = True
            self.zuruecknehmen(kennung)  # ein anderer Prozess war schneller und nahm den ganzen Lauf zurück
        with echt(self, modell, frist=frist) as lauf:
            yield lauf

    monkeypatch.setattr(Schreiber, "lauf", mit_wettlauf)
    antwort = _antwort(aufbau)
    assert "schon zurückgenommen" in antwort and "0 Dateien" not in antwort


def test_bestehende_antworten_bleiben_gleich(aufbau):
    aufbau.lauf_mit_aenderungen()
    antwort = _antwort(aufbau)
    assert antwort.startswith("Zurückgenommen:") and "Papierkorb" in antwort
    assert _antwort(aufbau) == "Es gibt nichts zurückzunehmen."


# ── TASK-164: Meldung bei vielen Faktoperationen je Lauf (SEC-F-71) ─────────────────────────────


def _viele_fakten(tmp_path, anzahl):
    s = _vorbereiten(tmp_path)
    _lauf(s, [_fakt(A, f"Zusatzfakt Nummer {i}.") for i in range(anzahl)])
    return [anker(f"Zusatzfakt Nummer {i}.") for i in range(anzahl)]


def _arbeiter_mit_plan(tmp_path, ops, **kw):
    uhr = SimulierteUhr(START)
    arbeiter = Arbeiter(tmp_path, uhr, lambda a: {"operationen": ops}, **kw)
    assert arbeiter.themenpflege.nach_abschnitt() is True
    return arbeiter, Auftragsordner(tmp_path / "gk", uhr)


def _veraltet(anker_liste):
    return [{"op": "fakt_veraltet", "thema": A, "fakt": a, "grund": "überholt"} for a in anker_liste]


def test_ueber_der_schwelle_meldet_der_arbeiter_und_alle_operationen_laufen_weiter(tmp_path):
    ankerliste = _viele_fakten(tmp_path, 12)
    arbeiter, ordner = _arbeiter_mit_plan(tmp_path, _veraltet(ankerliste))  # 12 > 10
    assert arbeiter.lauf_einmal() == 1
    ergebnis = [json.loads(p.read_text(encoding="utf-8")) for p in ordner.ergebnisse.glob("*.json")][-1]
    assert [o["status"] for o in ergebnis["operationen"]] == ["ok"] * 12  # keine Bindung, keine Obergrenze
    hinweise = ordner.hinweise_abholen()
    assert len(hinweise) == 1 and "12" in hinweise[0] and "veraltet" in hinweise[0]
    vermerke = [z for z in _journal(tmp_path) if z["op"] == "meldung"]
    assert len(vermerke) == 1 and vermerke[0]["status"] == "viele_faktoperationen"


def test_genau_an_der_schwelle_und_darunter_keine_meldung(tmp_path):
    ankerliste = _viele_fakten(tmp_path, 10)
    arbeiter, ordner = _arbeiter_mit_plan(tmp_path, _veraltet(ankerliste))  # genau 10: nicht mehr als 10
    arbeiter.lauf_einmal()
    assert ordner.hinweise_abholen() == []
    assert not any(z["op"] == "meldung" for z in _journal(tmp_path))


def test_schwelle_ist_konfigurierbar_und_verschieben_zaehlt_mit(tmp_path):
    ankerliste = _viele_fakten(tmp_path, 4)
    ops = _veraltet(ankerliste[:2]) + [{"op": "fakt_verschieben", "von": A, "nach": "memory_backup", "fakt": a}
                                       for a in ankerliste[2:]]
    arbeiter, ordner = _arbeiter_mit_plan(tmp_path, ops, fakt_schwelle=3)
    arbeiter.lauf_einmal()
    hinweise = ordner.hinweise_abholen()
    assert len(hinweise) == 1 and "4" in hinweise[0]


def test_vorgabe_der_schwelle_steht_in_der_konfiguration():
    from jarvis.config import lade
    assert lade().gedaechtnis_ki.fakt_meldung_schwelle == 10


def test_schwelle_unter_eins_wird_verworfen_und_die_vorgabe_gilt(tmp_path):
    from jarvis.config import lade
    (tmp_path / "gedaechtnis_ki.yaml").write_text("fakt_meldung_schwelle: 0\n", encoding="utf-8")
    konf = lade(tmp_path)
    assert konf.gedaechtnis_ki.fakt_meldung_schwelle == 10
    assert any("fakt_meldung_schwelle" in w or "gedaechtnis_ki" in w for w in konf.warnungen)


# ── TASK-165: „Merk dir“ bis „Vergiss“ über den Dialog; Journal unter der Sperre (F-08, F-10) ────

DIALOG = [Beitrag("user", "a"), Beitrag("assistant", "b")]
EINGANG = "brain/memory/_eingang/vorschlaege.md"


def test_merk_dir_bis_vergiss_ueber_den_dialog_belegt_suche_eingang_und_antwort(tmp_path):
    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    g = Gedaechtnis(tmp_path, uhr, lambda t: "Es ging um Vögel.\nMERKEN: Der Zebrafink heißt Karl.",
                    auftraege=ordner)
    arbeiter = Arbeiter(tmp_path, uhr, fake_planer, name="a1")
    arbeiter.herzschlag()
    o, *_ = bauen(gueltig("Antwort."), gedaechtnis=g)
    assert frage(o, "Merk dir, dass der Zebrafink Karl heißt.") == ["Gemerkt."]
    g.aufraeumen(DIALOG)  # Verdichtung: Auftrag an die Gedächtnis-KI
    assert arbeiter.lauf_einmal() == 1
    themen = list((tmp_path / "brain" / "memory" / "themen").glob("*.md"))
    assert themen and any("Zebrafink" in p.read_text(encoding="utf-8") for p in themen)
    eingang = tmp_path / EINGANG
    # TASK-152: Der MERKEN-Satz liegt schon als Vorschlag im Eingang (vom Schreiber); eine Handänderung der Datei
    # würde „Mensch gewinnt“ auslösen, daher kommt die zweite Zeile über den Schreiber wie ein weiterer Vorschlag.
    with g._schreiber.lauf() as lauf:
        lauf.haenge_an(EINGANG, "- Der Zebrafink Karl braucht Futter\n", "vorschlag")
    verlauf = Verlauf(tmp_path, uhr)
    suche = verlauf.suchen("Zebrafink")[0]
    assert "Zebrafink" in suche and "Thema" in suche and "Eingang" in suche  # Suche belegt Thema und Eingang
    antwort = frage(o, "Vergiss Zebrafink")[0]
    assert antwort.startswith("Vergessen.") and "Eingang" in antwort and "Wortlaut" in antwort  # Antwort
    assert "Zebrafink" not in eingang.read_text(encoding="utf-8")  # Eingang bereinigt
    themen_dir = tmp_path / "brain" / "memory" / "themen"
    assert all("Zebrafink" not in p.read_text(encoding="utf-8") for p in themen_dir.glob("*.md"))
    suche_danach = Verlauf(tmp_path, uhr).suchen("Zebrafink")[0]
    assert "Thema" not in suche_danach and "Eingang" not in suche_danach and "Profil" not in suche_danach


def test_journal_wird_je_datei_zwischengespeichert_und_nur_geaenderte_dateien_neu_gelesen(aufbau, monkeypatch):
    aufbau.lauf_mit_aenderungen()
    erste = aufbau.s.journal_zeilen()
    echt = json.loads
    aufrufe = []

    def zaehlend(*args, **kw):
        aufrufe.append(str(args[0]))
        return echt(*args, **kw)

    monkeypatch.setattr(modul.json, "loads", zaehlend)
    assert aufbau.s.journal_zeilen() == erste and aufrufe == []  # nichts geändert: kein JSON gelesen
    with aufbau.s.lauf() as lauf:
        lauf.schreibe("memory/alt.md", "Neu.\n")
    zeilen = aufbau.s.journal_zeilen()
    assert len(zeilen) > len(erste) and aufrufe  # die geänderte Datei wurde neu gelesen
    alt = aufbau.wurzel / "brain" / ".gk" / "journal" / "2026-12-10.jsonl"  # eine unveränderte Altdatei
    alt.write_text(json.dumps({"lauf": "20200101T000000-abcdef", "op": "x", "datei": ""}) + "\n", encoding="utf-8")
    alt.chmod(0o600)  # wie jede Journaldatei des Schreibers (sonst härtet der nächste Lauf sie und ändert die ctime)
    aufbau.s.journal_zeilen()
    aufrufe.clear()
    aufbau.s.zuruecknehmen_juengsten()  # die Rücknahme unter der Sperre liest unveränderte Dateien nicht neu
    assert aufrufe and not [a for a in aufrufe if "20200101T000000-abcdef" in a]


def test_zwischenspeicher_bemerkt_angehaengte_und_entfernte_journaldateien(aufbau):
    aufbau.lauf_mit_aenderungen()
    ordner = aufbau.wurzel / "brain" / ".gk" / "journal"
    zeilen = aufbau.s.journal_zeilen()
    extra = ordner / "2020-01-01.jsonl"
    extra.write_text(json.dumps({"lauf": "20200101T000000-abcdef", "op": "x", "datei": ""}) + "\n", encoding="utf-8")
    assert len(aufbau.s.journal_zeilen()) == len(zeilen) + 1
    extra.unlink()
    assert aufbau.s.journal_zeilen() == zeilen
