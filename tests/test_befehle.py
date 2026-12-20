"""TASK-024: Befehlserkennung und Befehle (ARCH-014; SWR-CORE-007 … -011, SWR-UI-008 Kernseite).

Kein Modell, kein Netz: Das Modell ist ein Bearbeiter-Ersatz, der jeden Aufruf zählt; die Sprachausgabe ist
``FakeSprecher``; die Erkennung liefert vorgegebene Texte.
"""

from __future__ import annotations

import asyncio
import threading
import time

import pytest

from jarvis.config import lade
from jarvis.core.antwortmodus import Antwortmodus
from jarvis.core.befehle import Befehlssatz
from jarvis.core.dialog import Anfrage, Dialog, Zustand
from tests.fakes import FakeSprecher
from tests.hilfen import SimulierteUhr
from tests.test_antwortmodus import FUENF, antwort
from tests.test_dialog import (
    START,
    Anzeige,
    Ereignis,
    FakeErkenner,
    ListenBearbeiter,
    _aeusserung,
    _lauf,
    _warte_bis,
)

KONF = lade()


def _satz(**kwargs) -> tuple[Befehlssatz, Antwortmodus, FakeSprecher, Anzeige]:
    modus = Antwortmodus(KONF.antwort)
    sprecher = FakeSprecher()
    anzeige = Anzeige()
    return Befehlssatz(KONF.befehle, modus, sprecher, anzeige, **kwargs), modus, sprecher, anzeige


def _schritt_satz():
    satz, modus, sprecher, anzeige = _satz()
    modus.verarbeite(antwort("Wir richten cron ein. Schritt 1: tu 1.", "schritte", schritte=FUENF))
    return satz, modus, sprecher, anzeige


def _name(satz: Befehlssatz, text: str):
    treffer = satz.erkenne(text)
    return None if treffer is None else (treffer.name, treffer.nr)


# ── Erkennung ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("Jarvis stopp", "stopp"), ("Jarvis, stopp!", "stopp"), ("jarvis stopp.", "stopp"),
        ("Mute", "mute"), ("Jarvis mute", "mute"), ("Jarvis weiter", "weiter"),
        ("Wiederholen", "wiederholen"), ("Nochmal", "wiederholen"),
        ("Lauter", "lauter"), ("Leiser", "leiser"), ("Zurück", "zurueck"),
        ("Anzeige schließen", "anzeige_schliessen"), ("Debug an", "debug_an"), ("Debug aus", "debug_aus"),
        ("Hilfe", "hilfe"), ("Kürzer", "kuerzer"), ("Ausführlicher", "ausfuehrlicher"),
        ("Schritt für Schritt", "schritt_fuer_schritt"),
        ("Weiter runter", "scroll_runter"), ("Weiter hoch", "scroll_hoch"),
    ],
)
def test_swr_core_007_jede_variante_der_befehlsliste_wird_erkannt(text, name):
    satz, *_ = _satz()
    assert _name(satz, text) == (name, None)


def test_swr_core_007_alle_befehle_der_liste_sind_erkennbar():
    satz, *_ = _schritt_satz()
    erkannt = {satz.erkenne(w).name for b in KONF.befehle.befehle.values() for w in b.woerter if satz.erkenne(w)}
    erkannt |= {satz.erkenne("Schritt 2").name}  # „Schritt n“ gilt nur mit Nummer
    assert erkannt == set(KONF.befehle.befehle)


@pytest.mark.parametrize("text", ["Stopp", "stopp!", "Wann muss ich stoppen?", "Bitte stopp den Timer", "Halt", ""])
def test_swr_core_009_stopp_allein_oder_im_satz_ist_kein_befehl(text):
    satz, *_ = _satz()
    assert satz.erkenne(text) is None


@pytest.mark.parametrize("text", ["weiter", "fertig", "beenden", "Schritt 3", "nochmal", "Schritt zwei"])
def test_schrittbefehle_nur_im_schrittmodus(text):
    satz, *_ = _satz()
    assert _name(satz, text) in (None, ("wiederholen", None))
    satz, *_ = _schritt_satz()
    assert satz.erkenne(text) is not None


