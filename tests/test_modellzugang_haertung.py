"""TASK-146: Härtung des freien Modellzugangs (SEC-F-13 bis -17, -19; Kritiker F-07, F-08). Fake-Transport, Fake-Uhr."""

from __future__ import annotations

import json
import os
import threading
import time
from datetime import timedelta

import pytest

from jarvis.config.laden import lade
from jarvis.gk import schluessel as schluessel_modul
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from jarvis.gk.katalog import Katalog, KatalogFehler, ist_frei, lese_katalog
from jarvis.gk.schluessel import lade_schluessel_datei
from jarvis.gk.sperre import Instanzsperre, ablage_sperre
from jarvis.gk.zaehler import Zaehler
from jarvis.gk.zustand import Zustaende
from jarvis.model import openai_adapter
from jarvis.model.http import httpx
from jarvis.model.openai_adapter import erzeuge
from jarvis.model.port import Fehler, Fertig, TextTeil
from tests.hilfen import SimulierteUhr
from tests.test_freier_zugang import (
    SCHLUESSEL,
    START,
    adapter,
    delta,
    ende,
    ereignisse,
    ok,
    sse,
)
from tests.test_zugang_zustand import PROMPT, Welt, antwort

# ── SEC-F-13: Antwort- und Fehlerkörper haben eine Größengrenze ────────────────────────────────


def _strom(chunks: int, teil: bytes, gelesen: list[int]):
    def erzeuge_teile():
        for i in range(chunks):
            gelesen.append(i)
            yield teil

    return erzeuge_teile()


def test_fehlerkoerper_wird_nur_begrenzt_gelesen_und_gekuerzt():
    gelesen: list[int] = []
    a, _ = adapter(lambda r: httpx.Response(500, content=_strom(160, b"x" * 65536, gelesen)))
    fehler = [e for e in ereignisse(a) if isinstance(e, Fehler)][0]
    assert fehler.status == 500 and len(fehler.meldung) <= openai_adapter.MELDUNG_MAX
    assert len(gelesen) < 10  # nicht die ganzen 10 MiB


