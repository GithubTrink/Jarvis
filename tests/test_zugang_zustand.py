"""TASK-129: Zustand je Modell, Fehlerdeutung, Zähler, Eignungstest, Probe, Bündelung (Fake-Uhr, Fake-Transport)."""

from __future__ import annotations

import json
import re
import stat
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from jarvis.config.laden import lade
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.gk.arbeiter import Arbeiter
from jarvis.gk.eignung import SYNTHETISCHER_AUFTRAG, pruefe_plan
from jarvis.gk.planer import ModellPlaner
from jarvis.gk.zaehler import Zaehler, naechster_tag_utc
from jarvis.gk.zugang import FreierZugang, baue_planer
from jarvis.gk.zustand import Zustaende
from jarvis.model.http import httpx
from jarvis.model.port import Nachricht, Prompt
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_freier_zugang import KATALOG, PROMPT, SCHLUESSEL, START, delta, ende, katalog_roh, ok, sse

K = "anbieter/gross:free"
VIELE = {"data": [{"id": f"a/m{i}", "name": "x", "context_length": 20000 + i,
                   "pricing": {"prompt": "0", "completion": "0"}} for i in range(6)]}  # m5 zuerst (größter Kontext)
SYN_ID = SYNTHETISCHER_AUFTRAG["id"]
GUELTIGER_PLAN = {"operationen": [
    {"op": "thema_anlegen", "ref": "t1", "titel": "Cronjob", "tags": [], "kurz": "Sicherung nachts."},
    {"op": "fakt_hinzufuegen", "thema": "t1", "text": "Läuft um 3 Uhr.", "quelle": f"a-{SYN_ID}"}]}


# ── Zustand je Modell (Konzept §6.4) ───────────────────────────────────────────────────────────


def test_zustaende_unbekannt_geeignet_bereit_und_neustart(tmp_path):
    uhr = SimulierteUhr(START)
    z = Zustaende(tmp_path, uhr)
    assert z.zustand(K) == "unbekannt" and z.braucht_eignungstest(K) and not z.nutzbar(K)
    z.eignung_bestanden(K)
    assert z.zustand(K) == "geeignet" and z.nutzbar(K)
    z2 = Zustaende(tmp_path, uhr)  # Neustart zwischen zwei Zuständen
    assert z2.zustand(K) == "geeignet"
    z2.erfolg(K, 1.5)
    z3 = Zustaende(tmp_path, uhr)
    assert z3.zustand(K) == "bereit" and z3.dauern()[K] == 1.5 and z3.erfolge()[K] == START


@pytest.mark.parametrize("uebergang", ["ungeeignet", "entfernt"])
def test_ungeeignet_und_entfernt_sind_24_stunden_gesperrt_danach_wieder_unbekannt(tmp_path, uebergang):
    uhr = SimulierteUhr(START)
    z = Zustaende(tmp_path, uhr)
    getattr(z, uebergang)(K)
    assert z.zustand(K) == uebergang and not z.nutzbar(K) and K in z.gesperrt([K])
    uhr.vorspulen(timedelta(hours=23, minutes=59))
    assert Zustaende(tmp_path, uhr).zustand(K) == uebergang  # überlebt den Neustart
    uhr.vorspulen(timedelta(minutes=2))
    neu = Zustaende(tmp_path, uhr)
    assert neu.zustand(K) == "unbekannt" and neu.braucht_eignungstest(K)


def test_abkuehlen_stufen_1_5_30_minuten_und_erfolg_setzt_zurueck(tmp_path):
    uhr = SimulierteUhr(START)
    z = Zustaende(tmp_path, uhr)
    z.eignung_bestanden(K)
    assert [z.abkuehlen(K) for _ in range(4)] == [60.0, 300.0, 1800.0, 1800.0]
    assert z.zustand(K) == "abkuehlen" and not z.nutzbar(K)
    uhr.vorspulen(timedelta(minutes=31))
    assert z.nutzbar(K)  # Wartezeit um: der nächste Aufruf ist die Probe
    z.erfolg(K)
    assert z.abkuehlen(K) == 60.0


