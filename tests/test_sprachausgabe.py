"""TASK-022 / ARCH-012: Sprachausgabe – Port ``Sprecher`` mit Fake-Synthese und Fake-Senke (kein Lautsprecher)."""

from __future__ import annotations

import threading
import time
import types

import numpy as np
import pytest

from jarvis.config import lade
from jarvis.core.ports import Sprecher
from jarvis.voice.audio_aus import LautsprecherSenke
from jarvis.voice.tts import (
    BLOCK_S,
    STILLE_SCHWELLE,
    Sprachausgabe,
    aus_konfiguration,
)
from jarvis.voice.tts_piper import PiperSynthese, StimmeFehlt, stimmen_verzeichnis
from tests.fakes import FakeSenke, FakeSprecher, FakeSynthese

RATE = 1000  # kleine Rate: 1 Block = 50 Samples


def _ausgabe(**kw) -> tuple[Sprachausgabe, FakeSynthese, FakeSenke]:
    synthese = FakeSynthese(rate=RATE, samples_je_satz=kw.pop("samples_je_satz", 300),
                            vorlauf_stille=kw.pop("vorlauf_stille", 0))
    senke = kw.pop("senke", None) or FakeSenke()
    return Sprachausgabe(synthese, senke, **kw), synthese, senke


def test_sprich_gibt_alle_saetze_mit_lautstaerke_aus():
    sprecher, synthese, senke = _ausgabe(lautstaerke=0.5)
    ergebnis = sprecher.sprich("Erster Satz. Zweiter Satz!")
    assert synthese.texte == ["Erster Satz. Zweiter Satz!"]
    assert ergebnis.saetze == 2 and not ergebnis.abgebrochen
    assert ergebnis.samples == 600 == senke.samples.size
    assert senke.rate == RATE and senke.beendet
    np.testing.assert_allclose(np.abs(senke.samples), 0.5 * FakeSynthese.AMPLITUDE, rtol=1e-6)


def test_bloecke_sind_hoechstens_100_ms():
    sprecher, _, senke = _ausgabe()
    sprecher.sprich("Ein Satz.")
    assert senke.bloecke and max(len(b) for b in senke.bloecke) <= int(RATE * 0.1)
    assert BLOCK_S <= 0.1


def test_anfangsstille_des_ersten_satzes_wird_abgeschnitten():
    sprecher, _, senke = _ausgabe(vorlauf_stille=210, samples_je_satz=300)
    ergebnis = sprecher.sprich("Eins. Zwei.")
    # erster Satz ohne 210 Samples Stille, zweiter Satz unverändert (Pause zwischen Sätzen bleibt)
    assert ergebnis.samples == 300 + (300 + 210)
    assert abs(senke.samples[0]) > STILLE_SCHWELLE


def test_nur_stille_wird_nicht_ausgegeben():
    sprecher, _, senke = _ausgabe(vorlauf_stille=100, samples_je_satz=0)
    ergebnis = sprecher.sprich("Still.")
    assert ergebnis.samples == 0 and senke.samples.size == 0


def test_leerer_text_spricht_nichts():
    sprecher, synthese, senke = _ausgabe()
    ergebnis = sprecher.sprich("   ")
    assert ergebnis.saetze == 0 and synthese.texte == [] and senke.rate is None


class _StoppNachBloecken(FakeSenke):
    def __init__(self, n: int) -> None:
        super().__init__()
        self.n = n
        self.sprecher: Sprachausgabe | None = None

    def schreibe(self, block):
        super().schreibe(block)
        if len(self.bloecke) == self.n:
            self.sprecher.stopp()


def test_stopp_mitten_im_satz_leert_den_puffer():
    senke = _StoppNachBloecken(2)
    sprecher, _, _ = _ausgabe(senke=senke, samples_je_satz=1000)
    senke.sprecher = sprecher
    ergebnis = sprecher.sprich("Ein langer Satz. Noch einer.")
    assert ergebnis.abgebrochen and ergebnis.saetze == 1
    assert senke.samples.size == 2 * int(RATE * BLOCK_S) < 1000
    assert senke.geleert and not senke.beendet


class _LangsameSenke(FakeSenke):
    """Schreiben blockiert wie ein echtes Gerät für die Dauer des Blocks."""

    def schreibe(self, block):
        super().schreibe(block)
        time.sleep(len(block) / self.rate)