def test_antwortstrom_ueber_der_gesamtgrenze_ist_ein_fehlschlag_ohne_weiteres_lesen():
    gelesen: list[int] = []
    zeile = ("data: " + json.dumps(delta("y" * 1000)) + "\n\n").encode()
    chunks = (openai_adapter.ANTWORT_MAX_BYTES // len(zeile)) * 3
    a, _ = adapter(lambda r: ok(b"".join(_strom(chunks, zeile, gelesen))))
    e = ereignisse(a)
    assert isinstance(e[-1], Fehler) and e[-1].art == "ungueltig"
    assert not any(isinstance(x, Fertig) for x in e)
    assert sum(len(x.text) for x in e if isinstance(x, TextTeil)) <= openai_adapter.ANTWORT_MAX_BYTES


def test_einzelne_endlose_zeile_ohne_umbruch_ist_ein_fehlschlag():
    gelesen: list[int] = []
    a, _ = adapter(lambda r: ok(b"data: " + b"z" * (openai_adapter.ZEILE_MAX_BYTES + 10)))
    e = ereignisse(a)
    assert isinstance(e[-1], Fehler) and e[-1].art == "ungueltig" and not gelesen


def test_normale_antwort_mit_crlf_und_kommentaren_bleibt_lesbar():
    roh = (": PROCESSING\r\n\r\ndata: " + json.dumps(delta("Hi")) + "\r\n\r\ndata: " + json.dumps(ende())
           + "\r\n\r\ndata: [DONE]\r\n\r\n").encode()
    a, _ = adapter(lambda r: ok(roh))
    e = ereignisse(a)
    assert [x.text for x in e if isinstance(x, TextTeil)] == ["Hi"] and isinstance(e[-1], Fertig)


def test_einzellauf_nimmt_die_instanzsperre(tmp_path, capsys):
    from jarvis.gk.__main__ import main

    halter = Instanzsperre(tmp_path / "gk")
    assert halter.halte()
    try:
        assert main(["--einmal", "--wurzel", str(tmp_path)], vorbereiten=lambda: None) == 3
        assert "läuft bereits" in capsys.readouterr().err
    finally:
        halter.gib_frei()
    assert main(["--einmal", "--wurzel", str(tmp_path)], vorbereiten=lambda: None) == 0
    nachher = Instanzsperre(tmp_path / "gk")
    assert nachher.halte()
    nachher.gib_frei()


# ── F-08: Datenstrom ohne [DONE] gilt nicht als Erfolg ──────────────────────────────────────────


def test_strom_ohne_done_ist_kein_erfolg():
    a, _ = adapter(lambda r: ok(sse(delta("Teil"), ende(), fertig=False)))
    e = ereignisse(a)
    assert isinstance(e[-1], Fehler) and e[-1].art == "ueberlastet" and e[-1].status is None
    assert not any(isinstance(x, Fertig) for x in e)


def test_zugang_wertet_strom_ohne_done_als_fehlschlag_und_kuehlt_ab(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: ok(sse(delta("x"), ende(), fertig=False)))
    z = w.zugang()
    assert z.frage(PROMPT) is None
    assert z.zustaende.zustand(w.modelle[0]) == "abkuehlen"


# ── SEC-F-14: alle Preisfelder zählen ────────────────────────────────────────────────────────────


def _eintrag(kennung: str, preise: dict | None):
    roh: dict = {"id": kennung, "name": "x", "context_length": 32000}
    if preise is not None:
        roh["pricing"] = preise
    return lese_katalog(json.dumps({"data": [roh]}).encode())[0]


@pytest.mark.parametrize("weitere", [
    {"request": "0.01"}, {"image": "0.5"}, {"web_search": "0.002"}, {"internal_reasoning": "0.000001"},
    {"input_cache_read": "0.1"}, {"request": "abc"}, {"image": None}, {"web_search": [1]}, {"audio": "1"},
])
def test_ein_preis_ungleich_null_in_einem_beliebigen_feld_macht_das_modell_nicht_frei(weitere):
    preise = {"prompt": "0", "completion": "0", **weitere}
    assert ist_frei(_eintrag("a/m", preise)) is False
    assert ist_frei(_eintrag("a/m:free", preise)) is False  # der Name gewinnt nie gegen einen Preis


@pytest.mark.parametrize("weitere", [
    {"Audio_In": "0.00002", "Image2": "0"}, {"Image": "0.01", "Request": "0"}, {"Image 2": "0.5", "Image-2": "0"},
    {"Image2": "0.5", "image2": "0"}, {"a b": "0", "a-b": "0.1", "a.b": "0"},
])
def test_unbekannt_benannte_oder_kollidierende_preisfelder_verlieren_nie_ihren_preis(weitere):
    assert ist_frei(_eintrag("a/m", {"prompt": "0", "completion": "0", **weitere})) is False


@pytest.mark.parametrize("preise", [
    {"prompt": "0.5", "completion": "0", "Prompt": "0"}, {"prompt": "0", "completion": "0.5", "COMPLETION": "0"},
    {"prompt": "0", "completion": "0", "Prompt": "0.5"}, {"prompt": "0", "completion": "0", "Completion ": "0.5"},
])
def test_preisfelder_mit_namen_von_prompt_und_completion_ueberschreiben_sich_nie_auch_nicht_aus_der_ablage(
        tmp_path, preise):
    roh = json.dumps({"data": [{"id": "a/m", "name": "x", "context_length": 32000, "pricing": preise}]}).encode()
    uhr = SimulierteUhr(START)
    frisch = Katalog(tmp_path, uhr, lambda: roh).laden()

    def kaputt():
        raise KatalogFehler("aus")

    aus_ablage = Katalog(tmp_path, uhr, kaputt).laden()  # frisch gespeichert, jetzt aus der Ablage gelesen
    assert ist_frei(frisch[0]) is False and ist_frei(aus_ablage[0]) is False


@pytest.mark.parametrize("preise", [
    {"prompt": "0.00000000000015", "completion": "0.00000000000015"}, {"prompt": "1000", "completion": "1000"},
    {"prompt": "abc", "completion": "abc"}, {"prompt": "abc"}, {"completion": "1000"},
    {"prompt": "0", "completion": "abc"}, {"prompt": "abc", "completion": "0"}, {"prompt": "$0", "completion": None},
])
def test_free_mit_unlesbarem_hauptpreis_gilt_nicht_als_frei_frisch_und_aus_der_ablage(tmp_path, preise):
    roh = json.dumps({"data": [{"id": "a/m:free", "name": "x", "context_length": 32000, "pricing": preise}]}).encode()
    uhr = SimulierteUhr(START)
    frisch = Katalog(tmp_path, uhr, lambda: roh).laden()

    def kaputt():
        raise KatalogFehler("aus")

    aus_ablage = Katalog(tmp_path, uhr, kaputt).laden()
    assert ist_frei(frisch[0]) is False and ist_frei(aus_ablage[0]) is False


def test_ablage_mit_altem_schema_wird_nicht_als_frei_gewertet_sondern_neu_abgerufen(tmp_path):
    """F-09 (TASK-150): Vor dem Fix gespeichert war ein unlesbarer Hauptpreis ``None`` und damit bei ``:free`` frei."""
    uhr = SimulierteUhr(START)
    alt = {"abruf": uhr.jetzt().isoformat(),
           "modelle": [{"id": "a/m:free", "name": "x", "kontext": 32000, "preis_prompt": None,
                        "preis_completion": None, "preise_weitere": {}, "parameter": []}]}
    (tmp_path / "katalog.json").write_text(json.dumps(alt), encoding="utf-8")

    def kaputt():
        raise KatalogFehler("aus")

    assert Katalog(tmp_path, uhr, kaputt).laden() is None  # alte Ablage: kein brauchbarer Stand, nichts gilt als frei
    roh = json.dumps({"data": [{"id": "a/m:free", "name": "x", "context_length": 32000,
                                "pricing": {"prompt": "abc", "completion": "abc"}}]}).encode()
    neu = Katalog(tmp_path, uhr, lambda: roh).laden()  # frischer Abruf ersetzt die Ablage
    assert ist_frei(neu[0]) is False
    assert json.loads((tmp_path / "katalog.json").read_text(encoding="utf-8"))["schema"] >= 2
    assert ist_frei(Katalog(tmp_path, uhr, kaputt).laden()[0]) is False


def test_fehlende_hauptpreise_bleiben_bei_free_frei_auch_aus_der_ablage(tmp_path):
    for preise in (None, {}, {"prompt": None, "completion": None}):
        roh = {"id": "a/m:free", "name": "x", "context_length": 1}
        if preise is not None:
            roh["pricing"] = preise
        daten = json.dumps({"data": [roh]}).encode()
        uhr = SimulierteUhr(START)
        frisch = Katalog(tmp_path, uhr, lambda d=daten: d).laden(erzwingen=True)

        def kaputt():
            raise KatalogFehler("aus")

        aus_ablage = Katalog(tmp_path, uhr, kaputt).laden()
        assert ist_frei(frisch[0]) and ist_frei(aus_ablage[0])


def test_alle_felder_null_oder_fehlend_bleibt_frei():
    assert ist_frei(_eintrag("a/m", {"prompt": "0", "completion": "0", "request": "0", "image": 0,
                                     "web_search": "0.0", "internal_reasoning": "0"}))
    assert ist_frei(_eintrag("a/m:free", None))
    assert ist_frei(_eintrag("a/m:free", {"request": "0"}))


def test_weitere_preise_ueberstehen_die_ablage(tmp_path):
    roh = json.dumps({"data": [{"id": "a/m", "name": "x", "context_length": 32000,
                                "pricing": {"prompt": "0", "completion": "0", "request": "0.01"}}]}).encode()
    uhr = SimulierteUhr(START)
    Katalog(tmp_path, uhr, lambda: roh).laden()

    def kaputt():
        raise KatalogFehler("aus")

    geladen = Katalog(tmp_path, uhr, kaputt, erneuern_h=1).laden()  # aus der Ablage, ohne Abruf
    assert geladen is not None and ist_frei(geladen[0]) is False


# ── SEC-F-15 / F-08: die Probe prüft „nur frei“ wie jeder Aufruf ─────────────────────────────────

GEMISCHT = {"data": [
    {"id": "a/frei:free", "name": "f", "context_length": 32000, "pricing": {"prompt": "0", "completion": "0"}},
    {"id": "a/bezahlt", "name": "b", "context_length": 32000, "pricing": {"prompt": "0.5", "completion": "0"}},
]}


def test_probe_ruft_kein_bezahltes_und_kein_unbekanntes_modell_auf(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort(), katalog=GEMISCHT)
    z = w.zugang()
    assert z.probe("a/bezahlt") is False and z.probe("a/gibt-es-nicht") is False
    assert w.chat == []


def test_probe_eines_freien_modells_ruft_auf_und_ist_danach_gueltig(tmp_path):
    w = Welt(tmp_path, lambda r, m, n: antwort("ok"), katalog=GEMISCHT)
    z = w.zugang()
    assert z.probe("a/frei:free") is True and len(w.chat) == 1
    assert z.probe("a/frei:free") is True and len(w.chat) == 1  # gültig, kein zweiter Aufruf


# ── SEC-F-16: kein trust_env (netrc, Proxy-Variablen) ───────────────────────────────────────────


def test_clients_nutzen_weder_proxy_variablen_noch_netrc(monkeypatch, tmp_path):
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.invalid:3128")
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.invalid:3128")
    assert erzeuge("https://x.invalid/api", "k")._client.trust_env is False
    w = Welt(tmp_path, lambda r, m, n: antwort())
    z = w.zugang()
    assert z._katalog_client.trust_env is False
    assert z._adapter._client.trust_env is False


# ── SEC-F-17: Positivliste für die Basis-URL, Schlüsseldatei mit Eigentümer- und Symlink-Prüfung ─


def _nutzer(tmp_path, text):
    d = tmp_path / "nutzer"
    d.mkdir(exist_ok=True)
    (d / "gedaechtnis_ki.yaml").write_text(text, encoding="utf-8")
    return lade(d)


def test_vorgabe_host_ist_openrouter_und_andere_hosts_werden_abgelehnt(tmp_path):
    assert lade(None).gedaechtnis_ki.zugang.erlaubte_hosts == ("openrouter.ai",)
    konf = _nutzer(tmp_path, "zugang:\n  basis_url: https://evil.example/api/v1\n")
    assert konf.gedaechtnis_ki == lade(None).gedaechtnis_ki and any("basis_url" in w for w in konf.warnungen)


def test_ein_anderer_host_geht_nur_ueber_die_ausdrueckliche_liste(tmp_path):
    konf = _nutzer(tmp_path, "zugang:\n  basis_url: https://eigen.example/v1\n  erlaubte_hosts: [eigen.example]\n")
    assert konf.gedaechtnis_ki.zugang.basis_url == "https://eigen.example/v1" and not konf.warnungen


@pytest.mark.parametrize("url", ["https://openrouter.ai.evil.example/v1", "https://evil.example@openrouter.ai.x/v1",
                                 "https://user@evil.example/v1"])
def test_host_wird_exakt_verglichen_nicht_als_praefix(tmp_path, url):
    konf = _nutzer(tmp_path, f"zugang:\n  basis_url: {url}\n")
    assert konf.gedaechtnis_ki == lade(None).gedaechtnis_ki and konf.warnungen


def test_lokaler_dienst_bleibt_ohne_liste_erlaubt(tmp_path):
    konf = _nutzer(tmp_path, "zugang:\n  basis_url: http://localhost:11434/v1\n")
    assert konf.gedaechtnis_ki.zugang.basis_url == "http://localhost:11434/v1" and not konf.warnungen


def _schluesseldatei(pfad, modus=0o600):
    pfad.write_text("OPENROUTER_API_KEY=" + SCHLUESSEL + "\n", encoding="utf-8")
    pfad.chmod(modus)
    return pfad


def test_schluesseldatei_normal_wird_gelesen(tmp_path):
    wert, hinweise = lade_schluessel_datei(_schluesseldatei(tmp_path / "k"), "OPENROUTER_API_KEY")
    assert wert == SCHLUESSEL and hinweise == []


def test_schluesseldatei_als_symlink_wird_nicht_gelesen(tmp_path):
    echt = _schluesseldatei(tmp_path / "echt")
    (tmp_path / "link").symlink_to(echt)
    wert, hinweise = lade_schluessel_datei(tmp_path / "link", "OPENROUTER_API_KEY")
    assert wert is None and hinweise and SCHLUESSEL not in " ".join(hinweise)


def test_schluesseldatei_eines_anderen_eigentuemers_wird_nicht_gelesen(tmp_path, monkeypatch):
    datei = _schluesseldatei(tmp_path / "k")
    monkeypatch.setattr(schluessel_modul.os, "getuid", lambda: os.stat(datei).st_uid + 1)
    wert, hinweise = lade_schluessel_datei(datei, "OPENROUTER_API_KEY")
    assert wert is None and any("Eigentümer" in h for h in hinweise) and SCHLUESSEL not in " ".join(hinweise)


def test_schluesseldatei_keine_normale_datei_wird_nicht_gelesen(tmp_path):
    ordner = tmp_path / "ordner"
    ordner.mkdir()
    ordner.chmod(0o600)
    wert, hinweise = lade_schluessel_datei(ordner, "OPENROUTER_API_KEY")
    assert wert is None and hinweise


# ── SEC-F-19: Instanzschutz und Sperren für zaehler.json und modelle.json ────────────────────────


def test_instanzsperre_laesst_nur_eine_instanz_zu(tmp_path):
    a, b = Instanzsperre(tmp_path), Instanzsperre(tmp_path)
    assert a.halte() is True and b.halte() is False
    a.gib_frei()
    assert b.halte() is True
    b.gib_frei()


def test_zweiter_arbeiter_arbeitet_nicht_solange_der_erste_die_sperre_haelt(tmp_path):
    uhr = SimulierteUhr(START)
    erster = Instanzsperre(tmp_path / "gk")
    assert erster.halte()
    stopp = threading.Event()
    zweiter = Arbeiter(tmp_path, uhr, fake_planer)
    t = threading.Thread(target=zweiter.schleife, args=(stopp, 0.01), daemon=True)
    t.start()
    t.join(timeout=5)
    try:
        assert not t.is_alive()  # kehrt sofort zurück, statt zu arbeiten
    finally:
        stopp.set()
        erster.gib_frei()


def test_arbeiter_gibt_die_sperre_nach_der_schleife_frei(tmp_path):
    uhr = SimulierteUhr(START)
    stopp = threading.Event()
    stopp.set()
    Arbeiter(tmp_path, uhr, fake_planer).schleife(stopp, 0.01)
    nachher = Instanzsperre(tmp_path / "gk")
    assert nachher.halte() is True
    nachher.gib_frei()


def _blockiert(aktion, sperre_datei, tmp_path) -> tuple[bool, bool]:
    """(blockiert während die Sperre gehalten wird, fertig danach)."""
    fertig = threading.Event()
    with ablage_sperre(sperre_datei):
        t = threading.Thread(target=lambda: (aktion(), fertig.set()), daemon=True)
        t.start()
        time.sleep(0.3)
        blockiert = not fertig.is_set()
    t.join(timeout=5)
    return blockiert, fertig.is_set()


def test_zaehler_schreibt_unter_der_dateisperre(tmp_path):
    z = Zaehler(tmp_path, SimulierteUhr(START), je_tag=40, je_minute=6, laeufe_je_tag=30)
    blockiert, fertig = _blockiert(z.buche_anfrage, tmp_path / "zaehler.json", tmp_path)
    assert blockiert and fertig and z.anfragen_heute() == 1


def test_zustaende_schreiben_unter_der_dateisperre(tmp_path):
    z = Zustaende(tmp_path, SimulierteUhr(START))
    blockiert, fertig = _blockiert(lambda: z.erfolg("a/m:free", 1.0), tmp_path / "modelle.json", tmp_path)
    assert blockiert and fertig and z.zustand("a/m:free") == "bereit"


def test_zwei_zustandsobjekte_ueberschreiben_sich_nicht(tmp_path):
    uhr = SimulierteUhr(START)
    a, b = Zustaende(tmp_path, uhr), Zustaende(tmp_path, uhr)  # b kennt den Stand von a nicht
    a.erfolg("a/eins:free", 1.0)
    b.erfolg("a/zwei:free", 2.0)
    neu = Zustaende(tmp_path, uhr)
    assert neu.zustand("a/eins:free") == "bereit" and neu.zustand("a/zwei:free") == "bereit"


def test_zaehler_zwei_objekte_zaehlen_zusammen(tmp_path):
    uhr = SimulierteUhr(START)
    a = Zaehler(tmp_path, uhr, je_tag=40, je_minute=6, laeufe_je_tag=30)
    b = Zaehler(tmp_path, uhr, je_tag=40, je_minute=6, laeufe_je_tag=30)
    for _ in range(5):
        a.buche_anfrage()
        b.buche_anfrage()
    assert a.anfragen_heute() == 10


@pytest.mark.parametrize("inhalt", [
    {"modelle": {"a/b:free": {"fehler": "x"}}, "konto": {"pause_bis": 5}},      # Eintrag ohne Zustand
    {"modelle": {"a/b:free": {"zustand": "unsinn"}}, "konto": {}},               # unbekannter Zustand
    {"modelle": {"a/b:free": {"zustand": "abkuehlen", "bis": 17, "fehler": "z"}}, "konto": []},
    {"modelle": [], "konto": "x"},
    {"modelle": {"a/b:free": {"zustand": "bereit", "dauer_s": "lang", "zuletzt_ok": ["x"], "plan_fehler": "?"}}},
    [1, 2, 3],
])
def test_beschaedigte_zustandsdatei_fuehrt_zum_neuaufbau_statt_keyerror(tmp_path, inhalt):
    (tmp_path / "modelle.json").write_text(json.dumps(inhalt), encoding="utf-8")
    z = Zustaende(tmp_path, SimulierteUhr(START))
    assert z.pause_bis() is None
    assert z.zustand("a/b:free") in ("unbekannt", "bereit", "abkuehlen")
    z.nutzbar("a/b:free"), z.gesperrt(["a/b:free"]), z.erfolge(), z.dauern()
    z.abkuehlen("a/b:free")  # schreibt wieder eine gültige Datei
    z.plan_ungueltig("a/b:free")
    assert isinstance(json.loads((tmp_path / "modelle.json").read_text()), dict)


# ── F-07: Katalogabruf nach Fehlschlag mit Pause ────────────────────────────────────────────────


def test_katalogabruf_nach_fehlschlag_pausiert_statt_bei_jeder_anfrage_neu_zu_versuchen(tmp_path):
    uhr = SimulierteUhr(START)
    abrufe: list[int] = []

    def abruf():
        abrufe.append(1)
        raise KatalogFehler("aus")

    k = Katalog(tmp_path, uhr, abruf)
    assert all(k.laden() is None for _ in range(6)) and len(abrufe) == 1
    assert k.laden(erzwingen=True) is None and len(abrufe) == 1  # auch ein erzwungenes Laden hält die Pause ein
    uhr.vorspulen(timedelta(minutes=6))
    assert k.laden() is None and len(abrufe) == 2


def test_nach_der_pause_gilt_ein_gelungener_abruf_wieder_normal(tmp_path):
    uhr = SimulierteUhr(START)
    zustand = {"geht": False}
    abrufe: list[int] = []

    def abruf():
        abrufe.append(1)
        if not zustand["geht"]:
            raise KatalogFehler("aus")
        return json.dumps(GEMISCHT).encode()

    k = Katalog(tmp_path, uhr, abruf)
    assert k.laden() is None
    zustand["geht"] = True
    uhr.vorspulen(timedelta(minutes=6))
    assert k.laden() is not None and k.laden() is not None and len(abrufe) == 2  # danach aus der Ablage


def test_alter_katalog_bleibt_in_der_pause_nutzbar(tmp_path):
    uhr = SimulierteUhr(START)
    Katalog(tmp_path, uhr, lambda: json.dumps(GEMISCHT).encode()).laden()
    uhr.vorspulen(timedelta(hours=30))  # abgelaufen, aber jünger als 7 Tage

    def abruf():
        raise KatalogFehler("aus")

    k = Katalog(tmp_path, uhr, abruf)
    assert k.laden() is not None and k.laden() is not None