def test_abkuehlen_nimmt_die_wartezeit_aus_der_antwort(tmp_path):
    z = Zustaende(tmp_path, SimulierteUhr(START))
    assert z.abkuehlen(K, 120.0) == 120.0


def test_dreimal_planwidrig_macht_das_modell_ungeeignet(tmp_path):
    z = Zustaende(tmp_path, SimulierteUhr(START))
    z.eignung_bestanden(K)
    assert [z.plan_ungueltig(K) for _ in range(3)] == [False, False, True]
    assert z.zustand(K) == "ungeeignet"
    z.eignung_bestanden(K)
    z.plan_ungueltig(K)
    z.plan_gueltig(K)  # ein gültiger Plan setzt die Strikes zurück
    assert [z.plan_ungueltig(K) for _ in range(2)] == [False, False]


def test_zustandsdatei_ist_atomar_0600_ohne_inhalte(tmp_path):
    z = Zustaende(tmp_path, SimulierteUhr(START))
    z.erfolg(K, 2.0)
    datei = tmp_path / "modelle.json"
    assert stat.S_IMODE(datei.stat().st_mode) == 0o600
    assert not list(tmp_path.glob(".*.tmp"))  # keine liegengebliebene Temporärdatei
    assert set(json.loads(datei.read_text())) == {"modelle", "konto"}


def test_kaputte_zustandsdatei_ergibt_leeren_zustand(tmp_path):
    (tmp_path / "modelle.json").write_text("{kaputt", encoding="utf-8")
    assert Zustaende(tmp_path, SimulierteUhr(START)).zustand(K) == "unbekannt"


def test_konto_dreimal_429_pausiert_15_minuten_offline_1_5_15(tmp_path):
    uhr = SimulierteUhr(START)
    z = Zustaende(tmp_path, uhr)
    assert [z.serie_429() for _ in range(3)] == [False, False, True]
    assert z.pause_bis() == START + timedelta(minutes=15)
    uhr.vorspulen(timedelta(minutes=16))
    assert z.pause_bis() is None
    assert [z.offline() for _ in range(4)] == [60.0, 300.0, 900.0, 900.0]
    assert Zustaende(tmp_path, uhr).pause_bis() is not None  # überlebt den Neustart


# ── Zähler ─────────────────────────────────────────────────────────────────────────────────────


def zaehler(tmp_path, uhr, **kw):
    return Zaehler(tmp_path, uhr, **{"je_tag": 40, "je_minute": 3, "laeufe_je_tag": 2, **kw})


def test_minutenfenster_verzoegert_statt_zu_verwerfen(tmp_path):
    uhr = SimulierteUhr(START)
    z = zaehler(tmp_path, uhr)
    for _ in range(3):
        assert z.warte_s() == 0.0
        z.buche_anfrage()
        uhr.vorspulen(timedelta(seconds=10))
    assert 29.0 < z.warte_s() <= 30.0  # die älteste Anfrage verlässt das Fenster nach 60 s
    uhr.vorspulen(timedelta(seconds=31))
    assert z.warte_s() == 0.0 and not z.tag_erschoepft()


def test_tagesgrenze_umbruch_um_mitternacht_utc(tmp_path):
    uhr = SimulierteUhr(datetime(2026, 12, 19, 23, 50, tzinfo=UTC))
    z = zaehler(tmp_path, uhr, je_tag=2, je_minute=99)
    z.buche_anfrage()
    z.buche_anfrage()
    assert z.tag_erschoepft()
    assert naechster_tag_utc(uhr.jetzt()) == datetime(2026, 12, 20, tzinfo=UTC)
    uhr.vorspulen(timedelta(minutes=11))
    assert not z.tag_erschoepft() and z.anfragen_heute() == 0