def test_schritt_nummer_als_ziffer_und_wort():
    satz, *_ = _schritt_satz()
    assert _name(satz, "Schritt 3") == ("schritt_nr", 3)
    assert _name(satz, "Schritt vier.") == ("schritt_nr", 4)
    assert _name(satz, "Schritt für Schritt") == ("schritt_fuer_schritt", None)
    assert _name(satz, "Schritt") is None
    assert _name(satz, "Schritt 3 bitte") is None


@pytest.mark.parametrize(
    "text", ["Wie spät ist es", "Jarvis wie wird das Wetter", "Hilfe mir beim Umzug", "weiter runter bitte"])
def test_normale_saetze_sind_keine_befehle(text):
    satz, *_ = _schritt_satz()
    assert satz.erkenne(text) is None


def test_swr_core_010_kein_befehl_beendet_den_prozess():
    satz, *_ = _schritt_satz()
    for text in ("beenden", "Jarvis beenden", "Programm beenden", "Jarvis ausschalten", "Herunterfahren"):
        assert _name(satz, text) in (None, ("schritt_fertig", None))
    assert not any("beenden" in w for n, b in KONF.befehle.befehle.items() if n != "schritt_fertig" for w in b.woerter)


def test_kurze_aeusserungen_der_konfigurierbaren_liste():
    satz, *_ = _satz()
    assert [satz.verwirft(t) for t in ("Stopp", "Halt!", "Moment", "halt dich fest", "Wie spät ist es")] == [
        True, True, True, False, False]
    eigene = Befehlssatz(KONF.befehle.__class__(befehle=KONF.befehle.befehle, verwerfen=("ruhe",)),
                         Antwortmodus(KONF.antwort), FakeSprecher(), Anzeige())
    assert eigene.verwirft("Ruhe") and not eigene.verwirft("Stopp")


# ── Wirkung je Befehl (SWR-CORE-010) ────────────────────────────────────────


def test_swr_core_010_lauter_und_leiser_rufen_die_ausgabe():
    satz, _, sprecher, anzeige = _satz()
    satz.fuehre_aus(satz.erkenne("Lauter"), ())
    satz.fuehre_aus(satz.erkenne("Leiser"), ())
    assert sprecher.aufrufe == ["lauter", "leiser"]
    assert [n["typ"] for n in anzeige.nachrichten] == ["meldung", "meldung"]


def test_swr_core_010_wiederholen_spricht_die_letzte_antwort_erneut():
    satz, *_, anzeige = _satz()
    wirkung = satz.fuehre_aus(satz.erkenne("Wiederholen"), ("Es ist zwölf Uhr.", "Schönen Tag."))
    assert wirkung.sprechen == ("Es ist zwölf Uhr.", "Schönen Tag.")
    assert satz.fuehre_aus(satz.erkenne("Nochmal"), ()).sprechen == ()


def test_swr_core_010_debug_an_und_aus():
    satz, *_, anzeige = _satz()
    assert satz.debug is False
    satz.fuehre_aus(satz.erkenne("Debug an"), ())
    assert satz.debug is True
    satz.fuehre_aus(satz.erkenne("Debug aus"), ())
    assert satz.debug is False
    assert anzeige.nachrichten == [{"typ": "debug", "an": True}, {"typ": "debug", "an": False}]


def test_swr_core_010_hilfe_zeigt_alle_befehle_auf_der_anzeige():
    satz, *_, anzeige = _satz()
    satz.fuehre_aus(satz.erkenne("Hilfe"), ())
    (nachricht,) = anzeige.nachrichten
    assert nachricht["typ"] == "fenster_oeffnen" and nachricht["art"] == "hilfe"
    for befehl in KONF.befehle.befehle.values():
        assert befehl.woerter[0] in nachricht["markdown"].lower()


