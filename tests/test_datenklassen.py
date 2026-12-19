"""TASK-128: Datenklassen K0–K4 an der Prompt-Stelle, Schalter je Klasse, Protokoll ohne Inhalt (Fake-Transport)."""

from __future__ import annotations

import json
import stat
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from jarvis.config.laden import lade
from jarvis.config.schema import KiDatenklassen
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.gk.arbeiter import Arbeiter
from jarvis.gk.datenklassen import Baustein, Freigabe, Rueckfall
from jarvis.gk.planer import ModellPlaner
from jarvis.gk.zugang import FreierZugang, baue_planer
from jarvis.model.http import httpx
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_freier_zugang import KATALOG as KATALOG_FREI
from tests.test_freier_zugang import SCHLUESSEL, START, katalog_roh, nutzer, ok, sse
from tests.test_freier_zugang import delta as delta_
from tests.test_freier_zugang import ende as ende_
from tests.test_zugang_zustand import GUELTIGER_PLAN, SYN_ID

GEHEIMTEXT = "Der Hund von Frau Müller heißt Bello und sie wohnt in der Rosenstraße."
AUFTRAG = {"id": "2026-12-19-01", "tag": "2026-12-19", "nr": 1, "ts": START.isoformat(),
           "zusammenfassung": GEHEIMTEXT, "merken": ["Merkpunkt: Bello mag Käse"]}
LEERER_PLAN = json.dumps({"operationen": []})


def freigabe(**kw) -> Freigabe:
    return Freigabe(KiDatenklassen(**kw))


# ── Kriterium 1: Bausteine mit Datenklasse ─────────────────────────────────────────────────────


def test_baustein_ohne_klasse_wird_nicht_gesendet():
    f = freigabe()
    ergebnis = f.pruefe([Baustein(None, "x", "stand"), Baustein("K9", "y", "falsch"), Baustein("K0", "z", "fest")], ())
    assert [b.name for b in ergebnis.bausteine] == ["fest"] and ergebnis.klassen == ("K0",)


def test_klassen_der_gesendeten_bausteine_werden_ermittelt():
    f = freigabe()
    ergebnis = f.pruefe([Baustein("K2", "a", "zusammenfassung"), Baustein("K4", "b", "merkpunkte"),
                         Baustein("K2", "c", "weiteres")], ("zusammenfassung",))
    assert ergebnis.klassen == ("K2", "K4")


def test_k0_ist_immer_erlaubt():
    f = freigabe(tags="aus", zusammenfassung="aus", wortlaut="aus", profil_themen="aus")
    assert f.pruefe([Baustein("K0", "x", "n")], ()).bausteine


def test_planer_setzt_die_klassen_an_der_prompt_stelle_k2_und_k4(tmp_path):
    z = FakeZugang(LEERER_PLAN)
    ModellPlaner(z, freigabe=freigabe())(AUFTRAG)
    assert z.markierungen == [("abschnitt", ("K2", "K4"))]


# ── Kriterium 2: Konfiguration ─────────────────────────────────────────────────────────────────


def test_vorgabe_nach_dec_005_k1_bis_k4_frei_extern():
    k = lade(None).gedaechtnis_ki.datenklassen
    assert (k.tags, k.zusammenfassung, k.wortlaut, k.profil_themen) == ("frei_extern",) * 4
    assert lade(None).gedaechtnis_ki.namensersatz is False


@pytest.mark.parametrize("wert", ["frei_extern", "anthropic", "lokal", "aus"])
def test_jeder_erlaubte_wert_wird_gelesen(tmp_path, wert):
    konf = nutzer(tmp_path, f"datenklassen:\n  zusammenfassung: {wert}\n")
    assert konf.gedaechtnis_ki.datenklassen.zusammenfassung == wert and not konf.warnungen


