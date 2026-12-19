"""Korrektur der Kritiker-Funde zu TASK-120/128/129 (Bericht REVIEW-2026-12-19-modellzugang-120-128-129):
F-01 Läufe nur buchen, wenn der Zugang wirklich arbeitet · F-02 Datenklassen im Protokoll · F-04 Planprüfung ·
F-05 Schlüsseltrennung in der Konfiguration · F-06 Fehlerblock im Datenstrom. Fake-Transport, kein Netz."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest

from jarvis.config.laden import lade
from jarvis.gk.planer import ModellPlaner
from jarvis.gk.zaehler import Zaehler
from jarvis.gk.zugang import baue_planer
from jarvis.model.http import httpx
from jarvis.model.port import Fehler, Nachricht, Prompt
from jarvis.sec.schluesseldatei import standard_pfad
from jarvis.sec.schwaerzung import Schwaerzer
from tests.test_freier_zugang import AUFTRAG, PLAN, SCHLUESSEL, adapter, ereignisse, nutzer, ok, sse
from tests.test_zugang_zustand import GUELTIGER_PLAN, SYN_ID, VIELE, Welt, antwort

LEERER_PLAN = json.dumps({"schema": 1, "operationen": []})
PROMPT_X = Prompt(fest="f", nachrichten=(Nachricht("user", "u"),))


def planer(w, **kw):
    return baue_planer(w.ki, w.tmp, w.uhr, SCHLUESSEL, schwaerzer=Schwaerzer(), transport=w.transport,
                       eignungstest=kw.pop("eignungstest", False), **kw)


def laeufe(w) -> int:
    g = w.ki.grenzen
    return Zaehler(w.tmp / "gk", w.uhr, je_tag=g.anfragen_je_tag, je_minute=g.anfragen_je_minute,
                   laeufe_je_tag=g.laeufe_je_tag)._lese()["laeufe"]


def zeilen(w) -> list[dict]:
    return [json.loads(z) for z in (w.tmp / "gk" / "anfragen.jsonl").read_text(encoding="utf-8").splitlines()]


# ── F-01: eine Pause des Zugangs verbraucht kein Läufekontingent ───────────────────────────────


def test_pause_offline_verbraucht_kein_laeufekontingent_und_danach_wird_wieder_gearbeitet(tmp_path):
    zustand = {"offline": True}

    def handler(request, modell, nr):
        if zustand["offline"]:
            raise httpx.ConnectError("kein Netz")
        return antwort(LEERER_PLAN)

    w = Welt(tmp_path, handler)
    p = planer(w)
    ergebnisse = [p({**AUFTRAG, "id": f"2026-12-19-{i:02d}", "nr": i}) for i in range(1, 41)]
    assert ergebnisse == [None] * 40
    assert len(w.chat) == 1  # nur der erste Auftrag hat angeklopft, danach ruht der Zugang ohne Netzaufruf
    assert laeufe(w) == 0  # kein Lauf gebucht
    zustand["offline"] = False
    w.uhr.vorspulen(timedelta(minutes=2))  # 1 → 5 → 15 min: die erste Stufe ist um
    assert p({**AUFTRAG, "id": "2026-12-19-41", "nr": 41}) == {"operationen": []}
    assert laeufe(w) == 1  # erst der tatsächlich arbeitende Lauf wird gebucht


def test_pause_durch_429_serie_und_402_buchen_ebenfalls_keinen_lauf(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: httpx.Response(402, text="Guthaben"))
    p = planer(w)
    assert [p({**AUFTRAG, "id": f"2026-12-19-{i:02d}"}) for i in range(1, 31)] == [None] * 30
    assert laeufe(w) == 0  # der Tageszähler der Läufe (30) bleibt unberührt, der Zugang ruht bis zum nächsten Tag


def test_erfolgreicher_lauf_bleibt_gebucht_und_die_laufgrenze_gilt_weiter(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort(LEERER_PLAN), laeufe_je_tag=2)
    p = planer(w)
    assert [p({**AUFTRAG, "id": f"2026-12-19-{i:02d}"}) for i in range(1, 4)] == [{"operationen": []}] * 2 + [None]
    assert laeufe(w) == 2


# ── F-02: Datenklassen im Protokoll nach Eignungstest und Modellwechsel ────────────────────────


def test_protokoll_traegt_nach_dem_eignungstest_die_gesendeten_klassen(tmp_path):
    def handler(request, modell, nr):
        text = json.dumps(GUELTIGER_PLAN) if SYN_ID in request.content.decode() else LEERER_PLAN
        return antwort(text)

    w = Welt(tmp_path, handler)
    assert planer(w, eignungstest=True)(AUFTRAG) == {"operationen": []}
    assert [(z["art"], z["klassen"]) for z in zeilen(w)] == [("eignung", ["K0"]), ("abschnitt", ["K2", "K4"])]


def test_protokoll_traegt_auch_beim_modellwechsel_die_gesendeten_klassen(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: httpx.Response(500, text="x") if n == 1 else antwort(LEERER_PLAN),
             katalog=VIELE)
    assert planer(w)(AUFTRAG) == {"operationen": []}
    zs = zeilen(w)
    assert [z["ergebnis"] for z in zs] == ["ueberlastet", "ok"] and zs[0]["modell"] != zs[1]["modell"]
    assert [z["klassen"] for z in zs] == [["K2", "K4"], ["K2", "K4"]]


def test_klassen_gelten_nicht_fuer_den_naechsten_unmarkierten_aufruf(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort("ok"))
    z = w.zugang()
    z.markiere("abschnitt", ("K2",))
    assert z.frage(PROMPT_X) == "ok" and z.frage(PROMPT_X) == "ok"
    assert [r["klassen"] for r in zeilen(w)] == [["K2"], []]


# ── F-04: Planer prüft Schema und Operationen je Auftragsart ───────────────────────────────────


class Fake:
    def __init__(self, *antworten):
        self.antworten = list(antworten)
        self.prompts = []
        self.ungueltig = 0
        self.gueltig = 0

    def frage(self, prompt):
        self.prompts.append(prompt)
        return self.antworten.pop(0) if self.antworten else None

    def plan_ungueltig(self):
        self.ungueltig += 1

    def plan_gueltig(self):
        self.gueltig += 1


def op(**kw):
    return json.dumps({"schema": 1, "operationen": [kw]})


SCHLECHT = [
    json.dumps({"schema": 2, "operationen": []}),
    json.dumps({"schema": "1", "operationen": []}),
    op(op="loesche_alles"),
    op(op="profil_ergaenzen", text="x", quelle="q"),  # gibt es im Schreiber, aber nicht für diese Auftragsart
    op(op="thema_anlegen", titel="T", kurz="k", pfad="../x"),  # unbekanntes Feld
    op(op="fakt_hinzufuegen", thema="t1", text="f"),  # Pflichtfeld quelle fehlt
    op(op="fakt_hinzufuegen", thema="t1", text=5, quelle="q"),  # falscher Typ
    op(op="thema_anlegen", titel="T", kurz="k", tags="a"),
]


@pytest.mark.parametrize("schlecht", SCHLECHT)
def test_planwidrige_antwort_ist_ein_qualitaetsfehler_und_setzt_die_zaehlung_nicht_zurueck(schlecht):
    z = Fake(schlecht, schlecht, schlecht, schlecht)
    assert ModellPlaner(z)(AUFTRAG) is None
    assert len(z.prompts) == 3 and z.gueltig == 0 and z.ungueltig == 2  # Wiederholung, dann nächstes Modell


def test_gueltiger_plan_ohne_schema_feld_und_mit_schema_1_wird_angenommen():
    z = Fake(op(op="thema_anlegen", titel="T", kurz="k"), json.dumps(PLAN))
    assert ModellPlaner(z)(AUFTRAG) is not None and z.gueltig == 1
    z2 = Fake(json.dumps({"operationen": [{"op": "fakt_hinzufuegen", "thema": "t1", "text": "f", "quelle": "q"}]}))
    assert ModellPlaner(z2)(AUFTRAG) is not None


def test_themenpflege_kennt_nur_die_operationen_des_konzepts():
    pflege = {"id": "2026-12-19-01", "art": "themenpflege", "gruppen": [{"tags": ["a"], "abschnitte": 3, "tage": 2}],
              "themen": []}
    assert ModellPlaner(Fake(op(op="kurz_setzen", thema="memory_a", kurz="k")))(pflege) is not None
    # bekannte, aber nicht erlaubte Operationen weist erst der Arbeiter einzeln ab (test_themenpflege.py)
    assert ModellPlaner(Fake(op(op="thema_teilen", thema="t")))(pflege) is not None
    schlechte = (op(op="loesche_alles"), op(op="kurz_setzen", thema="t"),
                 op(op="kurz_setzen", thema="t", kurz="k", x=1))
    for schlecht in schlechte:
        z = Fake(schlecht, schlecht, schlecht, schlecht)
        assert ModellPlaner(z)(pflege) is None and z.gueltig == 0 and z.ungueltig == 2


def test_buendelplan_prueft_jede_operation_und_faellt_auf_einzelauftraege_zurueck():
    a1, a2 = {**AUFTRAG, "id": "2026-12-19-01"}, {**AUFTRAG, "id": "2026-12-19-02", "nr": 2}
    buendel = json.dumps({"schema": 1, "plaene": [
        {"auftrag": "2026-12-19-01", "operationen": [{"op": "loesche_alles"}]},
        {"auftrag": "2026-12-19-02", "operationen": []}]})
    z = Fake(buendel)
    erg = ModellPlaner(z).plane_mehrere([a1, a2])
    assert erg["2026-12-19-01"] is None and erg["2026-12-19-02"] == {"operationen": []}


# ── F-05: Schlüsseltrennung in der Konfiguration erzwungen ─────────────────────────────────────


@pytest.mark.parametrize("name", ["ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_FOO"])
def test_anthropic_schluesselname_wird_abgelehnt(tmp_path, name):
    konf = nutzer(tmp_path, f"zugang:\n  schluessel_name: {name}\n")
    assert konf.gedaechtnis_ki == lade(None).gedaechtnis_ki and konf.warnungen
    assert any("schluessel_name" in w for w in konf.warnungen)


def test_pfad_auf_die_anthropic_schluesseldatei_wird_abgelehnt_auch_verschleiert(tmp_path):
    ziel = standard_pfad()  # nur der Pfad, die Datei wird nie geöffnet
    for text in (str(ziel), str(ziel.parent / "." / ziel.name), str(ziel.parent / "unter" / ".." / ziel.name)):
        konf = nutzer(tmp_path, f'zugang:\n  schluessel_datei: "{text}"\n')
        assert konf.gedaechtnis_ki == lade(None).gedaechtnis_ki, text
        assert any("schluessel_datei" in w for w in konf.warnungen), text


def test_gueltiger_eigener_name_und_pfad_bleiben_erlaubt(tmp_path):
    text = 'zugang:\n  schluessel_name: MEIN_FREIER_KEY\n  schluessel_datei: "~/.config/jarvis/frei"\n'
    konf = nutzer(tmp_path, text)
    assert konf.gedaechtnis_ki.zugang.schluessel_name == "MEIN_FREIER_KEY" and not konf.warnungen


# ── F-06: Fehlerblock im Datenstrom immer wie 5xx ──────────────────────────────────────────────


@pytest.mark.parametrize("code", [400, 401, 402, 404, 429, 502, None])
def test_fehlerblock_im_datenstrom_ist_immer_voruebergehend(code):
    a, _ = adapter(lambda r: ok(sse({"error": {"code": code, "message": "weg"}})))
    e = ereignisse(a)[-1]
    assert isinstance(e, Fehler) and e.art == "ueberlastet" and e.status is None


def test_fehlerblock_401_im_strom_haelt_nicht_alle_aufrufe_an(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: ok(sse({"error": {"code": 401, "message": "x"}})))
    z = w.zugang()
    assert z.frage(PROMPT_X) is None and not z.auth_gesperrt and not w.meldungen