def test_swr_core_010_anzeige_schliessen_oberstes_fenster_sonst_langfassung_leeren():
    satz, *_, anzeige = _satz()
    satz.fuehre_aus(satz.erkenne("Anzeige schließen"), ())
    assert anzeige.nachrichten[-1] == {"typ": "anzeige_leeren"}
    satz.melde_fenster("verlauf")
    satz.fuehre_aus(satz.erkenne("Anzeige schließen"), ())
    assert anzeige.nachrichten[-1] == {"typ": "fenster_schliessen", "fenster_id": "verlauf"}
    satz.fuehre_aus(satz.erkenne("Anzeige schließen"), ())
    assert anzeige.nachrichten[-1] == {"typ": "anzeige_leeren"}


def test_swr_core_010_zurueck_ausserhalb_der_schritte():
    satz, *_, anzeige = _satz()
    satz.melde_langfassung("a-1", "## Eins")
    satz.melde_langfassung("a-2", "## Zwei")
    satz.melde_fenster("hilfe")
    satz.fuehre_aus(satz.erkenne("Zurück"), ())  # oberstes Zusatzfenster
    assert anzeige.nachrichten[-1] == {"typ": "fenster_schliessen", "fenster_id": "hilfe"}
    satz.fuehre_aus(satz.erkenne("Zurück"), ())  # sonst vorherige Langfassung
    assert anzeige.nachrichten[-1] == {"typ": "langfassung", "antwort_id": "a-1", "markdown": "## Eins"}
    satz.fuehre_aus(satz.erkenne("Zurück"), ())  # nichts Früheres: keine Wirkung, kein Fehler
    assert anzeige.nachrichten[-1]["typ"] == "langfassung"


def test_swr_core_010_modus_zurufe_setzen_modus_und_sprechen_die_ansage():
    satz, modus, _, anzeige = _satz()
    wirkung = satz.fuehre_aus(satz.erkenne("Ausführlicher"), ())
    assert wirkung.sprechen == (KONF.antwort.ansagen.gespraech,) and modus.vorgabe == "gespraech"
    assert anzeige.nachrichten[-1]["typ"] == "modus" and anzeige.nachrichten[-1]["modus"] == "gespraech"
    assert satz.fuehre_aus(satz.erkenne("Kürzer"), ()).sprechen == (KONF.antwort.ansagen.kurz,)
    assert satz.fuehre_aus(satz.erkenne("Schritt für Schritt"), ()).sprechen == (KONF.antwort.ansagen.schritte,)
    assert satz.fuehre_aus(satz.erkenne("Schritt für Schritt"), ()).sprechen == ()  # gleicher Modus: keine Ansage


def test_swr_ui_008_scrollen_ist_ein_befehl_ohne_modell():
    nachrichten = []
    modus = Antwortmodus(KONF.antwort)
    satz = Befehlssatz(KONF.befehle, modus, FakeSprecher(), nachrichten.append)
    satz.fuehre_aus(satz.erkenne("Weiter runter"), ())
    satz.fuehre_aus(satz.erkenne("Weiter hoch"), ())
    assert nachrichten == [{"typ": "scrollen", "richtung": "runter"}, {"typ": "scrollen", "richtung": "hoch"}]


@pytest.mark.zeit
def test_swr_core_007_befehlspruefung_und_wirkung_sind_schnell():
    satz, *_ = _schritt_satz()
    t0 = time.perf_counter()
    for text in ("Lauter", "Debug an", "Hilfe", "weiter", "zurück", "Schritt 2", "Wiederholen"):
        satz.fuehre_aus(satz.erkenne(text), ("a",))
    assert (time.perf_counter() - t0) / 7 < 0.05


# ── Schrittbefehle (SWR-CORE-011), Anleitung mit 5 Schritten ────────────────