@pytest.mark.parametrize("text", [
    "datenklassen:\n  zusammenfassung: alles\n",
    "datenklassen:\n  tags: ''\n",
    "datenklassen:\n  profil_themen: 3\n",
    "namensersatz: true\n",
])
def test_ungueltiger_wert_wird_abgelehnt_vorgabe_gilt(tmp_path, text):
    konf = nutzer(tmp_path, text)
    assert konf.gedaechtnis_ki == lade(None).gedaechtnis_ki and konf.warnungen


def test_aus_laesst_den_baustein_weg_ohne_den_auftrag_zu_kippen():
    z = FakeZugang(LEERER_PLAN)
    ModellPlaner(z, freigabe=freigabe(profil_themen="aus"))(AUFTRAG)  # K4 (Merkpunkte) weg, K2 bleibt
    text = z.prompts[0].nachrichten[0].text
    assert "Bello mag Käse" not in text and "Rosenstraße" in text
    assert z.markierungen == [("abschnitt", ("K2",))]


def test_lokal_wird_wie_aus_behandelt():
    z = FakeZugang(LEERER_PLAN)
    ModellPlaner(z, freigabe=freigabe(profil_themen="lokal"))(AUFTRAG)
    assert "Bello mag Käse" not in z.prompts[0].nachrichten[0].text


def test_anthropic_leitet_den_auftrag_an_das_bisherige_verfahren():
    z = FakeZugang(LEERER_PLAN)
    assert ModellPlaner(z, freigabe=freigabe(zusammenfassung="anthropic"))(AUFTRAG) is None
    assert z.prompts == []  # nichts geht an ein freies Modell


def test_anthropic_fuer_einen_optionalen_baustein_leitet_ebenfalls_um():
    z = FakeZugang(LEERER_PLAN)
    assert ModellPlaner(z, freigabe=freigabe(profil_themen="anthropic"))(AUFTRAG) is None
    assert z.prompts == []


# ── Kriterium 3: Auftrag nicht mehr sinnvoll → Rückfall ────────────────────────────────────────


def test_k2_aus_bei_abschnitt_oder_organisieren_sendet_nichts_und_geht_in_den_rueckfall():
    for art in ("abschnitt", "organisieren"):
        z = FakeZugang(LEERER_PLAN)
        assert ModellPlaner(z, freigabe=freigabe(zusammenfassung="aus"))({**AUFTRAG, "art": art}) is None
        assert z.prompts == []  # kein halber Prompt


def test_pflichtbaustein_ohne_freigabe_ist_ein_rueckfall():
    with pytest.raises(Rueckfall):
        freigabe(zusammenfassung="aus").pruefe([Baustein("K2", "x", "zusammenfassung")], ("zusammenfassung",))


def test_geschaeftsgang_arbeiter_liefert_kein_modell_ohne_netzaufruf_bei_k2_aus(tmp_path):
    w = Welt(tmp_path, datenklassen=KiDatenklassen(zusammenfassung="aus"))
    ordner = Auftragsordner(tmp_path / "gk", w.uhr)
    arbeiter = Arbeiter(tmp_path, w.uhr, w.planer(), modell="frei")
    arbeiter.herzschlag()
    ordner.lege_ab(AUFTRAG)
    assert arbeiter.lauf_einmal() == 1
    assert w.aufrufe == []
    status = [json.loads(p.read_text())["status"] for p in (tmp_path / "gk" / "ergebnisse").glob("*.json")]
    assert status == ["kein_modell"]


def test_buendel_bei_k2_aus_geht_komplett_in_den_rueckfall():
    z = FakeZugang(LEERER_PLAN)
    plaene = ModellPlaner(z, freigabe=freigabe(zusammenfassung="aus")).plane_mehrere(
        [AUFTRAG, {**AUFTRAG, "id": "2026-12-19-02", "nr": 2}])
    assert plaene == {"2026-12-19-01": None, "2026-12-19-02": None} and z.prompts == []


# ── Kriterium 4: Protokoll ohne Inhalt ─────────────────────────────────────────────────────────


