"""TASK-023: Dialogsteuerung (ARCH-013, ARCH-009; SWR-VOICE-004, -006, -007, SWR-CORE-001).

Kein Mikrofon, kein echtes Modell: Audio kommt synthetisch über ``DateiQuelle`` in den echten Audioeingang,
das Modell ist das Fake-Modell mit Drehbuch, die Zeit für die Zwischenmeldung die simulierte Uhr. Die
Sprachausgabe läuft mit ``FakeSynthese`` und einer Senke, die in Echtzeit „abspielt“ (ohne Gerät).
Test mit echten Echo-Aufnahmen: ``test_swr_voice_004_echte_echo_aufnahmen`` (nur lokal, sonst übersprungen).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import threading
import time
from collections import deque
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest

from jarvis.config.schema import Vad
from jarvis.core.dialog import (
    ZWISCHENMELDUNG_TEXT,
    Anfrage,
    Dialog,
    Zustand,
)
from jarvis.core.ports import Aeusserung, Ausgabe
from jarvis.core.uhr import EchtzeitUhr
from jarvis.model.antwort import AntwortParser, Sprechtext
from jarvis.model.port import Abbruchsignal, ModellAnfrage, Prompt, TextTeil
from jarvis.voice.audio_in import Audioeingang, DateiQuelle, Ereignis, lies_wav
from jarvis.voice.tts import Sprachausgabe
from jarvis.voice.vad import EnergieVad, SileroVad
from tests.audio_synthetisch import RATE, rauschen, sprachersatz, stille
from tests.fakes import Antwort, FakeModell, FakeSenke, FakeSprecher, FakeSynthese
from tests.hilfen import SimulierteUhr

START = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
FRIST = 10.0


def _lauf(coro):
    return asyncio.run(asyncio.wait_for(coro, 30))


async def _warte_bis(bedingung, frist: float = FRIST) -> None:
    ende = time.monotonic() + frist
    while not bedingung():
        if time.monotonic() > ende:
            raise AssertionError("Bedingung nicht erreicht")
        await asyncio.sleep(0.002)


def _aeusserung(dauer_s: float = 0.5, *, im_mute: bool = False) -> Aeusserung:
    return Aeusserung(np.zeros(int(dauer_s * RATE), np.float32), im_mute)


def _an_dialog(dialog):
    """Wie ``app``: eine erkannte Audio-Äußerung geht als Kern-Äußerung an den Dialog."""
    return lambda u: dialog.melde_aeusserung(Aeusserung(u.audio, u.im_mute))


class FakeErkenner:
    def __init__(self, *texte: str) -> None:
        self.texte = deque(texte)
        self.aufrufe = 0

    def erkenne(self, audio: np.ndarray) -> str:
        self.aufrufe += 1
        return self.texte.popleft() if self.texte else ""


class Anzeige:
    """Nimmt Nachrichten wie ``AnzeigeServer.sende`` an."""

    def __init__(self) -> None:
        self.nachrichten: list[dict] = []

    def __call__(self, inhalt: dict) -> bool:
        self.nachrichten.append(inhalt)
        return True

    @property
    def zustaende(self) -> list[str]:
        return [n["zustand"] for n in self.nachrichten if n["typ"] == "zustand"]

    @property
    def zwischenmeldungen(self) -> list[bool]:
        return [n["an"] for n in self.nachrichten if n["typ"] == "zwischenmeldung"]


class ListenBearbeiter:
    """Orchestrator-Ersatz: je Anfrage eine Liste von Sätzen; ``tor`` hält die Bearbeitung vor Satz ``tor_ab`` an."""

    offline = False  # Port Bearbeiter (TASK-026)

    def __init__(self, *antworten: list[str], tor: threading.Event | None = None, tor_ab: int = 0) -> None:
        self.antworten = deque(antworten)
        self.anfragen: list[Anfrage] = []
        self.abbrueche: list[Abbruchsignal] = []
        self.tor, self.tor_ab = tor, tor_ab

    def bearbeite(self, anfrage: Anfrage, abbruch: Abbruchsignal):
        self.anfragen.append(anfrage)
        self.abbrueche.append(abbruch)
        saetze = self.antworten.popleft() if self.antworten else []
        for i, satz in enumerate(saetze):
            if self.tor is not None and i == self.tor_ab:
                self.tor.wait(FRIST)
            yield satz
        if self.tor is not None and len(saetze) <= self.tor_ab:
            self.tor.wait(FRIST)


class ModellBearbeiter:
    """Orchestrator-Ersatz über das Fake-Modell und den Antwort-Parser (ARCH-003): gibt Sprechtext-Stücke weiter."""

    offline = False  # Port Bearbeiter (TASK-026)

    def __init__(self, fake: FakeModell) -> None:
        self.fake = fake

    def bearbeite(self, anfrage: Anfrage, abbruch: Abbruchsignal):
        parser = AntwortParser()
        modell_anfrage = ModellAnfrage("fake", 100, Prompt("system", ()))
        for ereignis in self.fake.sende(modell_anfrage, abbruch):
            if isinstance(ereignis, TextTeil):
                for teil in parser.fuettere(ereignis.text):
                    if isinstance(teil, Sprechtext):
                        yield teil.text


def _dialog(erkenner=None, bearbeiter=None, sprecher=None, uhr=None, **kwargs):
    anzeige = Anzeige()
    dialog = Dialog(
        erkenner or FakeErkenner("Wie spät ist es?"),
        bearbeiter or ListenBearbeiter(["Es ist zwölf Uhr."]),
        sprecher or FakeSprecher(),
        anzeige,
        uhr or SimulierteUhr(START),
        **kwargs,
    )
    return dialog, anzeige


# ── Zustandsautomat (architecture.md §5.1) ──────────────────────────────────


def test_einfache_anfrage_durchlaeuft_alle_zustaende():
    async def ablauf():
        sprecher = FakeSprecher()
        bearbeiter = ListenBearbeiter(["Es ist zwölf Uhr.", "Schönen Tag."])
        dialog, anzeige = _dialog(bearbeiter=bearbeiter, sprecher=sprecher)
        assert dialog.zustand is Zustand.STARTET
        dialog.bereit()
        dialog.ereignis(Ereignis("sprachbeginn", 1.0))
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: anzeige.zustaende[-1] == "zuhoeren" and len(anzeige.zustaende) > 2)
        assert anzeige.zustaende == ["zuhoeren", "erkennen", "arbeiten", "sprechen", "zuhoeren"]
        assert sprecher.aufrufe == ["sprich:Es ist zwölf Uhr.", "sprich:Schönen Tag."]
        assert bearbeiter.anfragen == [Anfrage("Wie spät ist es?")]
        assert all(n["thema"] is None and n["offline"] is False for n in anzeige.nachrichten if n["typ"] == "zustand")
        await dialog.stoppen()

    _lauf(ablauf())


def test_vor_bereit_wird_nichts_verarbeitet():
    async def ablauf():
        erkenner = FakeErkenner("Hallo")
        dialog, anzeige = _dialog(erkenner=erkenner)
        dialog.ereignis(Ereignis("sprachbeginn", 0.1))
        dialog.aeusserung(_aeusserung())
        await asyncio.sleep(0.02)
        assert erkenner.aufrufe == 0 and anzeige.nachrichten == []
        assert dialog.zustand is Zustand.STARTET
        dialog.bereit()
        dialog.bereit()
        assert anzeige.zustaende == ["zuhoeren"]

    _lauf(ablauf())


def test_leerer_text_fuehrt_zurueck_zum_zuhoeren():
    async def ablauf():
        bearbeiter = ListenBearbeiter()
        dialog, anzeige = _dialog(erkenner=FakeErkenner("  "), bearbeiter=bearbeiter)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: anzeige.zustaende == ["zuhoeren", "erkennen", "zuhoeren"])
        assert bearbeiter.anfragen == []
        await dialog.stoppen()

    _lauf(ablauf())


def test_antwort_ohne_sprechtext_endet_im_zuhoeren():
    async def ablauf():
        sprecher = FakeSprecher()
        dialog, anzeige = _dialog(bearbeiter=ListenBearbeiter(["", "  "]), sprecher=sprecher)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: anzeige.zustaende[-1] == "zuhoeren" and "arbeiten" in anzeige.zustaende)
        assert sprecher.aufrufe == []
        assert anzeige.zustaende == ["zuhoeren", "erkennen", "arbeiten", "zuhoeren"]

    _lauf(ablauf())


class FehlerBearbeiter:
    offline = False  # Port Bearbeiter (TASK-026)

    def bearbeite(self, anfrage, abbruch):
        raise RuntimeError("Gateway kaputt")


def test_fehler_der_bearbeitung_endet_im_zuhoeren(caplog):
    async def ablauf():
        dialog, anzeige = _dialog(bearbeiter=FehlerBearbeiter())
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: anzeige.zustaende[-1] == "zuhoeren" and "arbeiten" in anzeige.zustaende)

    with caplog.at_level(logging.ERROR, logger="jarvis.dialog"):
        _lauf(ablauf())
    assert "RuntimeError" in caplog.text and "kaputt" not in caplog.text


class KaputterSprecher(FakeSprecher):
    def sprich(self, text: str) -> Ausgabe:
        super().sprich(text)
        raise OSError("Gerät weg")


def test_fehler_der_sprachausgabe_endet_im_zuhoeren(caplog):
    async def ablauf():
        sprecher = KaputterSprecher()
        dialog, anzeige = _dialog(bearbeiter=ListenBearbeiter(["Eins.", "Zwei."]), sprecher=sprecher)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: anzeige.zustaende[-1] == "zuhoeren" and "sprechen" in anzeige.zustaende)
        await dialog.stoppen()
        assert sprecher.aufrufe[0] == "sprich:Eins."
        assert "sprich:Zwei." not in sprecher.aufrufe

    with caplog.at_level(logging.ERROR, logger="jarvis.dialog"):
        _lauf(ablauf())
    assert "OSError" in caplog.text


def test_meldungen_aus_threads():
    async def ablauf():
        sprecher = FakeSprecher()
        dialog, anzeige = _dialog(sprecher=sprecher)
        dialog.bereit()

        def audio_thread():
            dialog.melde_ereignis(Ereignis("sprachbeginn", 0.0))
            dialog.melde_ereignis(Ereignis("pausenbeginn", 0.3))
            dialog.melde_ereignis(Ereignis("sprachende", 0.6))
            dialog.melde_aeusserung(_aeusserung())

        threading.Thread(target=audio_thread).start()
        await _warte_bis(lambda: sprecher.aufrufe == ["sprich:Es ist zwölf Uhr."])
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)

    _lauf(ablauf())


def test_meldung_vor_bereit_ist_ein_fehler():
    dialog, _ = _dialog()
    with pytest.raises(RuntimeError, match="bereit"):
        dialog.melde_ereignis(Ereignis("sprachbeginn", 0.0))


class TorErkenner:
    """Erkenner, dessen Ergebnisse einzeln über ein Tor freigegeben werden (Reihenfolge der Aufrufe)."""

    def __init__(self, *ergebnisse: tuple[str, threading.Event | None]) -> None:
        self.ergebnisse = deque(ergebnisse)
        self.sperre = threading.Lock()
        self.aufrufe = 0

    def erkenne(self, audio: np.ndarray) -> str:
        with self.sperre:
            self.aufrufe += 1
            text, tor = self.ergebnisse.popleft()
        if tor is not None:
            tor.wait(FRIST)
        return text


def test_leerer_text_wartet_auf_die_noch_laufende_erkennung():
    async def ablauf():
        tor = threading.Event()
        bearbeiter = ListenBearbeiter(["Ja."])
        dialog, anzeige = _dialog(erkenner=TorErkenner(("", None), ("Frage", tor)), bearbeiter=bearbeiter)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        dialog.aeusserung(_aeusserung())
        await asyncio.sleep(0.05)
        assert dialog.zustand is Zustand.ERKENNEN  # erste leer, zweite noch in der Erkennung
        tor.set()
        await _warte_bis(lambda: bearbeiter.anfragen == [Anfrage("Frage")])
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)

    _lauf(ablauf())


def test_ergebnis_der_erkennung_nach_mute_wird_verworfen():
    async def ablauf():
        tor = threading.Event()
        bearbeiter = ListenBearbeiter()
        dialog, _ = _dialog(erkenner=TorErkenner(("Frage", tor)), bearbeiter=bearbeiter)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        dialog.mute()
        tor.set()
        await dialog.stoppen()
        assert bearbeiter.anfragen == [] and dialog.zustand is Zustand.MUTE

    _lauf(ablauf())


def test_antwort_fertig_waehrend_neuer_erkennung_laesst_deren_zeitgeber_laufen():
    async def ablauf():
        uhr = SimulierteUhr(START)
        tor_modell, tor_erkenner = threading.Event(), threading.Event()
        bearbeiter = ListenBearbeiter([], tor=tor_modell)
        erkenner = TorErkenner(("Frage", None), ("", tor_erkenner))
        dialog, anzeige = _dialog(erkenner=erkenner, bearbeiter=bearbeiter, uhr=uhr)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ARBEITEN)
        dialog.aeusserung(_aeusserung())  # neue Äußerung, Erkennung hängt
        tor_modell.set()  # Antwort ohne Sprechtext ist fertig, während erkannt wird
        await asyncio.sleep(0.05)
        assert dialog.zustand is Zustand.ERKENNEN
        uhr.vorspulen(3.0)
        await _warte_bis(lambda: anzeige.zwischenmeldungen == [True])
        tor_erkenner.set()
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)
        assert anzeige.zwischenmeldungen == [True, False]

    _lauf(ablauf())


# ── Unterbrechen (SWR-VOICE-004, architecture.md §4.3) ───────────────────────


class EchtzeitSenke(FakeSenke):
    """Spielt in Echtzeit „ab“ (wartet je Block seine Dauer) und merkt sich, wann geleert wurde."""

    def __init__(self) -> None:
        super().__init__()
        self.erster_block = threading.Event()
        self.geleert_um: float | None = None

    def schreibe(self, block: np.ndarray) -> None:
        super().schreibe(block)
        self.erster_block.set()
        time.sleep(len(block) / (self.rate or 22050))

    def leere(self) -> None:
        super().leere()
        self.geleert_um = time.monotonic()


def _sprachausgabe(sekunden_je_satz: float = 2.0) -> tuple[Sprachausgabe, EchtzeitSenke]:
    senke = EchtzeitSenke()
    synthese = FakeSynthese(rate=22050, samples_je_satz=int(22050 * sekunden_je_satz))
    return Sprachausgabe(synthese, senke), senke


async def _sprechender_dialog(erkenner, bearbeiter=None, **kwargs):
    sprachausgabe, senke = _sprachausgabe()
    bearbeiter = bearbeiter or ListenBearbeiter(["Erster Satz.", "Zweiter Satz.", "Dritter Satz."])
    dialog, anzeige = _dialog(erkenner=erkenner, bearbeiter=bearbeiter, sprecher=sprachausgabe, **kwargs)
    dialog.bereit()
    dialog.aeusserung(_aeusserung())
    await _warte_bis(lambda: senke.erster_block.is_set())
    assert dialog.zustand is Zustand.SPRECHEN
    return dialog, anzeige, senke, sprachausgabe, bearbeiter


VORLAUF_S = (0.3, 0.45, 0.6, 0.75, 0.9, 1.05, 1.2, 1.35, 1.5, 1.65)


@pytest.mark.parametrize("lauf", range(10))
def test_swr_voice_004_sprechen_stoppt_ausgabe_hoechstens_0_5_s_nach_sprachbeginn(lauf):
    """10 Läufe: Aufnahme (Echo-Rest + Sprache des Users) über Audioeingang/VAD während der Ausgabe.

    Messung = (Sprachbeginn-Ereignis − tatsächlicher Sprachbeginn in der Aufnahme) + (Ereignis → Senke geleert).
    """

    async def ablauf():
        dialog, anzeige, senke, sprachausgabe, _ = await _sprechender_dialog(FakeErkenner("Erzähl was.", ""))
        vorlauf = VORLAUF_S[lauf]
        aufnahme = np.concatenate([rauschen(vorlauf, -55.0, saat=lauf), sprachersatz(6 + lauf % 3), stille(0.6)])
        gemeldet: list[tuple[Ereignis, float]] = []

        def bei_ereignis(e: Ereignis) -> None:
            gemeldet.append((e, time.monotonic()))
            dialog.melde_ereignis(e)

        eingang = Audioeingang(DateiQuelle(aufnahme), EnergieVad(), Vad(nachlauf_s=0.3, block_s=0.032),
                               _an_dialog(dialog), bei_ereignis=bei_ereignis, einschwingzeit_s=0.0)
        thread = eingang.starten()
        await _warte_bis(lambda: senke.geleert_um is not None)
        await asyncio.to_thread(thread.join, FRIST)
        beginn, gemeldet_um = next((e, t) for e, t in gemeldet if e.art == "sprachbeginn")
        latenz = (beginn.zeit_s - vorlauf) + (senke.geleert_um - gemeldet_um)
        assert -0.032 <= beginn.zeit_s - vorlauf <= 0.1  # Ereigniszeit = Beginn des 32-ms-Blocks
        assert latenz <= 0.5, f"Ausgabe stoppte erst nach {latenz:.3f} s"
        await _warte_bis(lambda: anzeige.zustaende[-1] == "zuhoeren" and "erkennen" in anzeige.zustaende)
        await asyncio.sleep(0.1)
        assert sprachausgabe.synthese.texte == ["Erster Satz."]  # Rest der Antwort wird nicht mehr gesprochen
        await dialog.stoppen()

    _lauf(ablauf())


_SPIKE = Path(os.path.expanduser("~")) / ".local" / "share" / "jarvis-dev" / "spike-003"
AUFNAHMEN = Path(os.getenv("JARVIS_AUFNAHMEN") or _SPIKE)
SILERO = Path(
    os.getenv("JARVIS_SILERO_VAD")
    or _SPIKE / "venv" / "lib" / "python3.12" / "site-packages" / "faster_whisper" / "assets" / "silero_vad_v6.onnx"
)


def _sprachanfang(audio: np.ndarray, block: int = 512, schwelle_dbfs: float = -30.0) -> float:
    """Erster Block über −30 dBFS (Grundrauschen der Aufnahmen ≈ −40 dBFS) als Sprachbeginn."""
    for start in range(0, len(audio) - block, block):
        rms = float(np.sqrt(np.mean(np.square(audio[start:start + block])))) + 1e-12
        if 20 * np.log10(rms) > schwelle_dbfs:
            return start / RATE
    raise AssertionError("keine Sprache in der Aufnahme")


@pytest.mark.langsam
def test_swr_voice_004_echte_echo_aufnahmen():
    """10 Echo-Test-Aufnahmen (Jarvis spricht, echo-bereinigt) mit je einer echten Äußerung des PO darin."""
    meta = AUFNAHMEN / "echo" / "meta-d14.json"
    for pfad in (meta, SILERO, AUFNAHMEN / "aufnahmen" / "s01.wav"):
        if not pfad.exists():
            pytest.skip(f"echte Aufnahme bzw. Silero-Modell fehlt: {pfad}")
    laeufe = json.loads(meta.read_text(encoding="utf-8"))["laeufe"]
    assert len(laeufe) == 10
    latenzen = []
    for nr, lauf in enumerate(laeufe, start=1):
        echo = lies_wav(AUFNAHMEN / "echo" / lauf["datei"])
        user = lies_wav(AUFNAHMEN / "aufnahmen" / f"s{nr:02d}.wav")
        einsatz_s = lauf["rede_start_s"] + 2.0 + 3.0
        a = int(einsatz_s * RATE)
        gemischt = echo.copy()
        n = min(len(user), len(gemischt) - a)
        gemischt[a:a + n] += user[:n]
        sprachbeginn_s = einsatz_s + _sprachanfang(user)

        async def ablauf(gemischt=gemischt, einsatz_s=einsatz_s, sprachbeginn_s=sprachbeginn_s):
            dialog, _, senke, _, _ = await _sprechender_dialog(FakeErkenner("Erzähl was.", ""))
            gemeldet: list[tuple[Ereignis, float]] = []

            def bei_ereignis(e: Ereignis) -> None:
                if e.zeit_s >= einsatz_s - 0.1:  # Echo-Auslösungen vorher prüft SWR-VOICE-003
                    gemeldet.append((e, time.monotonic()))
                    dialog.melde_ereignis(e)

            eingang = Audioeingang(DateiQuelle(gemischt), SileroVad(SILERO), Vad(nachlauf_s=0.3, block_s=0.032),
                                   lambda _a: None, bei_ereignis=bei_ereignis, einschwingzeit_s=2.0)
            thread = eingang.starten()
            await _warte_bis(lambda: senke.geleert_um is not None, frist=20)
            await asyncio.to_thread(thread.join, 20)
            beginn, gemeldet_um = next((e, t) for e, t in gemeldet if e.art == "sprachbeginn")
            await dialog.stoppen()
            return (beginn.zeit_s - sprachbeginn_s) + (senke.geleert_um - gemeldet_um)

        latenzen.append(_lauf(ablauf()))
    print("SWR-VOICE-004 Latenzen [s]:", [round(x, 3) for x in latenzen])
    assert all(x <= 0.5 for x in latenzen)


def test_unterbrechen_mit_leerem_text_laesst_ausgabe_gestoppt_und_anfrage_laufen():
    async def ablauf():
        tor = threading.Event()
        bearbeiter = ListenBearbeiter(["Erster Satz.", "Zweiter Satz."], tor=tor, tor_ab=1)
        dialog, anzeige, senke, _, _ = await _sprechender_dialog(FakeErkenner("Frage", ""), bearbeiter)
        dialog.ereignis(Ereignis("sprachbeginn", 5.0))
        assert dialog.zustand is Zustand.ZUHOEREN
        await _warte_bis(lambda: senke.geleert_um is not None)
        dialog.aeusserung(_aeusserung(0.2))  # Husten
        await _warte_bis(lambda: anzeige.zustaende[-1] == "zuhoeren" and anzeige.zustaende.count("zuhoeren") >= 3)
        assert not bearbeiter.abbrueche[0].abgebrochen
        assert len(bearbeiter.anfragen) == 1
        tor.set()
        await dialog.stoppen()

    _lauf(ablauf())


def test_unterbrechen_mit_text_bricht_anfrage_ab_und_stellt_neue():
    async def ablauf():
        tor = threading.Event()
        bearbeiter = ListenBearbeiter(["Erster Satz.", "Zweiter Satz."], ["Gern."], tor=tor, tor_ab=1)
        erkenner = FakeErkenner("Wie spät ist es?", "Und morgen?")
        dialog, _, _, sprachausgabe, _ = await _sprechender_dialog(erkenner, bearbeiter)
        dialog.ereignis(Ereignis("sprachbeginn", 5.0))
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: len(bearbeiter.anfragen) == 2)
        assert bearbeiter.anfragen[1] == Anfrage("Und morgen?", unterbrochen=True)
        assert bearbeiter.abbrueche[0].abgebrochen
        await _warte_bis(lambda: "Gern." in sprachausgabe.synthese.texte)
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)
        assert sprachausgabe.synthese.texte == ["Erster Satz.", "Gern."]
        tor.set()
        await dialog.stoppen()

    _lauf(ablauf())


def test_neue_aeusserung_waehrend_arbeiten_husten_bricht_nicht_ab():
    async def ablauf():
        tor = threading.Event()
        sprecher = FakeSprecher()
        bearbeiter = ListenBearbeiter(["Antwort."], tor=tor)
        dialog, anzeige = _dialog(erkenner=FakeErkenner("Frage eins", ""), bearbeiter=bearbeiter, sprecher=sprecher)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ARBEITEN)
        dialog.ereignis(Ereignis("sprachbeginn", 3.0))
        tor.set()  # Antwort kommt, während der User noch spricht: wird zurückgehalten
        await asyncio.sleep(0.05)
        assert sprecher.aufrufe == []
        dialog.ereignis(Ereignis("sprachende", 3.4))
        dialog.aeusserung(_aeusserung(0.2))
        await _warte_bis(lambda: sprecher.aufrufe == ["sprich:Antwort."])
        assert not bearbeiter.abbrueche[0].abgebrochen
        assert len(bearbeiter.anfragen) == 1
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)
        assert "erkennen" in anzeige.zustaende[2:]

    _lauf(ablauf())


def test_neue_aeusserung_waehrend_arbeiten_mit_text_fragt_mit_beiden_aeusserungen_neu():
    async def ablauf():
        tor = threading.Event()
        sprecher = FakeSprecher()
        bearbeiter = ListenBearbeiter(["Alt."], ["Neu."], tor=tor)
        erkenner = FakeErkenner("Wie wird das Wetter", "in Berlin?")
        dialog, _ = _dialog(erkenner=erkenner, bearbeiter=bearbeiter, sprecher=sprecher)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: len(bearbeiter.anfragen) == 1)
        dialog.ereignis(Ereignis("sprachbeginn", 3.0))
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: len(bearbeiter.anfragen) == 2)
        assert bearbeiter.abbrueche[0].abgebrochen
        assert bearbeiter.anfragen[1] == Anfrage("Wie wird das Wetter in Berlin?")
        tor.set()
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN and sprecher.aufrufe)
        assert sprecher.aufrufe == ["sprich:Neu."]

    _lauf(ablauf())


def test_sprachende_ohne_aeusserung_gibt_zurueckgehaltene_saetze_frei():
    async def ablauf():
        tor = threading.Event()
        sprecher = FakeSprecher()
        dialog, _ = _dialog(bearbeiter=ListenBearbeiter(["Antwort."], tor=tor), sprecher=sprecher)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ARBEITEN)
        dialog.ereignis(Ereignis("sprachbeginn", 3.0))
        tor.set()
        await asyncio.sleep(0.05)
        assert sprecher.aufrufe == []
        dialog.ereignis(Ereignis("sprachende", 3.1))  # zu kurz für eine Äußerung
        await _warte_bis(lambda: sprecher.aufrufe == ["sprich:Antwort."])

    _lauf(ablauf())


class TraegerSprecher(Sprachausgabe):
    """Wie ``Sprachausgabe``, aber der Aufruf beginnt verzögert – ``stopp`` kommt vor dem Start (TASK-056)."""

    def sprich(self, text: str) -> Ausgabe:
        time.sleep(0.08)
        return super().sprich(text)


def test_aeusserung_ohne_gemeldeten_sprachbeginn_unterbricht_ebenfalls():
    async def ablauf():
        dialog, anzeige, senke, sprachausgabe, _ = await _sprechender_dialog(FakeErkenner("Frage", ""))
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: senke.geleert_um is not None)
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)
        assert sprachausgabe.synthese.texte == ["Erster Satz."]
        await dialog.stoppen()

    _lauf(ablauf())


def test_stopp_vor_beginn_der_ausgabe_geht_nicht_verloren():
    async def ablauf():
        senke = EchtzeitSenke()
        sprecher = TraegerSprecher(FakeSynthese(rate=22050, samples_je_satz=22050 * 2), senke)
        dialog, _ = _dialog(bearbeiter=ListenBearbeiter(["Lange Antwort."]), sprecher=sprecher)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.SPRECHEN)
        dialog.ereignis(Ereignis("sprachbeginn", 1.0))  # bevor sprich() seinen Stopp-Merker zurücksetzt
        # Option A (TASK-056): sprich startet gar nicht oder wird geleert; feste Wartezeit, damit nichts vakuum besteht.
        await asyncio.sleep(0.6)
        assert len(senke.samples) < 22050 * 0.3
        await dialog.stoppen()

    _lauf(ablauf())


def test_stopp_nach_einreihen_und_vor_start_von_sprich_verhindert_die_ausgabe():
    """TASK-056 Kriterium 3 (Option A): Wartet der Sprechaufruf noch im Thread-Pool, wird sprich gar nicht gestartet;
    eine spätere, regulär eingereihte Ausgabe läuft normal (kein verwaistes Stopp)."""
    import threading
    from concurrent.futures import ThreadPoolExecutor

    frei = threading.Event()

    class HaltenderPool(ThreadPoolExecutor):
        """Hält nur den Sprechaufruf zurück (er bleibt eingereiht); die Erkennung läuft normal."""

        def submit(self, fn, /, *args, **kwargs):
            ziel = fn.args[0] if getattr(fn, "args", None) else fn
            if getattr(ziel, "__name__", "") != "_sprich_wenn_gueltig":
                return super().submit(fn, *args, **kwargs)

            def verzoegert():
                frei.wait(10)
                return fn(*args, **kwargs)

            return super().submit(verzoegert)

    async def ablauf():
        asyncio.get_running_loop().set_default_executor(HaltenderPool(max_workers=2))
        sprecher = FakeSprecher()
        dialog, _ = _dialog(bearbeiter=ListenBearbeiter(["Erste Antwort."]), sprecher=sprecher)
        try:
            dialog.bereit()
            dialog.aeusserung(_aeusserung())
            await _warte_bis(lambda: dialog._ausgabe is not None)
            dialog.ereignis(Ereignis("sprachbeginn", 1.0))  # Stopp zwischen Einreihen und Start
            frei.set()
            await asyncio.sleep(0.2)
            assert not [a for a in sprecher.aufrufe if a.startswith("sprich:")]
        finally:
            frei.set()
            await dialog.stoppen()

    _lauf(ablauf())


def test_spaetere_ausgabe_nach_verworfener_laeuft_normal():
    async def ablauf():
        sprecher = FakeSprecher()
        dialog, _ = _dialog(bearbeiter=ListenBearbeiter(["Zweite Antwort."]), sprecher=sprecher)
        dialog.bereit()
        dialog._ausgabe_verwerfen()  # verwaistes Stopp ohne laufende Ausgabe
        dialog._verworfen = False
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: "sprich:Zweite Antwort." in sprecher.aufrufe)
        await dialog.stoppen()

    _lauf(ablauf())


def test_nachfassen_stoppt_keine_folgeausgabe():
    """Kritiker TASK-023 F-03: Ist die gestoppte Ausgabe schon fertig, stoppt das verspätete Nachfassen nichts mehr
    (sonst träfe es eine direkt folgende neue Ausgabe)."""
    async def ablauf():
        sprecher = FakeSprecher()
        dialog, _ = _dialog(sprecher=sprecher)
        dialog.bereit()
        ausgabe = asyncio.get_running_loop().create_future()
        dialog._stoppe(ausgabe)
        assert sprecher.aufrufe.count("stopp") == 1
        ausgabe.set_result(None)
        await asyncio.sleep(0.2)
        assert sprecher.aufrufe.count("stopp") == 1
        await dialog.stoppen()

    _lauf(ablauf())


def test_stoppen_endet_auch_mit_fertiger_aufgabe_in_der_liste():
    """Hänger unter Last (ci/local mit Abdeckung): eine fertige Aufgabe blieb in ``_aufgaben`` stehen und
    ``stoppen`` drehte endlos. ``stoppen`` wartet nur auf offene Aufgaben."""
    async def ablauf():
        dialog, _ = _dialog()
        dialog.bereit()

        async def nichts():
            return None

        fertig = asyncio.ensure_future(nichts())
        await fertig
        dialog._aufgaben.add(fertig)  # so, als hätte der Rückruf zum Entfernen nicht gegriffen
        await asyncio.wait_for(dialog.stoppen(), 2)
        assert not dialog._aufgaben

    _lauf(ablauf())


# ── Zwischenmeldung (SWR-VOICE-007) ──────────────────────────────────────────

MODELL_TEXT = ['<sprechtext>Die Antwort ', 'ist zweiundvierzig.</sprechtext><anzeige>42</anzeige>',
               '<meta>{"modus":"kurz"}</meta>']


def _sekunden(punkte, name: str) -> float:
    return next((p.zeit - START).total_seconds() for p in punkte if p.punkt == name)


def test_swr_voice_007_zwischenmeldung_nach_3_s_nur_in_der_anzeige():
    async def ablauf():
        uhr = SimulierteUhr(START)
        fake = FakeModell([Antwort(MODELL_TEXT, verzoegerung_s=5.0)], uhr=uhr)
        sprecher = FakeSprecher()
        dialog, anzeige = _dialog(bearbeiter=ModellBearbeiter(fake), sprecher=sprecher, uhr=uhr)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN and sprecher.aufrufe)
        punkte = dialog.messpunkte
        abstand = _sekunden(punkte, "zwischenmeldung") - _sekunden(punkte, "satzende")
        assert 3.0 <= abstand <= 3.5
        assert anzeige.zwischenmeldungen == [True, False]
        an = next(n for n in anzeige.nachrichten if n["typ"] == "zwischenmeldung")
        assert an["text"] == ZWISCHENMELDUNG_TEXT == "Ich denke …"
        # keine Sprachausgabe der Meldung; sie verschwindet mit der Antwort (vor dem ersten gesprochenen Satz)
        assert sprecher.aufrufe == ["sprich:Die Antwort ", "sprich:ist zweiundvierzig."]
        aus = [i for i, n in enumerate(anzeige.nachrichten) if n["typ"] == "zwischenmeldung" and not n["an"]][0]
        sprechen = [i for i, n in enumerate(anzeige.nachrichten) if n.get("zustand") == "sprechen"][0]
        assert aus < sprechen
        assert dialog.zwischenmeldung is False

    _lauf(ablauf())


def test_keine_zwischenmeldung_bei_schneller_antwort():
    async def ablauf():
        uhr = SimulierteUhr(START)
        fake = FakeModell([Antwort(MODELL_TEXT, verzoegerung_s=2.9)], uhr=uhr)
        dialog, anzeige = _dialog(bearbeiter=ModellBearbeiter(fake), uhr=uhr)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN and "sprechen" in anzeige.zustaende)
        uhr.vorspulen(10)
        await asyncio.sleep(0.02)
        assert anzeige.zwischenmeldungen == []

    _lauf(ablauf())


def test_zwischenmeldung_verschwindet_auch_bei_antwort_ohne_sprechtext():
    async def ablauf():
        uhr = SimulierteUhr(START)
        tor = threading.Event()
        dialog, anzeige = _dialog(bearbeiter=ListenBearbeiter([], tor=tor), uhr=uhr)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ARBEITEN)
        uhr.vorspulen(3.0)
        await _warte_bis(lambda: anzeige.zwischenmeldungen == [True])
        assert dialog.zwischenmeldung is True
        tor.set()
        await _warte_bis(lambda: anzeige.zwischenmeldungen == [True, False])
        assert dialog.zustand is Zustand.ZUHOEREN

    _lauf(ablauf())


def test_verspaeteter_zeitgeber_zeigt_nichts_mehr_an():
    async def ablauf():
        uhr = SimulierteUhr(START)
        dialog, anzeige = _dialog(erkenner=FakeErkenner(""), uhr=uhr)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: anzeige.zustaende == ["zuhoeren", "erkennen", "zuhoeren"])
        uhr.vorspulen(5.0)  # Zeitgeber wurde abgebrochen
        await asyncio.sleep(0.02)
        dialog._zwischenmeldung_faellig(dialog._zeitgeber_nr - 1, uhr.jetzt())  # überholter Rückruf
        assert anzeige.zwischenmeldungen == []

    _lauf(ablauf())


def test_zwischenmeldung_mit_echtzeituhr():
    async def ablauf():
        tor = threading.Event()
        dialog, anzeige = _dialog(bearbeiter=ListenBearbeiter(["Ja."], tor=tor), uhr=EchtzeitUhr(),
                                  zwischenmeldung_s=0.05)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: anzeige.zwischenmeldungen == [True])
        tor.set()
        await _warte_bis(lambda: anzeige.zwischenmeldungen == [True, False])

    _lauf(ablauf())


# ── Mute (architecture.md §5.1) ──────────────────────────────────────────────


def test_mute_bricht_ausgabe_und_anfrage_ab_und_nur_jarvis_weiter_beendet_ihn():
    async def ablauf():
        erkenner = FakeErkenner("Frage", "darf nicht erkannt werden")
        weiter = FakeErkenner("Jarvis", "Jarvis weiter")
        tor = threading.Event()
        bearbeiter = ListenBearbeiter(["Erster Satz.", "Zweiter Satz."], tor=tor, tor_ab=1)
        dialog, anzeige, senke, _, _ = await _sprechender_dialog(erkenner, bearbeiter, weiter_erkenner=weiter)
        dialog.mute()
        assert dialog.zustand is Zustand.MUTE
        assert bearbeiter.abbrueche[0].abgebrochen
        await _warte_bis(lambda: senke.geleert_um is not None)
        dialog.ereignis(Ereignis("sprachbeginn", 9.0))
        dialog.aeusserung(_aeusserung(im_mute=True))
        await _warte_bis(lambda: weiter.aufrufe == 1)
        await asyncio.sleep(0.02)
        assert dialog.zustand is Zustand.MUTE
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)
        assert erkenner.aufrufe == 1  # whisper bekam im Mute nichts
        assert anzeige.zustaende[-2:] == ["mute", "zuhoeren"]
        tor.set()
        await dialog.stoppen()

    _lauf(ablauf())


def test_mute_ohne_weiter_erkenner_bleibt_stumm_und_weiter_von_aussen():
    async def ablauf():
        erkenner = FakeErkenner()
        dialog, anzeige = _dialog(erkenner=erkenner)
        dialog.bereit()
        dialog.mute()
        dialog.aeusserung(_aeusserung())
        await asyncio.sleep(0.02)
        assert dialog.zustand is Zustand.MUTE and erkenner.aufrufe == 0
        dialog.weiter()
        dialog.weiter()
        assert anzeige.zustaende == ["zuhoeren", "mute", "zuhoeren"]

    _lauf(ablauf())


def test_antwortsaetze_im_mute_werden_verworfen():
    async def ablauf():
        tor = threading.Event()
        sprecher = FakeSprecher()
        uhr = SimulierteUhr(START)
        dialog, anzeige = _dialog(bearbeiter=ListenBearbeiter(["Zu spät."], tor=tor), sprecher=sprecher, uhr=uhr)
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ARBEITEN)
        uhr.vorspulen(3.0)
        await _warte_bis(lambda: anzeige.zwischenmeldungen == [True])
        dialog.mute()
        assert anzeige.zwischenmeldungen == [True, False]
        tor.set()
        await dialog.stoppen()
        assert not [a for a in sprecher.aufrufe if a.startswith("sprich:")] and dialog.zustand is Zustand.MUTE

    _lauf(ablauf())


# ── SWR-VOICE-006: Instrumentierung der Kette ────────────────────────────────


def test_swr_voice_006_messpunkte_der_kette_im_protokoll(caplog):
    async def ablauf():
        dialog, _ = _dialog()
        dialog.bereit()
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN and dialog.messpunkte)
        await _warte_bis(lambda: any(p.punkt == "antwort_fertig" for p in dialog.messpunkte))
        return [p.punkt for p in dialog.messpunkte]

    with caplog.at_level(logging.INFO, logger="jarvis.dialog"):
        punkte = _lauf(ablauf())
    for punkt in ("satzende", "text", "erster_satz", "sprechbeginn", "antwort_fertig"):
        assert punkt in punkte
        assert f"Messpunkt {punkt}" in caplog.text
    assert punkte.index("satzende") < punkte.index("text") < punkte.index("erster_satz") < punkte.index(
        "sprechbeginn")
    assert "zwölf" not in caplog.text and "spät" not in caplog.text  # keine Inhalte im Protokoll


# ── SWR-CORE-001: Nachfragen statt raten (Regel für den Systemprompt) ────────


def test_swr_core_001_regel_nachfragen_statt_raten():
    """Geprüft wird der wirklich gesendete Systemtext (``systemtext()``), nicht eine Konstante."""
    from jarvis.core.prompt import systemtext

    text = systemtext(3)
    assert "mehrdeutig" in text and "nachfragen statt raten" in text
    assert "Sprechtext ist dann die Rückfrage" in text and "rueckfrage ist true" in text


def test_weiter_im_mute_wird_auch_bei_hoerfehler_im_rufnamen_erkannt():
    async def ablauf():
        weiter = FakeErkenner("Javis weiter")
        dialog, _, _, _, _ = await _sprechender_dialog(
            FakeErkenner("x"), ListenBearbeiter(["A."]), weiter_erkenner=weiter)
        dialog.mute()
        dialog.aeusserung(_aeusserung(im_mute=True))
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)
        await dialog.stoppen()

    _lauf(ablauf())


def test_stopp_versetzt_in_idle_bis_jarvis_weiter():
    async def ablauf():
        weiter = FakeErkenner("Jarvis weiter")
        dialog, anzeige = _dialog(weiter_erkenner=weiter)
        dialog.bereit()
        dialog._stopp()
        assert anzeige.zustaende[-1] == "idle" and dialog.zustand is Zustand.MUTE
        dialog.aeusserung(_aeusserung(im_mute=True))
        await _warte_bis(lambda: dialog.zustand is Zustand.ZUHOEREN)
        assert anzeige.zustaende[-1] == "zuhoeren"
        await dialog.stoppen()

    _lauf(ablauf())
