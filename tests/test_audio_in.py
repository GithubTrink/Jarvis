"""TASK-020: Audioeingang mit VAD und Echo-Prüfung (ARCH-010, ARCH-009; SWR-VOICE-001, SWR-VOICE-003).

Das Mikrofon wird nie geöffnet: Audio kommt aus der Dateiquelle (synthetisch erzeugte WAV-Dateien) oder aus
einem Ersatz für ``sounddevice``. Tests mit echten Aufnahmen: ``test_audio_in_aufnahmen.py``.
"""

from __future__ import annotations

import queue
import subprocess
import sys
import threading
import types

import numpy as np
import pytest

from jarvis.config.schema import Vad
from jarvis.voice.audio_in import (
    Aeusserung,
    Audioeingang,
    DateiQuelle,
    EchoPruefung,
    SounddeviceQuelle,
    lies_wav,
    pruefe_echo_cancel,
)
from jarvis.voice.vad import EnergieVad, SileroVad, silero_modellpfad
from tests.audio_synthetisch import RATE, rauschen, schreibe_wav, silbe, sprachersatz, stille

KONFIG = Vad(nachlauf_s=0.3, block_s=0.032)


def _eingang(quelle, **kwargs):
    aeusserungen: list[Aeusserung] = []
    ereignisse: list = []
    eingang = Audioeingang(
        quelle,
        EnergieVad(),
        KONFIG,
        aeusserungen.append,
        bei_ereignis=ereignisse.append,
        **kwargs,
    )
    return eingang, aeusserungen, ereignisse


def _arten(ereignisse) -> list[str]:
    return [e.art for e in ereignisse]


# ── SWR-VOICE-001: Zuhören ohne Aktivierungswort ─────────────────────────────


@pytest.mark.parametrize("nr", range(10))
def test_swr_voice_001_aeusserung_ohne_schluesselwort_an_orchestrator(tmp_path, nr):
    """10/10 Testdateien: Start, Einschwingzeit, dann eine Äußerung ohne Schlüsselwort → Warteschlange."""
    sprache = sprachersatz(silben=3 + nr, luecke_s=0.05 + 0.02 * (nr % 5), frequenz=150 + 10 * nr)
    datei = schreibe_wav(tmp_path / f"t{nr:02d}.wav", np.concatenate([rauschen(0.4, saat=nr), sprache, stille(0.8)]))
    an_orchestrator: queue.Queue[Aeusserung] = queue.Queue()
    eingang = Audioeingang(DateiQuelle(datei, stille_vorher_s=2.5), EnergieVad(), KONFIG, an_orchestrator.put)

    assert eingang.laufen() is True

    assert an_orchestrator.qsize() == 1
    aeusserung = an_orchestrator.get_nowait()
    assert aeusserung.im_mute is False
    assert aeusserung.audio.dtype == np.float32
    assert len(aeusserung.audio) / RATE == pytest.approx(len(sprache) / RATE, abs=0.5)
    assert 2.5 + 0.4 - 0.15 <= aeusserung.beginn_s <= 2.5 + 0.4 + 0.05


def test_ereignisse_sprachbeginn_pausenbeginn_sprachende(tmp_path):
    datei = schreibe_wav(tmp_path / "a.wav", np.concatenate([stille(0.5), sprachersatz(4), stille(1.0)]))
    eingang, aeusserungen, ereignisse = _eingang(DateiQuelle(datei), einschwingzeit_s=0.0)
    eingang.laufen()
    arten = [a for a in _arten(ereignisse) if a != "pausenbeginn"]
    assert arten == ["sprachbeginn", "sprachende"]
    assert "pausenbeginn" in _arten(ereignisse)
    beginn = next(e for e in ereignisse if e.art == "sprachbeginn")
    assert beginn.zeit_s == pytest.approx(0.5, abs=0.04)  # Meldung ≤ 1 Block nach Sprachbeginn
    ende = next(e for e in ereignisse if e.art == "sprachende")
    letzte_pause = [e for e in ereignisse if e.art == "pausenbeginn"][-1]
    assert ende.zeit_s - letzte_pause.zeit_s == pytest.approx(0.3, abs=0.04)  # Nachlauf aus der Konfiguration
    assert len(aeusserungen) == 1