def _schritt_ist(modus: Antwortmodus, anzeige: Anzeige, nr: int) -> None:
    assert modus.schritt == nr
    meldungen = [n for n in anzeige.nachrichten if n["typ"] == "modus"]
    assert meldungen[-1] == {"typ": "modus", "modus": "schritte", "schritt": nr, "schritte_gesamt": 5}
    liste = [n for n in anzeige.nachrichten if n["typ"] == "schritte"][-1]["schritte"]
    assert liste["aktuell"] == nr
    assert [e["erledigt"] for e in liste["eintraege"]] == [i < nr for i in range(1, 6)]
    assert [e["anzeige"] for e in liste["eintraege"]] == [f"- {i}" for i in range(1, 6)]


def test_swr_core_011_weiter():
    satz, modus, _, anzeige = _schritt_satz()
    wirkung = satz.fuehre_aus(satz.erkenne("weiter"), ())
    assert wirkung.sprechen == ("Schritt 2: tu 2.",)
    _schritt_ist(modus, anzeige, 2)


def test_swr_core_011_weiter_am_ende_bleibt_stehen():
    satz, modus, _, anzeige = _schritt_satz()
    for _ in range(4):
        satz.fuehre_aus(satz.erkenne("weiter"), ())
    assert satz.fuehre_aus(satz.erkenne("weiter"), ()).sprechen == ()
    _schritt_ist(modus, anzeige, 5)


def test_swr_core_011_zurueck():
    satz, modus, _, anzeige = _schritt_satz()
    satz.fuehre_aus(satz.erkenne("weiter"), ())
    satz.fuehre_aus(satz.erkenne("weiter"), ())
    assert satz.fuehre_aus(satz.erkenne("Zurück"), ()).sprechen == ("Schritt 2: tu 2.",)
    _schritt_ist(modus, anzeige, 2)
    satz.fuehre_aus(satz.erkenne("Zurück"), ())
    assert satz.fuehre_aus(satz.erkenne("Zurück"), ()).sprechen == ()  # vor Schritt 1 nichts
    _schritt_ist(modus, anzeige, 1)


def test_swr_core_011_nochmal():
    satz, modus, _, anzeige = _schritt_satz()
    satz.fuehre_aus(satz.erkenne("weiter"), ())
    assert satz.fuehre_aus(satz.erkenne("nochmal"), ("egal",)).sprechen == ("Schritt 2: tu 2.",)
    _schritt_ist(modus, anzeige, 2)


def test_swr_core_011_schritt_n():
    satz, modus, _, anzeige = _schritt_satz()
    assert satz.fuehre_aus(satz.erkenne("Schritt 4"), ()).sprechen == ("Schritt 4: tu 4.",)
    _schritt_ist(modus, anzeige, 4)
    assert satz.fuehre_aus(satz.erkenne("Schritt drei"), ()).sprechen == ("Schritt 3: tu 3.",)
    _schritt_ist(modus, anzeige, 3)
    assert satz.fuehre_aus(satz.erkenne("Schritt 9"), ()).sprechen == ()  # gibt es nicht: keine Änderung
    _schritt_ist(modus, anzeige, 3)


@pytest.mark.parametrize("wort", ["fertig", "beenden"])
def test_swr_core_011_fertig_und_beenden_verlassen_den_schrittmodus(wort):
    satz, modus, _, anzeige = _schritt_satz()
    wirkung = satz.fuehre_aus(satz.erkenne(wort), ())
    assert wirkung.sprechen == (KONF.antwort.ansagen.kurz,)
    assert modus.modus == "kurz" and modus.schritt is None
    assert anzeige.nachrichten[-1]["modus"] == "kurz"
    assert satz.erkenne(wort) is None  # nur im Schrittmodus


# ── Dialog: Befehle ohne Modell ─────────────────────────────────────────────


def _dialog(*texte, bearbeiter=None, sprecher=None, weiter_erkenner=None):
    anzeige = Anzeige()
    modus = Antwortmodus(KONF.antwort)
    sprecher = sprecher or FakeSprecher()
    befehle = Befehlssatz(KONF.befehle, modus, sprecher, anzeige)
    erkenner = FakeErkenner(*texte)
    bearbeiter = bearbeiter or ListenBearbeiter()
    dialog = Dialog(erkenner, bearbeiter, sprecher, anzeige, SimulierteUhr(START), befehle=befehle,
                    weiter_erkenner=weiter_erkenner)
    return dialog, anzeige, bearbeiter, sprecher, modus, befehle, erkenner


