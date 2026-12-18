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

from jarvis.core.text import normalisiere
from jarvis.voice import audiodatei, einrichtung, stt, stt_parakeet

RATE = stt.RATE


def ton(sekunden: float, pegel: float = 0.3) -> np.ndarray:
    t = np.arange(int(sekunden * RATE)) / RATE
    return (pegel * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def stille(sekunden: float) -> np.ndarray:
    return np.zeros(int(sekunden * RATE), dtype=np.float32)


def test_normalisiere():
    assert normalisiere("Merge-Konflikt, Straße!") == ["merge", "konflikt", "strasse"]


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


# ── Einrichtung: Quantisierung U8U8, Prüfsummen ─────────────────────────────

def test_quantisieren_u8u8_und_pruefsummen(tmp_path):
    pytest.importorskip("onnx")  # optionales Extra „einrichtung“; in der CI nicht installiert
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
    pytest.importorskip("onnx")  # optionales Extra „einrichtung“; in der CI nicht installiert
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


def test_pruefe_modell_weist_fehlenden_eintrag_in_den_pruefsummen_ab(tmp_path):
    """TASK-059 F-03: ein Modellteil ohne Eintrag in sha256.json wird nicht ungeprüft geladen."""
    for name in (*einrichtung.BEGLEITDATEIEN, *(f"{t}.int8.onnx" for t in einrichtung.MODELLTEILE)):
        (tmp_path / name).write_bytes(name.encode())
    einrichtung.pruefsummen_schreiben(tmp_path)
    einrichtung.pruefe_modell(tmp_path)  # vollständig: ok
    liste = tmp_path / einrichtung.PRUEFSUMMEN
    summen = json.loads(liste.read_text())
    del summen["encoder-model.int8.onnx"]
    liste.write_text(json.dumps(summen))
    with pytest.raises(einrichtung.ModellFehler, match="encoder-model.int8.onnx"):
        einrichtung.pruefe_modell(tmp_path)