def test_vorlauf_wird_mit_ausgeschnitten(tmp_path):
    datei = schreibe_wav(tmp_path / "a.wav", np.concatenate([stille(1.0), sprachersatz(3), stille(1.0)]))
    eingang, aeusserungen, _ = _eingang(DateiQuelle(datei), einschwingzeit_s=0.0)
    eingang.laufen()
    assert aeusserungen[0].beginn_s == pytest.approx(1.0 - 0.096, abs=0.04)


@pytest.mark.parametrize(("luecke_s", "anzahl"), [(0.2, 1), (0.6, 2)])
def test_nachlauf_trennt_aeusserungen(tmp_path, luecke_s, anzahl):
    audio = np.concatenate([stille(0.5), sprachersatz(3), stille(luecke_s), sprachersatz(3), stille(1.0)])
    eingang, aeusserungen, _ = _eingang(DateiQuelle(schreibe_wav(tmp_path / "a.wav", audio)), einschwingzeit_s=0.0)
    eingang.laufen()
    assert len(aeusserungen) == anzahl


def test_nachlauf_kommt_aus_der_konfiguration(tmp_path):
    audio = np.concatenate([stille(0.5), sprachersatz(3), stille(0.5), sprachersatz(3), stille(1.5)])
    aeusserungen: list = []
    eingang = Audioeingang(
        DateiQuelle(schreibe_wav(tmp_path / "a.wav", audio)),
        EnergieVad(),
        Vad(nachlauf_s=0.8, block_s=0.032),
        aeusserungen.append,
        einschwingzeit_s=0.0,
    )
    eingang.laufen()
    assert len(aeusserungen) == 1


def test_kurzes_geraeusch_ist_keine_aeusserung(tmp_path):
    audio = np.concatenate([stille(0.5), silbe(0.1), stille(1.0)])
    eingang, aeusserungen, ereignisse = _eingang(DateiQuelle(schreibe_wav(tmp_path / "a.wav", audio)),
                                                 einschwingzeit_s=0.0)
    eingang.laufen()
    assert aeusserungen == []
    assert "sprachende" in _arten(ereignisse)


def test_stromende_schliesst_offene_aeusserung(tmp_path):
    audio = np.concatenate([stille(0.5), sprachersatz(5)])
    eingang, aeusserungen, ereignisse = _eingang(DateiQuelle(schreibe_wav(tmp_path / "a.wav", audio)),
                                                 einschwingzeit_s=0.0)
    eingang.laufen()
    assert len(aeusserungen) == 1
    assert _arten(ereignisse)[-1] == "sprachende"


def test_stumm_markiert_aeusserung(tmp_path):
    audio = np.concatenate([stille(0.5), sprachersatz(3), stille(1.0)])
    eingang, aeusserungen, _ = _eingang(DateiQuelle(schreibe_wav(tmp_path / "a.wav", audio)), einschwingzeit_s=0.0)
    eingang.stumm = True
    eingang.laufen()
    assert aeusserungen[0].im_mute is True


# ── SWR-VOICE-003: Echo-Prüfung ──────────────────────────────────────────────


def test_swr_voice_003_einschwingzeit_2_s_unterdrueckt_vad(tmp_path):
    """Während der Einschwingzeit (2 s) der Echo-Unterdrückung löst die VAD nicht aus."""
    audio = np.concatenate([stille(0.3), sprachersatz(4), stille(2.0), sprachersatz(4), stille(1.0)])
    eingang, aeusserungen, ereignisse = _eingang(DateiQuelle(schreibe_wav(tmp_path / "a.wav", audio)))
    eingang.laufen()
    assert len(aeusserungen) == 1
    assert all(e.zeit_s >= 2.0 for e in ereignisse)


def test_swr_voice_003_echo_rest_loest_nicht_aus(tmp_path):
    """Synthetischer Echo-Test: Jarvis spricht 13 s, übrig bleibt Rauschen nach der Echo-Unterdrückung."""
    rede_start, rede_dauer = 0.5, 13.4
    audio = np.concatenate([rauschen(rede_start, -70), rauschen(rede_dauer, -50, saat=1), rauschen(1.0, -70, 2)])
    eingang, aeusserungen, ereignisse = _eingang(DateiQuelle(schreibe_wav(tmp_path / "echo.wav", audio)))
    assert eingang.laufen() is True
    fremd = [e for e in ereignisse if rede_start + 2.0 <= e.zeit_s < rede_start + rede_dauer]
    assert fremd == []
    assert aeusserungen == []