def test_neustart_mitten_am_tag_setzt_den_zaehler_nicht_zurueck(tmp_path):
    uhr = SimulierteUhr(START)
    z = zaehler(tmp_path, uhr, je_tag=2, je_minute=99)
    z.buche_anfrage()
    z.buche_anfrage()
    neu = zaehler(tmp_path, uhr, je_tag=2, je_minute=99)
    assert neu.tag_erschoepft() and neu.anfragen_heute() == 2
    assert stat.S_IMODE((tmp_path / "zaehler.json").stat().st_mode) == 0o600


def test_laeufe_je_tag_werden_durchgesetzt(tmp_path):
    z = zaehler(tmp_path, SimulierteUhr(START))
    assert [z.buche_lauf() for _ in range(3)] == [True, True, False]
    assert zaehler(tmp_path, SimulierteUhr(START)).buche_lauf() is False


def test_kaputter_zaehler_beginnt_bei_null(tmp_path):
    (tmp_path / "zaehler.json").write_text("müll", encoding="utf-8")
    assert zaehler(tmp_path, SimulierteUhr(START)).anfragen_heute() == 0


def test_es_gibt_keinen_zaehler_fuer_neue_themen():
    ki = lade(None).gedaechtnis_ki
    assert not [n for n in vars(ki.grenzen) if "thema" in n or "themen" in n]
    assert (ki.grenzen.anfragen_je_tag, ki.grenzen.anfragen_je_minute, ki.grenzen.laeufe_je_tag,
            ki.grenzen.operationen_je_lauf) == (40, 6, 30, 20)


# ── Eignungstest: synthetische Daten ───────────────────────────────────────────────────────────


def test_synthetische_daten_enthalten_nichts_aus_dem_nutzerbestand():
    text = json.dumps(SYNTHETISCHER_AUFTRAG, ensure_ascii=False)
    assert SYN_ID.startswith("0000-")  # nie eine echte Auftragskennung
    assert "Beispiel" in text
    for verboten in ("@", "/home", "http", "Stefan", "Trinkert", "Bello", "sk-"):
        assert verboten not in text


def test_pruefe_plan_nimmt_nur_schemagerechte_plaene():
    assert pruefe_plan(GUELTIGER_PLAN, SYN_ID)
    kaputt = [
        None, {}, {"operationen": []}, {"operationen": "x"}, {"operationen": [1]},
        {"operationen": [{"op": "loesche_alles"}]},
        {"operationen": [{"op": "thema_anlegen", "ref": "t1", "titel": "", "kurz": "x"}]},
        {"operationen": [{"op": "thema_anlegen", "ref": "t1", "titel": "T", "kurz": "x", "extra": 1}]},
        {"operationen": [GUELTIGER_PLAN["operationen"][0],
                         {**GUELTIGER_PLAN["operationen"][1], "quelle": "a-1999-01-01-01"}]},
        {"operationen": [GUELTIGER_PLAN["operationen"][1]]},  # Verweis auf unbekanntes Thema
    ]
    assert not any(pruefe_plan(p, SYN_ID) for p in kaputt)


# ── Zugang: Hilfen ─────────────────────────────────────────────────────────────────────────────


class Welt:
    """Fake-Dienst: zählt Aufrufe, antwortet über ``handler(request, modell, nr)``."""

    def __init__(self, tmp_path, handler, katalog=KATALOG, **grenzen):
        self.uhr = SimulierteUhr(START)
        self.aufrufe: list[httpx.Request] = []
        self.modelle: list[str] = []
        self.katalogabrufe = 0
        self.meldungen: list[str] = []
        self.pausen: list[float] = []
        self.dauer = 0.0
        self._handler = handler
        self._katalog = katalog
        ki = lade(None).gedaechtnis_ki
        if grenzen:
            ki = replace(ki, grenzen=replace(ki.grenzen, **grenzen))
        self.ki = ki
        self.tmp = tmp_path

        def h(request: httpx.Request) -> httpx.Response:
            self.aufrufe.append(request)
            if request.url.path.endswith("/models"):
                self.katalogabrufe += 1
                return httpx.Response(200, content=katalog_roh(self._katalog))
            modell = json.loads(request.content)["model"]
            self.modelle.append(modell)
            return self._handler(request, modell, len(self.modelle))

        self.transport = httpx.MockTransport(h)

    def zugang(self, *, eignungstest=False, **kw) -> FreierZugang:
        def schlafe(s):
            self.pausen.append(s)
            self.uhr.vorspulen(timedelta(seconds=s))

        zeiten = iter(range(0, 10_000, 1))  # eine Sekunde je Aufruf der Zeitmessung
        return FreierZugang(self.ki, self.tmp, self.uhr, SCHLUESSEL, schwaerzer=Schwaerzer(), transport=self.transport,
                            eignungstest=eignungstest, melde=self.meldungen.append, schlafe=schlafe,
                            monotonic=lambda: float(next(zeiten)), **kw)

    @property
    def chat(self) -> list[httpx.Request]:
        return [r for r in self.aufrufe if r.url.path.endswith("/chat/completions")]