@pytest.mark.zeit
@pytest.mark.zeit
def test_stopp_aus_anderem_thread_wirkt_in_100_ms():
    senke = _LangsameSenke()
    sprecher, _, _ = _ausgabe(senke=senke, samples_je_satz=5000)  # 5 s je Satz
    ergebnisse = []
    t = threading.Thread(target=lambda: ergebnisse.append(sprecher.sprich("Lang. Länger.")))
    t.start()
    time.sleep(0.2)
    beginn = time.perf_counter()
    sprecher.stopp()
    t.join(timeout=2)
    dauer = time.perf_counter() - beginn
    assert not t.is_alive() and ergebnisse[0].abgebrochen
    assert dauer <= 0.1
    assert senke.geleert


class _StoppInSynthese(FakeSynthese):
    def __init__(self) -> None:
        super().__init__(rate=RATE, samples_je_satz=100)
        self.sprecher: Sprachausgabe | None = None

    def saetze(self, text):
        for i, satz in enumerate(super().saetze(text)):
            if i == 1:
                self.sprecher.stopp()
            yield satz


def test_stopp_waehrend_der_synthese_bricht_vor_dem_naechsten_satz_ab():
    synthese = _StoppInSynthese()
    senke = FakeSenke()
    sprecher = Sprachausgabe(synthese, senke)
    synthese.sprecher = sprecher
    ergebnis = sprecher.sprich("A. B. C.")
    assert ergebnis.abgebrochen and ergebnis.saetze == 1 and senke.samples.size == 100


def test_stopp_gilt_nur_fuer_die_laufende_ausgabe():
    sprecher, _, senke = _ausgabe()
    sprecher.stopp()  # nichts läuft
    assert not sprecher.sprich("Danach.").abgebrochen and senke.samples.size == 300


def test_lauter_leiser_in_zehntelschritten_begrenzt():
    sprecher, _, _ = _ausgabe(lautstaerke=0.8)
    assert sprecher.lauter() == pytest.approx(0.9)
    assert sprecher.lauter() == pytest.approx(1.0)
    assert sprecher.lauter() == pytest.approx(1.0)
    for _ in range(12):
        sprecher.leiser()
    assert sprecher.lautstaerke == pytest.approx(0.0)


def test_lautstaerke_ausserhalb_bereich_wird_abgelehnt():
    with pytest.raises(ValueError):
        _ausgabe(lautstaerke=1.5)


def test_wiederholen_spricht_den_letzten_text_erneut():
    sprecher, synthese, _ = _ausgabe()
    assert sprecher.wiederholen() is None
    sprecher.sprich("Merk dir das.")
    ergebnis = sprecher.wiederholen()
    assert synthese.texte == ["Merk dir das.", "Merk dir das."] and ergebnis.saetze == 1


def test_pegel_je_block_fuer_den_puls_der_anzeige():
    pegel: list[float] = []
    sprecher, _, senke = _ausgabe(lautstaerke=1.0, bei_pegel=pegel.append)
    sprecher.sprich("Eins.")
    assert len(pegel) == len(senke.bloecke) + 1  # je Block ein Pegel, am Ende 0 (TASK-056)
    assert pegel[-1] == 0.0
    assert all(0.0 <= p <= 1.0 for p in pegel)
    assert pegel[0] == pytest.approx(FakeSynthese.AMPLITUDE, rel=1e-5)  # RMS einer Rechteckwelle
    assert sprecher.pegel == 0.0  # nach dem Ende zurück auf 0


def test_sprachausgabe_erfuellt_den_port():
    sprecher, _, _ = _ausgabe()
    assert isinstance(sprecher, Sprecher)
    assert isinstance(FakeSprecher(), Sprecher)


def test_fake_sprecher_zeichnet_auf():
    fake = FakeSprecher()
    assert fake.wiederholen() is None
    assert fake.sprich("Hallo.").saetze == 1
    fake.stopp()
    fake.lauter()
    fake.leiser()
    fake.wiederholen()
    assert fake.aufrufe == ["sprich:Hallo.", "stopp", "lauter", "leiser", "sprich:Hallo."]


def test_aus_konfiguration_nutzt_stimme_lautstaerke_und_senke():
    konf = lade()
    erzeugt: dict = {}

    def fabrik(stimme, verzeichnis):
        erzeugt.update(stimme=stimme, verzeichnis=verzeichnis)
        return FakeSynthese(rate=RATE)

    sprecher = aus_konfiguration(konf, synthese_fabrik=fabrik, senke=FakeSenke())
    assert erzeugt["stimme"] == "de_DE-thorsten-medium" == konf.audio.stimme
    assert erzeugt["verzeichnis"] == stimmen_verzeichnis()
    assert sprecher.lautstaerke == konf.audio.lautstaerke


def test_aus_konfiguration_ohne_senke_nutzt_konfiguriertes_geraet(tmp_path):
    konf = lade()
    sprecher = aus_konfiguration(konf, verzeichnis=tmp_path, synthese_fabrik=lambda s, v: FakeSynthese(rate=RATE))
    assert isinstance(sprecher.senke, LautsprecherSenke) and sprecher.senke.geraet == konf.audio.senke