class Welt:
    def __init__(self, tmp_path, *, datenklassen=None, antwort=LEERER_PLAN, ohne_training=False, fehler=None):
        self.uhr = SimulierteUhr(START)
        self.aufrufe: list[httpx.Request] = []
        ki = lade(None).gedaechtnis_ki
        if datenklassen is not None:
            ki = replace(ki, datenklassen=datenklassen)
        ki = replace(ki, zugang=replace(ki.zugang, ohne_training=ohne_training))
        self.ki, self.tmp = ki, tmp_path

        def h(request: httpx.Request) -> httpx.Response:
            self.aufrufe.append(request)
            if request.url.path.endswith("/models"):
                return httpx.Response(200, content=katalog_roh(KATALOG_FREI))
            if fehler:
                return httpx.Response(fehler, text=f"Fehler mit {GEHEIMTEXT} und {SCHLUESSEL}")
            if SYN_ID in request.content.decode():  # Eignungstest mit den synthetischen Daten
                return ok(sse(delta_(json.dumps(GUELTIGER_PLAN)), ende_()))
            return ok(sse(delta_(antwort), ende_()))

        self.transport = httpx.MockTransport(h)

    def planer(self, **kw):
        return baue_planer(self.ki, self.tmp, self.uhr, SCHLUESSEL, schwaerzer=Schwaerzer(), transport=self.transport,
                           eignungstest=False, **kw)

    @property
    def chat(self):
        return [r for r in self.aufrufe if r.url.path.endswith("/chat/completions")]


def zeilen(tmp_path) -> list[dict]:
    pfad = tmp_path / "gk" / "anfragen.jsonl"
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines()]


def test_protokoll_je_aufruf_ohne_inhalt_und_ohne_schluessel(tmp_path):
    w = Welt(tmp_path)
    assert w.planer()(AUFTRAG) == {"operationen": []}
    pfad = tmp_path / "gk" / "anfragen.jsonl"
    assert stat.S_IMODE(pfad.stat().st_mode) == 0o600
    (zeile,) = zeilen(tmp_path)
    assert set(zeile) == {"zeit", "art", "modell", "klassen", "zeichen", "ergebnis", "dauer_s"}
    assert zeile["art"] == "abschnitt" and zeile["klassen"] == ["K2", "K4"] and zeile["ergebnis"] == "ok"
    assert zeile["modell"] == "anbieter/gross:free" and zeile["zeichen"] > 100
    roh = pfad.read_text(encoding="utf-8")
    for geheim in ("Bello", "Müller", "Rosenstraße", "Käse", SCHLUESSEL, "sk-or"):
        assert geheim not in roh


def test_protokoll_nennt_im_fehlerfall_nur_die_fehlerart(tmp_path):
    w = Welt(tmp_path, fehler=500)
    assert w.planer()(AUFTRAG) is None
    roh = (tmp_path / "gk" / "anfragen.jsonl").read_text(encoding="utf-8")
    assert {z["ergebnis"] for z in zeilen(tmp_path)} == {"ueberlastet"}
    for geheim in ("Bello", "Müller", SCHLUESSEL, "Fehler mit"):
        assert geheim not in roh


def test_protokoll_bucht_auch_eignungstest_und_probe(tmp_path):
    uhr = SimulierteUhr(START)
    w = Welt(tmp_path)
    z = FreierZugang(w.ki, tmp_path, uhr, SCHLUESSEL, schwaerzer=Schwaerzer(), transport=w.transport, eignungstest=True)
    ModellPlaner(z)(AUFTRAG)
    arten = [r["art"] for r in zeilen(tmp_path)]
    assert arten == ["eignung", "abschnitt"]
    uhr.vorspulen(timedelta(hours=7))
    z.probe("anbieter/gross:free")
    assert [r["art"] for r in zeilen(tmp_path)][-1] == "probe"
    assert [r["klassen"] for r in zeilen(tmp_path)][0] == ["K0"]  # synthetische Daten: nichts Privates