def antwort(text="x"):
    return ok(sse(delta(text), ende()))


# ── Fehlerdeutung (Konzept §6.5), je Zeile ein Test ────────────────────────────────────────────


def test_400_modell_24h_ungeeignet_und_naechstes_modell(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: httpx.Response(400, text="bad") if n == 1 else antwort("ok"), katalog=VIELE)
    z = w.zugang()
    assert z.frage(PROMPT) == "ok"
    assert w.modelle[0] != w.modelle[1]
    assert z.zustaende.zustand(w.modelle[0]) == "ungeeignet"
    w.uhr.vorspulen(timedelta(hours=1))
    z.frage(PROMPT)
    assert w.modelle[0] not in w.modelle[2:]  # in der Sperre nicht mehr benutzt


def test_401_haelt_alle_freien_aufrufe_an_meldet_einmal_und_fuehrt_zum_rueckfall(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: httpx.Response(401, text="no"), katalog=VIELE)
    z = w.zugang()
    assert z.frage(PROMPT) is None
    n = len(w.chat)
    assert n == 1 and z.auth_gesperrt
    for _ in range(5):
        assert z.frage(PROMPT) is None
    w.uhr.vorspulen(timedelta(days=3))
    assert z.frage(PROMPT) is None and len(w.chat) == n  # bis Neustart/Schlüsselwechsel
    assert len(w.meldungen) == 1 and "Schlüssel" in w.meldungen[0] and SCHLUESSEL not in w.meldungen[0]


def test_402_pausiert_den_zugang_bis_zum_naechsten_utc_tag(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: httpx.Response(402, text="pay") if n == 1 else antwort("ok"), katalog=VIELE)
    z = w.zugang()
    assert z.frage(PROMPT) is None
    assert z.zustaende.pause_bis() == datetime(2026, 12, 20, tzinfo=UTC)
    w.uhr.vorspulen(timedelta(hours=13))
    n = len(w.chat)
    assert z.frage(PROMPT) is None and len(w.chat) == n  # 23:00 UTC: noch Pause
    w.uhr.vorspulen(timedelta(hours=2))
    assert z.frage(PROMPT) == "ok"
    assert Zustaende(tmp_path / "gk", w.uhr).pause_bis() is None


def test_404_entfernt_das_modell_und_laedt_den_katalog_neu(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: httpx.Response(404, text="weg") if n == 1 else antwort("ok"), katalog=VIELE)
    z = w.zugang()
    assert z.frage(PROMPT) == "ok"
    assert z.zustaende.zustand(w.modelle[0]) == "entfernt"
    assert w.katalogabrufe == 2  # erster Abruf + erzwungenes Neuladen


def test_429_wartezeit_aus_retry_after_sonst_stufen_und_naechstes_modell(tmp_path):
    def handler(r, m, n):
        if n == 1:
            return httpx.Response(429, text="x", headers={"retry-after": "120"})
        if n == 2:
            return httpx.Response(429, text="x")
        return antwort("ok")

    w = Welt(tmp_path, handler, katalog=VIELE)
    z = w.zugang()
    assert z.frage(PROMPT) == "ok"
    a, b, _ = w.modelle
    assert z.zustaende._modelle[a]["bis"] == (START + timedelta(seconds=120)).isoformat()
    assert z.zustaende._modelle[b]["bis"] == (START + timedelta(seconds=60)).isoformat()


