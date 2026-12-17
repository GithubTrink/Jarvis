"""TASK-021: Spracherkennung – Port, Vorab-Erkennung, Steuerwort-Abgleich, Adapter, Einrichtung (ARCH-001)."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
import pytest

from jarvis.config import lade
from jarvis.config.schema import Befehl, Befehle, Stt
from jarvis.voice import audiodatei, einrichtung, steuerwort, stt, stt_parakeet, stt_vosk

RATE = stt.RATE


def ton(sekunden: float, pegel: float = 0.3) -> np.ndarray:
    t = np.arange(int(sekunden * RATE)) / RATE
    return (pegel * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def stille(sekunden: float) -> np.ndarray:
    return np.zeros(int(sekunden * RATE), dtype=np.float32)


class FakeErkenner:
    """Merkt sich jedes Stück und wie viel Audio bis dahin zugeführt war."""

    def __init__(self, vorab=None) -> None:
        self.stuecke: list[np.ndarray] = []
        self.vorab = vorab
        self.zugefuehrt_bei: list[int | None] = []

    def erkenne(self, audio: np.ndarray) -> str:
        self.stuecke.append(audio)
        self.zugefuehrt_bei.append(self.vorab.zugefuehrt if self.vorab else None)
        return f"teil{len(self.stuecke)}"


def zufuehren(vorab: stt.VorabErkennung, audio: np.ndarray, block_s: float = 0.032) -> None:
    n = int(block_s * RATE)
    for i in range(0, len(audio), n):
        vorab.zufuehren(audio[i:i + n])


# ── Port ────────────────────────────────────────────────────────────────────

def test_fake_erfuellt_port():
    assert isinstance(FakeErkenner(), stt.Erkenner)


# ── Vorab-Erkennung (AK 2) ──────────────────────────────────────────────────

def test_stueck_bis_zur_pause_wird_waehrend_der_aeusserung_erkannt_nach_sprechende_nur_der_rest():
    rede = np.concatenate([ton(2.5), stille(0.3), ton(1.0), stille(0.25), ton(2.5), stille(0.1)])
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk, pause_ms=200, stueck_s=2.0)
    erk.vorab = vorab
    zufuehren(vorab, rede)

    # während der Äußerung: genau das erste Stück, geschnitten in der ersten Pause
    assert len(erk.stuecke) == 1
    schnitt = len(erk.stuecke[0])
    assert int(2.5 * RATE) < schnitt < int(2.8 * RATE)
    assert erk.zugefuehrt_bei[0] < len(rede)            # vor Sprechende erkannt
    assert vorab.stuecke == 1

    text = vorab.abschliessen()
    # nach Sprechende nur der Rest; die zweite Pause liegt zu früh nach dem Schnitt (Stück < 2 s)
    assert len(erk.stuecke) == 2
    assert len(erk.stuecke[1]) == len(rede) - schnitt
    np.testing.assert_array_equal(np.concatenate(erk.stuecke), rede)
    assert text == "teil1 teil2"


def test_mehrere_stuecke_bei_langer_aeusserung():
    rede = np.concatenate([ton(2.2), stille(0.3), ton(2.2), stille(0.3), ton(1.0)])
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk)
    zufuehren(vorab, rede)
    assert len(erk.stuecke) == 2
    vorab.abschliessen()
    assert len(erk.stuecke) == 3


def test_kurze_pause_schneidet_nicht():
    rede = np.concatenate([ton(2.5), stille(0.15), ton(1.0)])
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk)
    zufuehren(vorab, rede)
    assert erk.stuecke == []
    vorab.abschliessen()
    assert len(erk.stuecke) == 1 and len(erk.stuecke[0]) == len(rede)


def test_kurzes_stueck_wird_nicht_vorab_erkannt():
    rede = np.concatenate([ton(1.2), stille(0.5), ton(1.0)])
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk)
    zufuehren(vorab, rede)
    assert erk.stuecke == []


def test_stille_am_anfang_zaehlt_nicht_als_pause():
    rede = np.concatenate([stille(2.5), ton(1.0)])
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk)
    zufuehren(vorab, rede)
    assert erk.stuecke == []


def test_rest_ohne_sprache_wird_nicht_erkannt():
    rede = np.concatenate([ton(2.5), stille(0.6)])
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk)
    zufuehren(vorab, rede)
    assert len(erk.stuecke) == 1                         # in der Schlusspause schon erkannt
    assert vorab.abschliessen() == "teil1"
    assert len(erk.stuecke) == 1                         # kein Rest an den Erkenner


def test_leere_aeusserung_ergibt_leeren_text():
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk)
    assert vorab.abschliessen() == ""
    zufuehren(vorab, stille(1.0))
    assert vorab.abschliessen() == ""
    assert erk.stuecke == []


def test_angebrochener_rahmen_am_ende_zaehlt_als_sprache():
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk)
    vorab.zufuehren(ton(0.005))                          # kürzer als ein Rahmen
    assert vorab.abschliessen() == "teil1"


def test_abschliessen_setzt_zurueck():
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk)
    zufuehren(vorab, np.concatenate([ton(2.5), stille(0.3), ton(0.5)]))
    vorab.abschliessen()
    assert vorab.zugefuehrt == 0 and vorab.stuecke == 0
    zufuehren(vorab, ton(0.5))
    vorab.abschliessen()
    assert len(erk.stuecke[-1]) == int(0.5 * RATE)


def test_leere_texte_werden_nicht_verbunden():
    class Leer(FakeErkenner):
        def erkenne(self, audio):
            super().erkenne(audio)
            return "" if len(self.stuecke) == 1 else "rest"

    vorab = stt.VorabErkennung(Leer())
    zufuehren(vorab, np.concatenate([ton(2.5), stille(0.3), ton(0.5)]))
    assert vorab.abschliessen() == "rest"


def test_schwellen_aus_der_konfiguration():
    erk = FakeErkenner()
    vorab = stt.VorabErkennung.aus_konfiguration(erk, Stt(pause_ms=400, stueck_s=2.0))
    zufuehren(vorab, np.concatenate([ton(2.5), stille(0.3), ton(1.0)]))
    assert erk.stuecke == []                             # 300 ms < 400 ms
    erk2 = FakeErkenner()
    vorab2 = stt.VorabErkennung.aus_konfiguration(erk2, Stt(pause_ms=200, stueck_s=3.0))
    zufuehren(vorab2, np.concatenate([ton(2.5), stille(0.3), ton(1.0)]))
    assert erk2.stuecke == []                            # Stück 2,6 s < 3 s


def test_standardkonfiguration_liefert_200_ms_und_2_s():
    k = lade()
    assert k.audio.stt.pause_ms == 200 and k.audio.stt.stueck_s == 2.0


def test_eigene_spracherkennung_der_pausen():
    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk, ist_sprache=lambda rahmen: False)
    zufuehren(vorab, np.concatenate([ton(2.5), stille(0.3), ton(1.0)]))
    assert vorab.abschliessen() == "" and erk.stuecke == []


def test_vad_rahmen_von_512_werten():
    groessen = []

    def vad(rahmen):
        groessen.append(rahmen.size)
        return bool(np.abs(rahmen).max() > 0.1)

    erk = FakeErkenner()
    vorab = stt.VorabErkennung(erk, ist_sprache=vad, rahmen=512)
    zufuehren(vorab, np.concatenate([ton(2.5), stille(0.3), ton(1.0)]))
    assert set(groessen) == {512} and len(erk.stuecke) == 1


def test_ungueltige_schwellen():
    with pytest.raises(ValueError):
        stt.VorabErkennung(FakeErkenner(), rahmen=0)
    with pytest.raises(ValueError):
        stt.VorabErkennung(FakeErkenner(), pause_ms=0)
    with pytest.raises(ValueError):
        stt.VorabErkennung(FakeErkenner(), stueck_s=-1)


def test_steuerwort_abgleich_nach_dem_zusammenfuegen():
    class Javis(FakeErkenner):
        def erkenne(self, audio):
            super().erkenne(audio)
            return "Javis weiter."

    vorab = stt.VorabErkennung(Javis(), steuerworte=("jarvis", "weiter"))
    vorab.zufuehren(ton(1.0))
    assert vorab.abschliessen() == "jarvis weiter"


def test_mehrkanal_und_int16_werden_abgewiesen():
    vorab = stt.VorabErkennung(FakeErkenner())
    with pytest.raises(ValueError):
        vorab.zufuehren(np.zeros((10, 2), dtype=np.float32))
    vorab.zufuehren(np.zeros(10, dtype=np.int16))        # wird nach float32 gewandelt
    assert vorab.zugefuehrt == 10


# ── Steuerwort-Abgleich (AK 3) ──────────────────────────────────────────────

WORTE = ("jarvis", "stopp", "mute", "weiter", "kürzer", "ausführlicher")


@pytest.mark.parametrize(("roh", "erwartet"), [
    ("Javis weiter.", "jarvis weiter"),
    ("Stop", "stopp"),
    ("Stop!", "stopp"),
    ("Jarvis, Stop.", "jarvis stopp"),
    ("Bitte kürzer", "bitte kürzer"),
    ("Mut", "mute"),
])
def test_kurze_aeusserungen_ergeben_steuerworte(roh, erwartet):
    assert steuerwort.steuerwort_abgleich(roh, WORTE) == erwartet


def test_lange_saetze_bleiben_unveraendert():
    satz = "Javis, erklär mir bitte kurz, was Stop bedeutet."
    assert steuerwort.steuerwort_abgleich(satz, WORTE) == satz


def test_fuenf_woerter_bleiben_unveraendert_vier_nicht():
    assert steuerwort.steuerwort_abgleich("eins zwei drei vier Stop", WORTE) == "eins zwei drei vier Stop"
    assert steuerwort.steuerwort_abgleich("eins zwei drei Stop", WORTE) == "eins zwei drei stopp"


def test_leerer_text_bleibt():
    assert steuerwort.steuerwort_abgleich("", WORTE) == ""
    assert steuerwort.steuerwort_abgleich(" ... ", WORTE) == " ... "


def test_steuerworte_aus_befehlsliste():
    befehle = Befehle(befehle={"stopp": Befehl(woerter=("jarvis stopp", "Stopp")),
                               "schliessen": Befehl(woerter=("anzeige schließen",))})
    assert steuerwort.steuerworte(befehle) == ("jarvis", "stopp", "anzeige", "schliessen")


def test_steuerworte_der_standardkonfiguration():
    worte = steuerwort.steuerworte(lade().befehle)
    for w in ("jarvis", "stopp", "mute", "weiter", "kürzer", "ausführlicher"):
        assert w in worte
    assert steuerwort.steuerwort_abgleich("Javis weiter", worte) == "jarvis weiter"
    assert steuerwort.steuerwort_abgleich("Stop", worte) == "stopp"


def test_normalisiere():
    assert steuerwort.normalisiere("Merge-Konflikt, Straße!") == ["merge", "konflikt", "strasse"]


# ── Adapter Parakeet (gefälschtes onnx-asr) ─────────────────────────────────

class FakeModell:
    def __init__(self) -> None:
        self.aufrufe: list[np.ndarray] = []

    def recognize(self, audio, sample_rate=RATE):
        self.aufrufe.append(audio)
        return "erkannt"


def fake_lader(merker: dict):
    def lader(name, pfad, **kwargs):
        merker.update(name=name, pfad=pfad, **kwargs)
        merker["modell"] = FakeModell()
        return merker["modell"]
    return lader


def parakeet_ordner(tmp_path: Path) -> Path:
    ordner = tmp_path / "parakeet"
    ordner.mkdir()
    for name in ("config.json", "vocab.txt", "encoder-model.int8.onnx", "decoder_joint-model.int8.onnx"):
        (ordner / name).write_bytes(name.encode())
    einrichtung.pruefsummen_schreiben(ordner)
    return ordner


def test_parakeet_laedt_v3_int8_mit_4_threads_und_randstille(tmp_path, monkeypatch):
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    merker: dict = {}
    erk = stt_parakeet.ParakeetErkenner(parakeet_ordner(tmp_path), lader=fake_lader(merker))
    assert merker["name"] == "nemo-parakeet-tdt-0.6b-v3"
    assert merker["quantization"] == "int8"
    assert merker["sess_options"].intra_op_num_threads == 4
    assert merker["sess_options"].inter_op_num_threads == 1
    import os
    assert os.environ["HF_HUB_OFFLINE"] == "1"
    modell = merker["modell"]
    assert len(modell.aufrufe) == 1                      # aufgewärmt
    assert erk.erkenne(ton(1.0)) == "erkannt"
    audio = modell.aufrufe[-1]
    rand = int(0.3 * RATE)
    assert len(audio) == RATE + 2 * rand and audio.dtype == np.float32
    assert not audio[:rand].any() and not audio[-rand:].any()
    assert isinstance(erk, stt.Erkenner)


def test_parakeet_leeres_audio(tmp_path):
    erk = stt_parakeet.ParakeetErkenner(parakeet_ordner(tmp_path), lader=fake_lader({}), aufwaermen=False)
    assert erk.erkenne(np.zeros(0, dtype=np.float32)) == ""


def test_parakeet_prueft_pruefsummen(tmp_path):
    ordner = parakeet_ordner(tmp_path)
    (ordner / "encoder-model.int8.onnx").write_bytes(b"manipuliert")
    with pytest.raises(einrichtung.ModellFehler):
        stt_parakeet.ParakeetErkenner(ordner, lader=fake_lader({}))
    stt_parakeet.ParakeetErkenner(ordner, lader=fake_lader({}), pruefen=False)


def test_parakeet_standardlader_ist_onnx_asr(tmp_path, monkeypatch):
    import onnx_asr
    merker: dict = {}
    monkeypatch.setattr(onnx_asr, "load_model", fake_lader(merker))
    stt_parakeet.ParakeetErkenner(parakeet_ordner(tmp_path), threads=2)
    assert merker["sess_options"].intra_op_num_threads == 2


# ── Adapter Vosk (gefälschtes vosk) ─────────────────────────────────────────

class FakeVosk:
    def __init__(self, text: str) -> None:
        self.text = text
        self.log = None
        self.grammatik = None
        self.daten = b""

    def SetLogLevel(self, stufe):  # noqa: N802 – Name wie in vosk
        self.log = stufe

    def Model(self, pfad):  # noqa: N802
        return ("modell", pfad)

    def KaldiRecognizer(self, modell, rate, grammatik):  # noqa: N802
        aussen = self
        aussen.grammatik = json.loads(grammatik)

        class Rec:
            def AcceptWaveform(self, daten):  # noqa: N802
                aussen.daten += daten
                return True

            def FinalResult(self):  # noqa: N802
                return json.dumps({"text": aussen.text})
        return Rec()


def test_vosk_feste_wortliste_und_jarvis_weiter(tmp_path):
    modul = FakeVosk("jarvis weiter")
    erk = stt_vosk.VoskWeiter(tmp_path, modul=modul)
    assert modul.log == -1
    assert erk.erkenne(np.full(160, 0.5, dtype=np.float32)) == "jarvis weiter"
    assert modul.grammatik == ["jarvis weiter", "[unk]"]
    assert len(modul.daten) == 320                       # int16
    assert erk.ist_weiter(ton(0.5))
    assert isinstance(erk, stt.Erkenner)


def test_vosk_unbekannt_ist_nicht_weiter(tmp_path):
    erk = stt_vosk.VoskWeiter(tmp_path, modul=FakeVosk("[unk]"))
    assert erk.erkenne(ton(0.5)) == ""
    assert not erk.ist_weiter(ton(0.5))


def test_vosk_standardmodul(tmp_path, monkeypatch):
    import vosk
    fake = FakeVosk("jarvis weiter")
    for name in ("SetLogLevel", "Model", "KaldiRecognizer"):
        monkeypatch.setattr(vosk, name, getattr(fake, name))
    assert stt_vosk.VoskWeiter(tmp_path).ist_weiter(ton(0.2))


# ── Einrichtung: Quantisierung U8U8, Prüfsummen ─────────────────────────────

def test_quantisieren_u8u8_und_pruefsummen(tmp_path):
    quelle, ziel = tmp_path / "fp32", tmp_path / "u8"
    quelle.mkdir()
    for name in ("config.json", "vocab.txt", "encoder-model.onnx", "decoder_joint-model.onnx"):
        (quelle / name).write_text(name)
    aufrufe = []

    def quantize(ein, aus, **kw):
        aufrufe.append((Path(ein).name, Path(aus).name, kw))
        Path(aus).write_text("q:" + Path(ein).read_text())

    summen = einrichtung.quantisieren(quelle, ziel, quantize=quantize)
    assert [(a, b) for a, b, _ in aufrufe] == [("decoder_joint-model.onnx", "decoder_joint-model.int8.onnx"),
                                               ("encoder-model.onnx", "encoder-model.int8.onnx")]
    kw = aufrufe[0][2]
    from onnxruntime.quantization import QuantType
    assert kw["weight_type"] == QuantType.QUInt8 and kw["per_channel"] is False
    assert kw["op_types_to_quantize"] == ["MatMul", "Gemm"]
    assert sorted(summen) == ["config.json", "decoder_joint-model.int8.onnx", "encoder-model.int8.onnx", "vocab.txt"]
    gespeichert = json.loads((ziel / einrichtung.PRUEFSUMMEN).read_text())
    assert gespeichert == summen
    assert summen["vocab.txt"] == hashlib.sha256(b"vocab.txt").hexdigest()
    einrichtung.pruefe_modell(ziel)


def test_pruefe_modell_fehlerfaelle(tmp_path):
    with pytest.raises(einrichtung.ModellFehler, match="Prüfsummen"):
        einrichtung.pruefe_modell(tmp_path)
    (tmp_path / "a.onnx").write_bytes(b"x")
    einrichtung.pruefsummen_schreiben(tmp_path)
    (tmp_path / "a.onnx").unlink()
    with pytest.raises(einrichtung.ModellFehler, match="fehlt"):
        einrichtung.pruefe_modell(tmp_path)


def test_quantisieren_ohne_onnx_meldet_einrichtungsextra(tmp_path, monkeypatch):
    import builtins
    echt = builtins.__import__

    def ohne(name, *a, **kw):
        if name.startswith("onnxruntime.quantization"):
            raise ImportError("kein onnx")
        return echt(name, *a, **kw)

    monkeypatch.setattr(builtins, "__import__", ohne)
    with pytest.raises(einrichtung.ModellFehler, match="einrichtung"):
        einrichtung.standard_quantisierung()


def test_standard_quantisierung_ist_quantize_dynamic():
    from onnxruntime.quantization import quantize_dynamic
    assert einrichtung.standard_quantisierung() is quantize_dynamic


# ── Audio laden über ffmpeg ─────────────────────────────────────────────────

def test_lade_audio_ruft_ffmpeg_mono_16k(monkeypatch, tmp_path):
    gesehen = {}

    def run(befehl, **kw):
        gesehen["befehl"] = befehl
        return subprocess.CompletedProcess(befehl, 0, stdout=np.array([0, 16384, -32768], "<i2").tobytes())

    monkeypatch.setattr(subprocess, "run", run)
    audio = audiodatei.lade_audio(tmp_path / "x.wav")
    assert gesehen["befehl"][0] == "ffmpeg" and "-ac" in gesehen["befehl"] and "16000" in gesehen["befehl"]
    np.testing.assert_allclose(audio, [0.0, 0.5, -1.0])
    assert audio.dtype == np.float32


def test_lade_audio_startet_ffmpeg_mit_minimaler_umgebung(monkeypatch, tmp_path):
    """Auflage A-9 (Kritiker TASK-021 F-01): ffmpeg erbt nie die Umgebung des Kerns."""
    monkeypatch.setenv("JARVIS_TEST_GEHEIMNIS", "sk-ant-nicht-weitergeben")
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    gesehen = {}

    def run(befehl, **kw):
        gesehen["env"] = kw.get("env")
        return subprocess.CompletedProcess(befehl, 0, stdout=b"")

    monkeypatch.setattr(subprocess, "run", run)
    audiodatei.lade_audio(tmp_path / "x.wav")
    assert gesehen["env"] is not None
    assert "JARVIS_TEST_GEHEIMNIS" not in gesehen["env"]
    assert gesehen["env"].get("PATH") == "/usr/bin:/bin"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg fehlt")
def test_lade_audio_echt(tmp_path):
    pfad = tmp_path / "t.wav"
    with wave.open(str(pfad), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes((ton(0.5) * 32767).astype("<i2").tobytes())
    audio = audiodatei.lade_audio(pfad)
    assert abs(len(audio) - 8000) <= 1 and 0.25 < float(np.max(audio)) < 0.35