def test_protokolldatei_waechst_nur_zeilenweise(tmp_path):
    w = Welt(tmp_path)
    p = w.planer()
    p(AUFTRAG)
    p({**AUFTRAG, "id": "2026-12-19-02"})
    assert len(zeilen(tmp_path)) == 2


# ── Kriterium 5: Schwärzer vor jedem Aufruf, Namensersatz nur false ────────────────────────────


def test_schwaerzer_laeuft_vor_jedem_aufruf_auch_bei_eignungstest_und_probe(tmp_path):
    gesehen: list[str] = []

    class Spaeher(Schwaerzer):
        def schwaerze(self, text):
            gesehen.append(text)
            return super().schwaerze(text)

    w = Welt(tmp_path)
    uhr = SimulierteUhr(START)
    z = FreierZugang(w.ki, tmp_path, uhr, SCHLUESSEL, schwaerzer=Spaeher(), transport=w.transport, eignungstest=True)
    ModellPlaner(z)({**AUFTRAG, "zusammenfassung": f"Mein Schlüssel {SCHLUESSEL} ist geheim"})
    assert len(w.chat) == 2  # Eignungstest + echter Aufruf
    assert all(SCHLUESSEL not in r.content.decode() for r in w.chat)
    assert any("Mein Schlüssel" in g for g in gesehen)


def test_namensersatz_schluessel_ist_vorhanden_aber_nur_false_zulaessig(tmp_path):
    assert lade(None).gedaechtnis_ki.namensersatz is False
    assert nutzer(tmp_path, "namensersatz: false\n").gedaechtnis_ki.namensersatz is False
    assert nutzer(tmp_path, "namensersatz: true\n").warnungen


# ── Kriterium 6: Datenschutzschalter des Anbieters ─────────────────────────────────────────────


def test_ohne_training_wird_in_den_anfragekoerper_geschrieben_wenn_gesetzt(tmp_path):
    w = Welt(tmp_path, ohne_training=True)
    w.planer()(AUFTRAG)
    assert json.loads(w.chat[0].content)["provider"] == {"data_collection": "deny"}


def test_ohne_training_vorgabe_false_und_kein_provider_feld(tmp_path):
    assert lade(None).gedaechtnis_ki.zugang.ohne_training is False
    w = Welt(tmp_path)
    w.planer()(AUFTRAG)
    assert "provider" not in json.loads(w.chat[0].content)


def test_konfigurationsdatei_warnt_vor_ohne_training_und_beschreibt_die_datenklassen():
    text = (Path(__file__).resolve().parent.parent / "src" / "jarvis" / "config" / "default"
            / "gedaechtnis_ki.yaml").read_text(encoding="utf-8")
    assert "SPIKE-111" in text and "ohne_training: false" in text
    assert "datenklassen:" in text and "namensersatz: false" in text and "TASK-109" in text


# ── Kriterium 7: Anforderung SIC-17 ────────────────────────────────────────────────────────────


def test_sic_17_ist_in_den_anforderungen_verknuepft():
    pfad = Path(__file__).resolve().parent.parent / "docs" / "requirements.md"
    zeilen_ = [z for z in pfad.read_text(encoding="utf-8").splitlines() if "SIC-17" in z]
    assert zeilen_ and any("test_datenklassen" in z for z in zeilen_)


# ── Hilfsklasse ────────────────────────────────────────────────────────────────────────────────


class FakeZugang:
    def __init__(self, *antworten):
        self.antworten = list(antworten)
        self.prompts = []
        self.markierungen: list[tuple[str, tuple[str, ...]]] = []

    def markiere(self, art, klassen):
        self.markierungen.append((art, tuple(klassen)))

    def frage(self, prompt):
        self.prompts.append(prompt)
        return self.antworten.pop(0) if self.antworten else None