def test_drei_modelle_nacheinander_429_pausieren_den_zugang_15_minuten(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: httpx.Response(429, text="x") if len(w.modelle) <= 3 else antwort("ok"),
             katalog=VIELE)
    z = w.zugang()
    assert z.frage(PROMPT) is None and len(w.chat) == 3
    assert z.zustaende.pause_bis() == START + timedelta(minutes=15)
    assert z.frage(PROMPT) is None and len(w.chat) == 3  # Pause: kein Netzaufruf
    w.uhr.vorspulen(timedelta(minutes=16))
    assert z.frage(PROMPT) == "ok"


@pytest.mark.parametrize("fehler", ["408", "500", "503", "zeit", "strom"])
def test_408_5xx_zeitlimit_und_stromfehler_kuehlen_ab_ohne_kontopause(tmp_path, fehler):
    def handler(r, m, n):
        if n > 1:
            return antwort("ok")
        if fehler == "zeit":
            raise httpx.ReadTimeout("langsam")
        if fehler == "strom":
            return ok(sse(delta("halb"), {"error": {"code": 502, "message": "weg"}}))
        return httpx.Response(int(fehler), text="x")

    w = Welt(tmp_path, handler, katalog=VIELE)
    z = w.zugang()
    assert z.frage(PROMPT) == "ok"
    assert z.zustaende.zustand(w.modelle[0]) == "abkuehlen" and z.zustaende.pause_bis() is None


def test_keine_verbindung_pausiert_alle_aufrufe_1_dann_5_dann_15_minuten(tmp_path):
    def handler(r, m, n):
        raise httpx.ConnectError("weg")

    w = Welt(tmp_path, handler, katalog=VIELE)
    z = w.zugang()
    assert z.frage(PROMPT) is None and len(w.chat) == 1
    assert z.zustaende.pause_bis() == START + timedelta(minutes=1)
    assert z.frage(PROMPT) is None and len(w.chat) == 1
    w.uhr.vorspulen(timedelta(minutes=2))
    assert z.frage(PROMPT) is None and len(w.chat) == 2
    assert z.zustaende.pause_bis() == w.uhr.jetzt() + timedelta(minutes=5)


def test_planwidrige_antworten_einmal_neu_dann_naechstes_modell_dreimal_ungeeignet(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort("kein json"), katalog=VIELE)
    z = w.zugang()
    planer = ModellPlaner(z)
    auftrag = {"id": "2026-12-19-01", "tag": "2026-12-19", "zusammenfassung": "x", "merken": []}
    for lauf in range(3):
        assert planer(auftrag) is None
        # je Auftrag: zwei Versuche am Modell, dann ein Versuch am nächsten Modell
        assert len(w.chat) == 3 * (lauf + 1)
    erstes = w.modelle[0]
    assert w.modelle[:2] == [erstes, erstes] and w.modelle[2] != erstes
    assert z.zustaende.zustand(erstes) == "ungeeignet"


def test_gueltiger_plan_setzt_die_strikes_zurueck(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort(json.dumps({"operationen": []})), katalog=VIELE)
    z = w.zugang()
    z.zustaende.eignung_bestanden("a/m5")
    z.zustaende.plan_ungueltig("a/m5")
    assert ModellPlaner(z)({"id": "2026-12-19-01", "tag": "2026-12-19"}) == {"operationen": []}
    assert z.zustaende._modelle["a/m5"].get("plan_fehler", 0) == 0


# ── Zähler im Zugang ───────────────────────────────────────────────────────────────────────────