class _Lauf:
    def __init__(self, ausgaben: dict[tuple[str, ...], tuple[int, str]]) -> None:
        self.ausgaben = ausgaben
        self.aufrufe: list[list[str]] = []

    def __call__(self, args, **kwargs):
        self.aufrufe.append(list(args))
        code, text = self.ausgaben.get(tuple(args[1:]), (1, ""))
        return subprocess.CompletedProcess(args, code, stdout=text, stderr="")


MODULE_MIT_AEC = (
    "536870913\tmodule-always-sink\t\t\n"
    "536870920\tmodule-echo-cancel\tsource_name=jarvis_aec_quelle sink_name=jarvis_aec_senke aec_method=webrtc\t\n"
)
QUELLEN_MIT_AEC = (
    "48\talsa_input.usb-CMEDIA.mono-fallback\tPipeWire\ts16le 1ch 48000Hz\tSUSPENDED\n"
    "70\tjarvis_aec_quelle\tPipeWire\tfloat32le 1ch 16000Hz\tRUNNING\n"
)


def test_echo_pruefung_bestanden_mit_quelle_aus_modulargumenten():
    lauf = _Lauf({("list", "short", "modules"): (0, MODULE_MIT_AEC),
                  ("list", "short", "sources"): (0, QUELLEN_MIT_AEC)})
    pruefung = pruefe_echo_cancel(None, ausfuehren=lauf)
    assert pruefung == EchoPruefung(True, "jarvis_aec_quelle", "")
    assert all(a[0] == "pactl" for a in lauf.aufrufe)


def test_echo_pruefung_mit_konfigurierter_quelle():
    lauf = _Lauf({("list", "short", "modules"): (0, MODULE_MIT_AEC),
                  ("list", "short", "sources"): (0, QUELLEN_MIT_AEC)})
    assert pruefe_echo_cancel("jarvis_aec_quelle", ausfuehren=lauf).ok is True
    fehlt = pruefe_echo_cancel("andere_quelle", ausfuehren=lauf)
    assert fehlt.ok is False
    assert "andere_quelle" in fehlt.meldung


def test_echo_pruefung_standardname_ohne_argument():
    module = "1\tmodule-echo-cancel\t\t\n"
    quellen = "2\techo-cancel-source\tPipeWire\tfloat32le 1ch 16000Hz\tIDLE\n"
    lauf = _Lauf({("list", "short", "modules"): (0, module), ("list", "short", "sources"): (0, quellen)})
    assert pruefe_echo_cancel(None, ausfuehren=lauf) == EchoPruefung(True, "echo-cancel-source", "")


def test_echo_pruefung_fail_closed_ohne_modul():
    lauf = _Lauf({("list", "short", "modules"): (0, "1\tmodule-always-sink\t\t\n"),
                  ("list", "short", "sources"): (0, QUELLEN_MIT_AEC)})
    pruefung = pruefe_echo_cancel(None, ausfuehren=lauf)
    assert pruefung.ok is False
    assert "module-echo-cancel" in pruefung.meldung


def test_echo_pruefung_fail_closed_ohne_quelle():
    lauf = _Lauf({("list", "short", "modules"): (0, MODULE_MIT_AEC),
                  ("list", "short", "sources"): (0, "48\talsa_input.x\tPipeWire\t\tIDLE\n")})
    assert pruefe_echo_cancel(None, ausfuehren=lauf).ok is False


def test_echo_pruefung_fail_closed_wenn_pactl_fehlt_oder_scheitert():
    def fehlt(args, **kwargs):
        raise FileNotFoundError("pactl")

    assert pruefe_echo_cancel(None, ausfuehren=fehlt).ok is False
    assert pruefe_echo_cancel(None, ausfuehren=_Lauf({})).ok is False


def test_echo_pruefung_nutzt_minimale_umgebung(monkeypatch):
    aufrufe = []

    def starte(args, **kwargs):
        aufrufe.append((args, kwargs))
        return subprocess.CompletedProcess(args, 1, stdout="", stderr="")

    monkeypatch.setattr("jarvis.voice.audio_in.starte", starte)
    assert pruefe_echo_cancel(None).ok is False
    assert aufrufe[0][0] == ["pactl", "list", "short", "modules"]
    assert aufrufe[0][1]["capture_output"] is True


class _QuelleOhneEcho:
    def __init__(self) -> None:
        self.gelesen = False

    def pruefen(self) -> EchoPruefung:
        return EchoPruefung(False, "jarvis_aec_quelle", "module-echo-cancel ist nicht geladen")

    def bloecke(self):
        self.gelesen = True
        yield np.zeros(512, dtype=np.float32)

    def schliessen(self) -> None:
        pass