# ── Lautsprecher-Senke mit nachgebautem sounddevice (Gerät wird nie geöffnet) ─────────────────────────────────
class _Strom:
    def __init__(self, **kw):
        self.kw, self.ereignisse, self.daten = kw, [], []

    def start(self):
        self.ereignisse.append("start")

    def write(self, daten):
        self.daten.append(daten.copy())

    def abort(self):
        self.ereignisse.append("abort")

    def stop(self):
        self.ereignisse.append("stop")

    def close(self):
        self.ereignisse.append("close")


def _sd():
    modul = types.SimpleNamespace(stroeme=[])

    def output_stream(**kw):
        modul.stroeme.append(_Strom(**kw))
        return modul.stroeme[-1]

    modul.OutputStream = output_stream
    return modul


def test_lautsprecher_senke_schreibt_mono_float32_und_beendet():
    sd = _sd()
    senke = LautsprecherSenke("echo-cancel-sink", modul=sd)
    senke.starte(22050)
    senke.schreibe(np.zeros(100, dtype=np.float32))
    senke.ende()
    strom = sd.stroeme[0]
    assert strom.kw["samplerate"] == 22050 and strom.kw["channels"] == 1 and strom.kw["dtype"] == "float32"
    assert strom.kw["device"] == "echo-cancel-sink" and strom.kw["latency"] == "low"
    assert strom.daten[0].shape == (100, 1)
    assert strom.ereignisse == ["start", "stop", "close"]


def test_lautsprecher_senke_leeren_bricht_sofort_ab():
    sd = _sd()
    senke = LautsprecherSenke(None, modul=sd)
    senke.starte(16000)
    senke.leere()
    senke.leere()  # zweimal ohne Fehler
    senke.ende()
    assert sd.stroeme[0].ereignisse == ["start", "abort", "close"]


def test_lautsprecher_senke_laedt_sounddevice_erst_beim_start(monkeypatch):
    import sys

    sd = _sd()
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    senke = LautsprecherSenke(None)
    senke.starte(8000)
    assert len(sd.stroeme) == 1