def test_tagesgrenze_ist_hart_danach_kein_netzaufruf_bis_zum_naechsten_utc_tag(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort("ok"), anfragen_je_tag=3, anfragen_je_minute=99)
    z = w.zugang()
    assert [z.frage(PROMPT) for _ in range(3)] == ["ok"] * 3
    n = len(w.chat)
    assert z.frage(PROMPT) is None and len(w.chat) == n
    assert z.zustaende.pause_bis() == datetime(2026, 12, 20, tzinfo=UTC)
    neu = w.zugang()  # Neustart des Arbeiters: der Zähler bleibt
    assert neu.frage(PROMPT) is None and len(w.chat) == n
    w.uhr.vorspulen(timedelta(hours=15))
    assert neu.frage(PROMPT) == "ok"


def test_minutengrenze_verzoegert_statt_zu_verwerfen(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort("ok"), anfragen_je_minute=2)
    z = w.zugang()
    assert [z.frage(PROMPT) for _ in range(3)] == ["ok"] * 3
    assert len(w.pausen) == 1 and 0 < w.pausen[0] <= 60.0
    assert len(w.chat) == 3


def test_zugang_bucht_laeufe_je_tag(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort("ok"), laeufe_je_tag=2)
    z = w.zugang()
    assert [z.neuer_lauf() for _ in range(3)] == [True, True, False]


def test_operationen_je_lauf_werden_abgeschnitten(tmp_path):
    ops = [{"op": "fakt_hinzufuegen", "thema": "memory_x", "text": f"f{i}", "quelle": "a-2026-12-19-01"}
           for i in range(25)]
    w = Welt(tmp_path, lambda r, m, n: antwort(json.dumps({"operationen": ops})), operationen_je_lauf=20)
    plan = baue_planer(w.ki, tmp_path, w.uhr, SCHLUESSEL, schwaerzer=Schwaerzer(), transport=w.transport,
                       eignungstest=False)({"id": "2026-12-19-01", "tag": "2026-12-19"})
    assert len(plan["operationen"]) == 20 and plan["operationen"][0]["text"] == "f0"


# ── Eignungstest ───────────────────────────────────────────────────────────────────────────────


def eignung_handler(besteht=True):
    def handler(r, m, n):
        body = r.content.decode()
        if SYN_ID in body:
            return antwort(json.dumps(GUELTIGER_PLAN) if besteht else "unsinn")
        return antwort(json.dumps({"operationen": []}))
    return handler


AUFTRAG = {"id": "2026-12-19-01", "tag": "2026-12-19", "zusammenfassung": "Privat: Bello", "merken": ["Geheim 42"]}


def test_eignungstest_bestanden_ergebnis_wird_wiederverwendet_und_zaehlt_zum_tageszaehler(tmp_path):
    w = Welt(tmp_path, eignung_handler(), katalog=VIELE)
    z = w.zugang(eignungstest=True)
    planer = ModellPlaner(z)
    assert planer(AUFTRAG) == {"operationen": []}
    assert len(w.chat) == 2  # Eignungstest + echter Aufruf
    test_body, echt_body = (r.content.decode() for r in w.chat)
    assert SYN_ID in test_body and "Bello" not in test_body and "Geheim" not in test_body  # nur synthetische Daten
    assert "Bello" in echt_body
    assert w.zugang().zaehler.anfragen_heute() == 2
    planer(AUFTRAG)
    assert len(w.chat) == 3  # kein zweiter Eignungstest
    assert Zustaende(tmp_path / "gk", w.uhr).zustand(w.modelle[0]) == "bereit"


def test_eignungstest_durchgefallen_modell_24h_ungeeignet_echte_daten_gehen_nie_hin(tmp_path):
    def handler(r, m, n):
        if m == "a/m5":
            return antwort("unsinn") if SYN_ID in r.content.decode() else antwort("{}")
        return eignung_handler()(r, m, n)

    w = Welt(tmp_path, handler, katalog=VIELE)
    z = w.zugang(eignungstest=True)
    assert ModellPlaner(z)(AUFTRAG) == {"operationen": []}
    assert z.zustaende.zustand("a/m5") == "ungeeignet"
    echte = [(r, json.loads(r.content)["model"]) for r in w.chat if SYN_ID not in r.content.decode()]
    assert echte and all(m != "a/m5" for _, m in echte)  # das durchgefallene Modell sah nie echte Daten
    w.uhr.vorspulen(timedelta(hours=1))
    ModellPlaner(z)(AUFTRAG)
    assert "a/m5" not in w.modelle[3:]