def test_startpruefung_fail_closed_kein_zuhoeren_und_meldung():
    quelle = _QuelleOhneEcho()
    eingang, aeusserungen, ereignisse = _eingang(quelle)
    assert eingang.laufen() is False
    assert quelle.gelesen is False
    assert _arten(ereignisse) == ["echo_fehlt"]
    assert "module-echo-cancel" in ereignisse[0].text


# ── Pegel für die Anzeige ────────────────────────────────────────────────────


def test_pegel_mit_10_hz(tmp_path):
    audio = np.concatenate([stille(1.0), silbe(1.0, amplitude=0.5)])
    pegel: list = []
    eingang, _, _ = _eingang(DateiQuelle(schreibe_wav(tmp_path / "a.wav", audio)), bei_pegel=pegel.append,
                             einschwingzeit_s=0.0)
    eingang.laufen()
    assert len(pegel) == pytest.approx(20, abs=1)
    assert all(0.0 <= p <= 1.0 for p in pegel)
    assert max(pegel[:9]) == 0.0
    assert min(pegel[11:19]) > 0.5


# ── Quellen ──────────────────────────────────────────────────────────────────


def test_dateiquelle_bloecke_und_auffuellen(tmp_path):
    datei = schreibe_wav(tmp_path / "a.wav", np.full(1000, 0.25, dtype=np.float32))
    quelle = DateiQuelle(datei, stille_vorher_s=0.032, stille_nachher_s=0.032)
    bloecke = list(quelle.bloecke())
    assert [len(b) for b in bloecke] == [512] * 4
    assert bloecke[0].max() == 0.0
    assert bloecke[1][0] == pytest.approx(0.25, abs=1e-3)
    assert bloecke[2][1000 - 512] == 0.0  # letzter Block aufgefüllt
    assert quelle.pruefen().ok is True
    quelle.schliessen()


def test_dateiquelle_nimmt_auch_ein_array():
    quelle = DateiQuelle(np.ones(1024, dtype=np.float32))
    assert len(list(quelle.bloecke())) == 2


@pytest.mark.parametrize(("rate", "kanaele"), [(22050, 1), (16000, 2)])
def test_lies_wav_nur_16_khz_mono(tmp_path, rate, kanaele):
    datei = schreibe_wav(tmp_path / "x.wav", np.zeros(100, dtype=np.float32), rate=rate, kanaele=kanaele)
    with pytest.raises(ValueError, match="16 kHz mono"):
        lies_wav(datei)