# ── Piper-Adapter ohne Modell ─────────────────────────────────────────────────────────────────────────────────
def test_stimmen_verzeichnis_liegt_im_datenverzeichnis(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert stimmen_verzeichnis() == tmp_path / "jarvis" / "modelle" / "piper"


def test_fehlende_stimme_wird_gemeldet_und_nicht_geladen(tmp_path):
    with pytest.raises(StimmeFehlt, match="de_DE-thorsten-medium"):
        PiperSynthese("de_DE-thorsten-medium", tmp_path)


@pytest.mark.parametrize("name", ["../x", "a/b", "", "x.onnx/.."])
def test_stimmenname_darf_keinen_pfad_enthalten(tmp_path, name):
    with pytest.raises(ValueError):
        PiperSynthese(name, tmp_path)


# ── TASK-065: Ausgabe ab dem ersten Block, Synthese des Rests läuft währenddessen weiter ──────────────────────
class _ZweiSaetze:
    """Synthese mit zwei Stücken; das zweite wird erst fertig, wenn der erste Block schon bei der Senke ist."""

    rate = RATE
    stimme = "t"

    def __init__(self, erster_block: threading.Event, zweites_gestartet: threading.Event) -> None:
        self.erster_block, self.zweites_gestartet = erster_block, zweites_gestartet
        self.zweites_nach_erstem_block: bool | None = None

    def saetze(self, text):
        yield np.full(200, 0.5, dtype=np.float32)
        self.zweites_gestartet.set()
        self.zweites_nach_erstem_block = self.erster_block.wait(2.0)
        yield np.full(200, 0.5, dtype=np.float32)


class _WartendeSenke(FakeSenke):
    """Wie ein Lautsprecher: ``schreibe`` blockiert, solange der Puffer voll ist (hier: bis das 2. Stück läuft)."""

    def __init__(self, erster_block: threading.Event, zweites_gestartet: threading.Event) -> None:
        super().__init__()
        self.erster_block, self.zweites_gestartet = erster_block, zweites_gestartet
        self.synthese_lief_waehrend_ausgabe: bool | None = None

    def schreibe(self, block):
        if not self.bloecke:
            self.erster_block.set()
            self.synthese_lief_waehrend_ausgabe = self.zweites_gestartet.wait(2.0)
        super().schreibe(block)


def test_ausgabe_beginnt_mit_dem_ersten_block_und_synthese_laeuft_parallel():
    erster, zweites = threading.Event(), threading.Event()
    synthese, senke = _ZweiSaetze(erster, zweites), _WartendeSenke(erster, zweites)
    ergebnis = Sprachausgabe(synthese, senke, vorsynthese=True).sprich("Eins. Zwei.")
    assert synthese.zweites_nach_erstem_block is True      # Stück 2 wartete nicht auf Stück 1 ganz zu Ende
    assert senke.synthese_lief_waehrend_ausgabe is True    # Synthese von Stück 2 lief, während Stück 1 ausgegeben wurde
    assert ergebnis.saetze == 2 and ergebnis.samples == 400 and senke.beendet


def test_fehler_der_synthese_erreicht_den_aufrufer():
    class Kaputt:
        rate, stimme = RATE, "t"

        def saetze(self, text):
            yield np.full(100, 0.5, dtype=np.float32)
            raise RuntimeError("Synthese kaputt")

    with pytest.raises(RuntimeError, match="Synthese kaputt"):
        Sprachausgabe(Kaputt(), FakeSenke(), vorsynthese=True).sprich("Eins. Zwei.")


def test_aus_konfiguration_schaltet_die_vorsynthese_ein():
    sprecher = aus_konfiguration(lade(), senke=FakeSenke(),
                                 synthese_fabrik=lambda stimme, ordner: FakeSynthese(rate=RATE))
    assert sprecher.vorsynthese is True


def test_stopp_wirkt_auch_waehrend_die_vorsynthese_rechnet():
    freigabe = threading.Event()

    class Langsam:
        rate, stimme = RATE, "t"

        def saetze(self, text):
            yield np.full(100, 0.5, dtype=np.float32)
            freigabe.wait(5.0)
            yield np.full(100, 0.5, dtype=np.float32)

    sprecher = Sprachausgabe(Langsam(), FakeSenke(), vorsynthese=True)
    ergebnisse = []
    t = threading.Thread(target=lambda: ergebnisse.append(sprecher.sprich("Eins. Zwei.")))
    t.start()
    time.sleep(0.3)
    sprecher.stopp()
    t.join(1.0)
    freigabe.set()
    assert not t.is_alive() and ergebnisse[0].abgebrochen


# ── TASK-056: Fehlerpfad, Pegel-Ende ──────────────────────────────────────────────────────────────────────────
class _SenkeSchreibtFehler(FakeSenke):
    def schreibe(self, block):
        raise OSError("Gerät weg")


class _KaputteSynthese:
    rate, stimme = RATE, "t"

    def saetze(self, text):
        yield np.full(100, 0.5, dtype=np.float32)
        raise RuntimeError("Synthese kaputt")


@pytest.mark.parametrize("vorsynthese", [False, True])
def test_ausnahme_in_synthese_beendet_die_senke_und_erreicht_den_aufrufer(vorsynthese):
    senke = FakeSenke()
    with pytest.raises(RuntimeError, match="Synthese kaputt"):
        Sprachausgabe(_KaputteSynthese(), senke, vorsynthese=vorsynthese).sprich("Eins. Zwei.")
    assert senke.geleert or senke.beendet


@pytest.mark.parametrize("vorsynthese", [False, True])
def test_ausnahme_in_der_senke_beendet_die_senke_und_erreicht_den_aufrufer(vorsynthese):
    senke = _SenkeSchreibtFehler()
    with pytest.raises(OSError, match="Gerät weg"):
        Sprachausgabe(FakeSynthese(rate=RATE), senke, vorsynthese=vorsynthese).sprich("Eins. Zwei.")
    assert senke.geleert or senke.beendet


def test_nach_fehler_wird_pegel_null_gemeldet():
    pegel: list[float] = []
    with pytest.raises(OSError):
        Sprachausgabe(FakeSynthese(rate=RATE), _SenkeSchreibtFehler(), bei_pegel=pegel.append).sprich("Eins.")
    assert pegel == [0.0]


@pytest.mark.parametrize("vorsynthese", [False, True])
def test_nach_dem_letzten_satz_wird_pegel_null_gemeldet(vorsynthese):
    pegel: list[float] = []
    sprecher, _, senke = _ausgabe(lautstaerke=1.0, bei_pegel=pegel.append, vorsynthese=vorsynthese)
    sprecher.sprich("Eins. Zwei.")
    assert len(pegel) == len(senke.bloecke) + 1 and pegel[-1] == 0.0 and max(pegel[:-1]) > 0.0


def test_nach_abbruch_wird_pegel_null_gemeldet():
    pegel: list[float] = []
    senke = _StoppNachBloecken(2)
    sprecher, _, _ = _ausgabe(senke=senke, samples_je_satz=1000, bei_pegel=pegel.append)
    senke.sprecher = sprecher
    sprecher.sprich("Ein langer Satz.")
    assert pegel[-1] == 0.0