def test_swr_core_009_stopp_beendet_ausgabe_bricht_anfrage_ab_antwort_wird_nicht_ausgegeben():
    async def ablauf():
        tor = threading.Event()
        bearbeiter = ListenBearbeiter(["Erster Satz.", "Zweiter Satz."], tor=tor, tor_ab=1)
        dialog, anzeige, _, sprecher, *_ = _dialog("Wie spät ist es?", "Jarvis stopp", bearbeiter=bearbeiter)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: "sprich:Erster Satz." in sprecher.aufrufe)
        t0 = time.monotonic()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.MUTE)  # Idle: erst „Jarvis weiter“ weckt wieder
        assert time.monotonic() - t0 < 0.5
        assert "stopp" in sprecher.aufrufe
        assert bearbeiter.abbrueche[0].abgebrochen
        tor.set()
        await asyncio.sleep(0.1)
        assert "sprich:Zweiter Satz." not in sprecher.aufrufe
        assert len(bearbeiter.anfragen) == 1
        assert anzeige.zustaende[-1] == "idle"
        await dialog.stoppen()

    _lauf(ablauf())


def test_swr_core_009_stopp_waehrend_arbeiten_loescht_zwischenmeldung():
    async def ablauf():
        tor = threading.Event()
        bearbeiter = ListenBearbeiter(["Spät."], tor=tor, tor_ab=0)
        dialog, anzeige, _, sprecher, *_ = _dialog("Frage", "Jarvis stopp", bearbeiter=bearbeiter)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ARBEITEN)
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.MUTE)  # Idle: erst „Jarvis weiter“ weckt wieder
        assert bearbeiter.abbrueche[0].abgebrochen
        tor.set()
        await asyncio.sleep(0.1)
        assert not any(a.startswith("sprich:") for a in sprecher.aufrufe)
        await dialog.stoppen()

    _lauf(ablauf())


@pytest.mark.parametrize("text", ["Stopp", "Wann muss ich stoppen?"])
def test_swr_core_009_stopp_allein_und_im_satz_gehen_an_das_modell(text):
    async def ablauf():
        dialog, _, bearbeiter, *_ = _dialog(text, bearbeiter=ListenBearbeiter(["Okay."]))
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: len(bearbeiter.anfragen) == 1)
        assert bearbeiter.anfragen == [Anfrage(text)]
        await dialog.stoppen()

    _lauf(ablauf())


@pytest.mark.parametrize("kurz", ["Stopp", "Halt", "Moment"])
def test_swr_core_009_kurze_aeusserung_nach_unterbrechung_ohne_modellaufruf(kurz):
    async def ablauf():
        bearbeiter = ListenBearbeiter(["Langer erster Satz.", "Zweiter Satz."], tor=threading.Event(), tor_ab=1)
        dialog, anzeige, _, sprecher, *_ = _dialog("Wie spät ist es?", kurz, bearbeiter=bearbeiter)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: "sprich:Langer erster Satz." in sprecher.aufrufe)
        dialog.ereignis(Ereignis("sprachbeginn", 1.0))  # User spricht dazwischen: Ausgabe wird unterbrochen
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN and not dialog._offen)
        await asyncio.sleep(0.05)
        assert len(bearbeiter.anfragen) == 1  # kein zweiter Modellaufruf
        bearbeiter.tor.set()
        await dialog.stoppen()

    _lauf(ablauf())