def test_lies_wav_nur_16_bit(tmp_path):
    import wave

    with wave.open(str(tmp_path / "x.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(16000)
        w.writeframes(b"\x80" * 10)
    with pytest.raises(ValueError, match="16 Bit"):
        lies_wav(tmp_path / "x.wav")


class _FakeStream:
    def __init__(self, *, callback, blocksize, samplerate, channels, dtype, device):
        self.callback = callback
        self.parameter = {"blocksize": blocksize, "samplerate": samplerate, "channels": channels,
                          "dtype": dtype, "device": device}
        self.gestartet = False
        self.geschlossen = False

    def start(self):
        self.gestartet = True
        for wert in (0.1, 0.2):
            self.callback(np.full((512, 1), wert, dtype=np.float32), 512, None, None)

    def stop(self):
        self.gestartet = False

    def close(self):
        self.geschlossen = True


def _fake_sd():
    sd = types.SimpleNamespace(streams=[])

    def input_stream(**kwargs):
        stream = _FakeStream(**kwargs)
        sd.streams.append(stream)
        return stream

    sd.InputStream = input_stream
    return sd


def test_sounddevice_quelle_liefert_bloecke_aus_dem_rueckruf(monkeypatch):
    monkeypatch.delenv("PULSE_SOURCE", raising=False)
    sd = _fake_sd()
    quelle = SounddeviceQuelle("jarvis_aec_quelle", sd=sd)
    bloecke = quelle.bloecke()
    erster = next(bloecke)
    zweiter = next(bloecke)
    assert erster.shape == (512,)
    assert erster[0] == pytest.approx(0.1)
    assert zweiter[0] == pytest.approx(0.2)
    stream = sd.streams[0]
    assert stream.parameter == {"blocksize": 512, "samplerate": 16000, "channels": 1, "dtype": "float32",
                                "device": "pulse"}
    import os

    assert os.environ["PULSE_SOURCE"] == "jarvis_aec_quelle"
    quelle.schliessen()
    assert list(bloecke) == []
    assert stream.geschlossen is True


def test_sounddevice_quelle_laedt_sounddevice_erst_beim_lesen(monkeypatch):
    sd = _fake_sd()
    monkeypatch.setitem(sys.modules, "sounddevice", sd)
    quelle = SounddeviceQuelle(None, geraet=3)
    bloecke = quelle.bloecke()
    next(bloecke)
    assert sd.streams[0].parameter["device"] == 3
    quelle.schliessen()


def test_sounddevice_quelle_prueft_echo_cancel(monkeypatch):
    lauf = _Lauf({("list", "short", "modules"): (0, MODULE_MIT_AEC),
                  ("list", "short", "sources"): (0, QUELLEN_MIT_AEC)})
    quelle = SounddeviceQuelle(None, sd=_fake_sd(), ausfuehren=lauf)
    assert quelle.pruefen().ok is True
    assert quelle.quelle_name == "jarvis_aec_quelle"


# ── Thread ───────────────────────────────────────────────────────────────────


def test_starten_und_stoppen_im_eigenen_thread(tmp_path):
    datei = schreibe_wav(tmp_path / "a.wav", np.concatenate([stille(0.5), sprachersatz(3), stille(0.6)]))
    fertig = threading.Event()
    aeusserungen: list = []
    eingang = Audioeingang(DateiQuelle(datei), EnergieVad(), KONFIG,
                           lambda a: (aeusserungen.append(a), fertig.set()), einschwingzeit_s=0.0)
    thread = eingang.starten()
    assert fertig.wait(5)
    eingang.stoppen()
    thread.join(5)
    assert not thread.is_alive()
    assert len(aeusserungen) == 1


def test_stoppen_beendet_endlose_quelle():
    class Endlos:
        def __init__(self):
            self.geschlossen = False

        def pruefen(self):
            return EchoPruefung(True, "x", "")

        def bloecke(self):
            while not self.geschlossen:
                yield np.zeros(512, dtype=np.float32)

        def schliessen(self):
            self.geschlossen = True

    quelle = Endlos()
    eingang, _, _ = _eingang(quelle)
    thread = eingang.starten()
    eingang.stoppen()
    thread.join(5)
    assert not thread.is_alive()
    assert quelle.geschlossen is True


# ── VAD-Adapter ──────────────────────────────────────────────────────────────


class _FakeSitzung:
    def __init__(self):
        self.eingaben: list[dict] = []

    def run(self, _ausgaben, eingabe):
        self.eingaben.append({k: np.array(v, copy=True) for k, v in eingabe.items()})
        h = eingabe["h"] + 1
        return np.array([[0.75]], dtype=np.float32), h, eingabe["c"]


def test_silero_fuehrt_zustand_und_kontext_mit():
    sitzung = _FakeSitzung()
    vad = SileroVad(sitzung=sitzung)
    a = np.full(512, 0.1, dtype=np.float32)
    b = np.full(512, 0.2, dtype=np.float32)
    assert vad(a) == pytest.approx(0.75)
    vad(b)
    erste, zweite = sitzung.eingaben
    assert erste["input"].shape == (1, 576)
    assert erste["input"][0, :64].max() == 0.0
    assert zweite["input"][0, :64] == pytest.approx(np.full(64, 0.1))
    assert zweite["h"].max() == 1.0
    vad.zuruecksetzen()
    vad(a)
    assert sitzung.eingaben[-1]["h"].max() == 0.0
    with pytest.raises(ValueError, match="512"):
        vad(np.zeros(100, dtype=np.float32))


def test_silero_modellpfad_im_datenverzeichnis(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert silero_modellpfad() == tmp_path / "jarvis" / "modelle" / "silero_vad_v6.onnx"


def test_silero_ohne_modell_scheitert_laut(tmp_path):
    with pytest.raises(FileNotFoundError, match="silero_vad_v6.onnx"):
        SileroVad(tmp_path / "fehlt" / "silero_vad_v6.onnx")


def test_energie_vad():
    vad = EnergieVad(-40.0)
    vad.zuruecksetzen()
    assert vad(silbe(0.032)) == 1.0
    assert vad(rauschen(0.032, -60.0)) == 0.0
    assert vad(np.zeros(0, dtype=np.float32)) == 0.0