# ── Probe sparsam ──────────────────────────────────────────────────────────────────────────────


def test_probe_nur_wenn_der_letzte_erfolg_aelter_als_probe_gueltig_h_ist(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort("pong"), katalog=VIELE)
    z = w.zugang()
    assert z.frage(PROMPT) == "pong"
    modell = w.modelle[0]
    n = len(w.chat)
    assert z.probe(modell) is True and len(w.chat) == n  # frischer Erfolg: der echte Aufruf war die Probe
    w.uhr.vorspulen(timedelta(hours=7))  # probe_gueltig_h = 6
    assert z.probe(modell) is True and len(w.chat) == n + 1
    assert z.probe(modell) is True and len(w.chat) == n + 1


# ── Bündelung ──────────────────────────────────────────────────────────────────────────────────


def abschnitt(nr, tag="2026-12-19"):
    return {"id": f"{tag}-{nr:02d}", "tag": tag, "nr": nr, "zusammenfassung": f"Abschnitt {nr}", "merken": []}


def buendel_handler(r, m, n):
    text = json.loads(r.content)["messages"][-1]["content"]
    ids = re.findall(r'"auftrag": "(\d{4}-\d{2}-\d{2}-\d+)"', text)
    plaene = [{"auftrag": i, "operationen": []} for i in ids]
    return antwort(json.dumps({"plaene": plaene}))


def test_drei_abschnitte_desselben_tages_gehen_in_einen_aufruf(tmp_path):
    w = Welt(tmp_path, buendel_handler)
    planer = baue_planer(w.ki, tmp_path, w.uhr, SCHLUESSEL, schwaerzer=Schwaerzer(), transport=w.transport,
                         eignungstest=False)
    plaene = planer.plane_mehrere([abschnitt(1), abschnitt(2), abschnitt(3)])
    assert len(w.chat) == 1
    assert set(plaene) == {"2026-12-19-01", "2026-12-19-02", "2026-12-19-03"}
    assert all(p == {"operationen": []} for p in plaene.values())


def test_buendel_ueber_dem_kontextlimit_wird_geteilt(tmp_path):
    class Eng:
        def kontext_zeichen(self):
            return 100  # nur ein Abschnitt passt

        def frage(self, prompt):
            return json.dumps({"operationen": []})

    planer = ModellPlaner(Eng())
    assert set(planer.plane_mehrere([abschnitt(1), abschnitt(2), abschnitt(3)])) == {
        "2026-12-19-01", "2026-12-19-02", "2026-12-19-03"}


def test_buendel_mit_unlesbarer_antwort_faellt_auf_einzelaufrufe_zurueck(tmp_path):
    prompts = []

    class Z:
        def frage(self, prompt):
            prompts.append(prompt)
            return "müll" if len(prompts) == 1 else json.dumps({"operationen": []})

    plaene = ModellPlaner(Z()).plane_mehrere([abschnitt(1), abschnitt(2)])
    assert len(prompts) == 3 and all(p == {"operationen": []} for p in plaene.values())


def test_arbeiter_buendelt_offene_auftraege_eines_tages(tmp_path):
    w = Welt(tmp_path, buendel_handler)
    planer = baue_planer(w.ki, tmp_path, w.uhr, SCHLUESSEL, schwaerzer=Schwaerzer(), transport=w.transport,
                         eignungstest=False)
    ordner = Auftragsordner(tmp_path / "gk", w.uhr)
    arbeiter = Arbeiter(tmp_path, w.uhr, planer, modell="frei")
    arbeiter.herzschlag()
    for nr in (1, 2, 3):
        ordner.lege_ab({**abschnitt(nr), "ts": w.uhr.jetzt().isoformat()})
    assert arbeiter.lauf_einmal() == 3
    assert len(w.chat) == 1


# ── Ausfall: kein Plan, kein Dauerfeuer ────────────────────────────────────────────────────────