def test_swr_core_009_nach_jarvis_stopp_wird_auch_moment_geschluckt():
    async def ablauf():
        bearbeiter = ListenBearbeiter(["Satz eins.", "Satz zwei."], tor=threading.Event(), tor_ab=1)
        dialog, _, _, sprecher, *_ = _dialog("Frage", "Jarvis stopp", "Moment", bearbeiter=bearbeiter)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: "sprich:Satz eins." in sprecher.aufrufe)
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.MUTE)  # Idle: erst „Jarvis weiter“ weckt wieder
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.MUTE and not dialog._offen)
        await asyncio.sleep(0.05)
        assert len(bearbeiter.anfragen) == 1
        bearbeiter.tor.set()
        await dialog.stoppen()

    _lauf(ablauf())


def test_swr_core_008_mute_ignoriert_aeusserungen_und_weiter_hebt_ihn_auf():
    async def ablauf():
        vosk = FakeErkenner(*(["Wie spät ist es"] * 10 + ["Jarvis weiter"]))
        dialog, anzeige, bearbeiter, _, _, _, erkenner = _dialog("Mute", weiter_erkenner=vosk)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.MUTE)
        assert anzeige.zustaende[-1] == "mute"
        for _ in range(10):
            dialog.aeusserung(_aeusserung(im_mute=True))
        await _warte_bis(lambda: vosk.aufrufe == 10)
        await asyncio.sleep(0.05)
        assert dialog.zustand is Zustand.MUTE
        assert erkenner.aufrufe == 1 and bearbeiter.anfragen == []  # whisper nur für das Mute-Wort selbst
        dialog.aeusserung(_aeusserung(im_mute=True))
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)
        await dialog.stoppen()

    _lauf(ablauf())


def test_swr_core_008_logik_weiter_zaehlt_19_von_20_fake_texten_keine_aufnahmen():
    async def ablauf():
        texte = ["Jarvis weiter"] * 19 + ["Jarvis Wetter"]
        vosk = FakeErkenner(*texte)
        dialog, *_ = _dialog(weiter_erkenner=vosk)
        dialog.bereit()
        erkannt = 0
        for _ in texte:
            dialog.mute()
            dialog.aeusserung(_aeusserung(im_mute=True))
            await _warte_bis(lambda: not dialog._aufgaben or all(a.done() for a in dialog._aufgaben))
            erkannt += dialog.zustand is Zustand.ZUHOEREN
        assert erkannt >= 19
        await dialog.stoppen()

    _lauf(ablauf())


@pytest.mark.zeit
def test_swr_core_007_befehle_ohne_modellaufruf_und_unter_einer_halben_sekunde():
    async def ablauf():
        dialog, anzeige, bearbeiter, sprecher, modus, befehle, _ = _dialog(
            "Lauter", "Leiser", "Debug an", "Hilfe", "Anzeige schließen", "Kürzer")
        dialog.bereit()
        for erwartet in (1, 2, 3, 4, 5, 6):
            n = len(anzeige.nachrichten)
            t0 = time.monotonic()
            dialog.aeusserung(_aeusserung())
            await _warte_bis(lambda e=erwartet: dialog._erkenner.aufrufe == e and dialog.zustand is Zustand.ZUHOEREN
                             and not dialog._offen)
            assert time.monotonic() - t0 < 0.5
            assert len(anzeige.nachrichten) > n - 1
        assert bearbeiter.anfragen == []
        assert {"lauter", "leiser"} <= set(sprecher.aufrufe)
        assert befehle.debug is True
        typen = [n["typ"] for n in anzeige.nachrichten]
        assert "fenster_oeffnen" in typen
        await dialog.stoppen()

    _lauf(ablauf())


def test_swr_core_010_wiederholen_im_dialog_ohne_modell():
    async def ablauf():
        bearbeiter = ListenBearbeiter(["Es ist zwölf Uhr."])
        dialog, _, _, sprecher, *_ = _dialog("Wie spät ist es?", "Wiederholen", bearbeiter=bearbeiter)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(
            lambda: dialog.zustand is Zustand.ZUHOEREN and sprecher.aufrufe == ["sprich:Es ist zwölf Uhr."])
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: sprecher.aufrufe.count("sprich:Es ist zwölf Uhr.") == 2
                         and dialog.zustand is Zustand.ZUHOEREN)
        assert len(bearbeiter.anfragen) == 1
        await dialog.stoppen()

    _lauf(ablauf())


def test_swr_core_011_schrittbefehle_im_dialog_ohne_modell():
    async def ablauf():
        dialog, anzeige, bearbeiter, sprecher, modus, *_ = _dialog("weiter", "Schritt 4", "zurück", "nochmal", "fertig")
        modus.verarbeite(antwort("Wir richten cron ein. Schritt 1: tu 1.", "schritte", schritte=FUENF))
        dialog.bereit()
        erwartet = [("Schritt 2: tu 2.", 2), ("Schritt 4: tu 4.", 4), ("Schritt 3: tu 3.", 3), ("Schritt 3: tu 3.", 3)]
        for i, (text, nr) in enumerate(erwartet, 1):
            dialog.aeusserung(_aeusserung())
            await _warte_bis(
                lambda t=text: sprecher.aufrufe[-1:] == [f"sprich:{t}"] and dialog.zustand is Zustand.ZUHOEREN)
            assert modus.schritt == nr
            assert [n for n in anzeige.nachrichten if n["typ"] == "modus"][-1]["schritt"] == nr
            assert dialog._erkenner.aufrufe == i
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: modus.modus == "kurz")
        assert bearbeiter.anfragen == []
        await dialog.stoppen()

    _lauf(ablauf())


def test_befehl_waehrend_laufender_anfrage_laesst_diese_weiterlaufen():
    async def ablauf():
        tor = threading.Event()
        bearbeiter = ListenBearbeiter(["Die Antwort."], tor=tor, tor_ab=0)
        dialog, anzeige, _, sprecher, *_ = _dialog("Frage", "Lauter", bearbeiter=bearbeiter)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ARBEITEN)
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: "lauter" in sprecher.aufrufe and dialog.zustand is Zustand.ARBEITEN)
        assert not bearbeiter.abbrueche[0].abgebrochen
        tor.set()
        await _warte_bis(lambda: "sprich:Die Antwort." in sprecher.aufrufe)
        await dialog.stoppen()

    _lauf(ablauf())


@pytest.mark.parametrize("text, name", [
    ("Davis Stop", "stopp"), ("Javis Stopp.", "stopp"), ("Jarvis, stop!", "stopp"),
    ("Charvis weiter", "weiter"), ("Davis mute", "mute"),
])
def test_hoerfehler_beim_rufnamen_werden_geglaettet(text, name):
    assert _name(_satz()[0], text) == (name, None)


@pytest.mark.parametrize("text", ["Salut Stock?", "Wann stopp", "Haus stopp", "Stop"])
def test_andere_aeusserungen_bleiben_kein_befehl(text):
    assert _name(_satz()[0], text) is None


def test_debug_schaltet_sich_nach_24_stunden_selbst_ab():
    """TASK-075 / Audit M-1: Debug an gilt höchstens 24 h; „Debug aus“ räumt den Zeitgeber ab."""
    from datetime import timedelta

    from tests.hilfen import SimulierteUhr
    from tests.test_dialog import START

    uhr = SimulierteUhr(START)
    nachrichten: list[dict] = []
    satz = Befehlssatz(KONF.befehle, Antwortmodus(KONF.antwort), FakeSprecher(), nachrichten.append, uhr)
    satz.fuehre_aus(satz.erkenne("Debug an"), ())
    uhr.vorspulen(timedelta(hours=23, minutes=59))
    assert satz.debug is True
    uhr.vorspulen(timedelta(minutes=2))
    assert satz.debug is False and nachrichten[-1] == {"typ": "debug", "an": False}
    satz.fuehre_aus(satz.erkenne("Debug an"), ())
    satz.fuehre_aus(satz.erkenne("Debug aus"), ())
    anzahl = len(nachrichten)
    uhr.vorspulen(timedelta(days=2))
    assert len(nachrichten) == anzahl  # kein zweites „aus“ nach manuellem Ausschalten