def test_100_auftraege_bei_pausiertem_zugang_machen_keinen_netzaufruf(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort("ok"))
    Zustaende(tmp_path / "gk", w.uhr).pausiere_bis(w.uhr.jetzt() + timedelta(hours=5), "402")
    planer = baue_planer(w.ki, tmp_path, w.uhr, SCHLUESSEL, schwaerzer=Schwaerzer(), transport=w.transport)
    ordner = Auftragsordner(tmp_path / "gk", w.uhr)
    arbeiter = Arbeiter(tmp_path, w.uhr, planer, modell="frei")
    arbeiter.herzschlag()
    for tag in range(1, 11):
        for nr in range(1, 11):
            ordner.lege_ab({**abschnitt(nr, f"2026-12-{tag:02d}"), "ts": w.uhr.jetzt().isoformat()})
    assert arbeiter.lauf_einmal() == 100
    assert w.aufrufe == []
    status = [json.loads(p.read_text())["status"] for p in (tmp_path / "gk" / "ergebnisse").glob("*.json")]
    assert len(status) == 100 and set(status) == {"kein_modell"}


# ── Meldung an die Anzeige ─────────────────────────────────────────────────────────────────────


def test_hinweis_des_arbeiters_wird_einmal_an_den_kern_gereicht(tmp_path):
    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    assert ordner.hinweise_abholen() == []
    ordner.hinweis_schreiben("Freier Zugang: Schlüssel abgelehnt")
    ordner.hinweis_schreiben("Freier Zugang: Schlüssel abgelehnt")
    assert ordner.hinweise_abholen() == ["Freier Zugang: Schlüssel abgelehnt"] * 2
    assert ordner.hinweise_abholen() == []


def test_401_im_arbeiter_erzeugt_genau_einen_hinweis(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: httpx.Response(401, text="no"))
    ordner = Auftragsordner(tmp_path / "gk", w.uhr)
    planer = baue_planer(w.ki, tmp_path, w.uhr, SCHLUESSEL, schwaerzer=Schwaerzer(), transport=w.transport,
                         melde=ordner.hinweis_schreiben)
    arbeiter = Arbeiter(tmp_path, w.uhr, planer, modell="frei")
    arbeiter.herzschlag()
    for nr in (1, 2, 3):
        ordner.lege_ab({**abschnitt(nr, f"2026-12-{nr:02d}"), "ts": w.uhr.jetzt().isoformat()})
    arbeiter.lauf_einmal()
    hinweise = ordner.hinweise_abholen()
    assert len(hinweise) == 1 and SCHLUESSEL not in hinweise[0]
    assert len(w.chat) == 1


def test_orchestrator_reicht_hinweise_des_arbeiters_weiter(tmp_path):
    from jarvis.core.gedaechtnis import Gedaechtnis

    uhr = SimulierteUhr(START)
    ordner = Auftragsordner(tmp_path / "gk", uhr)
    g = Gedaechtnis(tmp_path, uhr, lambda t: "x", auftraege=ordner)
    ordner.hinweis_schreiben("Hallo")
    assert g.gk_hinweise() == ["Hallo"] and g.gk_hinweise() == []


# ── Anforderung ────────────────────────────────────────────────────────────────────────────────


def test_sic_21_ist_in_den_anforderungen_verknuepft():
    pfad = Path(__file__).resolve().parent.parent / "docs" / "requirements.md"
    zeilen = [z for z in pfad.read_text(encoding="utf-8").splitlines() if "SIC-21" in z]
    assert zeilen and any("test_zugang_zustand" in z for z in zeilen)


def test_prompt_wird_nicht_durch_den_eignungstest_verfaelscht():
    # Sicherung gegen versehentliche Wiederverwendung: der Eignungsprompt enthält nur den synthetischen Auftrag
    from jarvis.gk.planer import baue_prompt

    p = baue_prompt([SYNTHETISCHER_AUFTRAG])
    assert isinstance(p, Prompt) and SYN_ID in p.nachrichten[0].text and isinstance(p.nachrichten[0], Nachricht)
