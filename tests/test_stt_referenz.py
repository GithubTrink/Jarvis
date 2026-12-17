"""TASK-021 / SWR-VOICE-002: Parakeet TDT v3 auf dem Referenzsatz SPIKE-003/043 (50 eigene Aufnahmen).

Läuft nur auf dem Entwicklungsrechner: Modell und Aufnahmen liegen lokal (nie im Repo). Fehlen sie, wird
übersprungen. Marker ``langsam`` – ``ci/local`` lässt ihn aus, Start: ``python -m pytest -m langsam``.
Die Aufnahmen werden nur gelesen. Auswertung wie SPIKE-044: Wortfehler ohne Zahlensätze, Fachbegriffe über alle.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
import pytest

from jarvis.config import lade
from jarvis.voice import audiodatei, steuerwort, stt

pytestmark = pytest.mark.langsam

# beim Import festhalten: die Test-Leitplanken lenken HOME je Test um
DATEN = Path(os.environ.get("JARVIS_SPIKE_DATEN", Path.home() / ".local/share/jarvis-dev/spike-003"))
MODELL = DATEN / "modelle" / "parakeet-v3-u8"
VOSK = DATEN / "modelle" / "vosk-klein"
AUFNAHMEN = DATEN / "aufnahmen"
# Silero VAD wie im Spike (aus faster-whisper der Spike-Umgebung) – steht für die VAD aus TASK-020
SILERO = DATEN / "venv" / "lib" / "python3.12" / "site-packages" / "faster_whisper" / "assets" / "silero_vad_v6.onnx"
SILERO_RAHMEN = 512        # 32 ms wie vad.block_s
SPIKES = Path(__file__).resolve().parent.parent / "spikes" / "SPIKE-003"
SATZDATEIEN = [SPIKES / "saetze.txt", SPIKES / "saetze-2.txt"]
ZAHLENSAETZE = {"09", "14", "18", "46", "47", "48"}
GRENZE_WER = 0.08          # SWR-VOICE-002, PO 2026-12-17
MIN_BEGRIFFE = 24          # von 33


def lade_saetze() -> list[tuple[str, str, list[str]]]:
    saetze = []
    for datei in SATZDATEIEN:
        for zeile in datei.read_text(encoding="utf-8").splitlines():
            zeile = zeile.strip()
            if zeile and not zeile.startswith("#"):
                nr, roh = zeile.split(" ", 1)
                saetze.append((nr, roh.replace("*", ""), re.findall(r"\*([^*]+)\*", roh)))
    return saetze


def wortfehler(referenz: str, hypothese: str) -> tuple[int, int]:
    """(Fehler, Referenzwörter) nach Levenshtein auf Wortebene (wie SPIKE-003)."""
    r, h = steuerwort.normalisiere(referenz), steuerwort.normalisiere(hypothese)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        vorher, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            alt = d[j]
            d[j] = min(d[j] + 1, d[j - 1] + 1, vorher + (r[i - 1] != h[j - 1]))
            vorher = alt
    return d[len(h)], len(r)


def begriff_treffer(begriffe: list[str], hypothese: str) -> int:
    h = " ".join(steuerwort.normalisiere(hypothese))
    return sum(1 for b in begriffe if " ".join(steuerwort.normalisiere(b)) in h)


def sprachbereich(audio: np.ndarray, rand_s: float = 0.3) -> np.ndarray:
    """Ersatz ohne Silero: Äußerung nach Pegel über dem Rauschen abgegrenzt, nur Läufe ≥ 100 ms, Rand 0,3 s wie
    ``vad.nachlauf_s``. Ohne Abgrenzung erzeugt das Rauschen nach dem Sprechende Füllwörter („A“, „Uh“)."""
    f = 320
    rms = np.sqrt(np.mean(audio[: len(audio) // f * f].reshape(-1, f) ** 2, axis=1))
    sprache = rms > max(0.02, 4 * float(np.percentile(rms, 10)))
    laeufe, anfang = [], None
    for i, s in enumerate([*sprache, False]):
        if s and anfang is None:
            anfang = i
        elif not s and anfang is not None:
            if i - anfang >= 5:
                laeufe.append((anfang, i))
            anfang = None
    if not laeufe:
        return audio
    rand = int(rand_s * stt.RATE)
    return audio[max(0, laeufe[0][0] * f - rand): laeufe[-1][1] * f + rand]


class Silero:
    """Sprachwahrscheinlichkeit je 32-ms-Rahmen (Aufruf wie faster-whisper ``SileroVADModel``)."""

    def __init__(self) -> None:
        import onnxruntime as rt
        so = rt.SessionOptions()
        so.intra_op_num_threads = so.inter_op_num_threads = 1
        so.log_severity_level = 4
        self.sitzung = rt.InferenceSession(str(SILERO), sess_options=so, providers=["CPUExecutionProvider"])

    def wahrscheinlichkeiten(self, audio: np.ndarray) -> np.ndarray:
        n = SILERO_RAHMEN
        rahmen = np.pad(audio, (0, -len(audio) % n)).reshape(-1, n).astype(np.float32)
        kontext = np.roll(rahmen[:, -64:], 1, 0)
        kontext[0] = 0
        h = np.zeros((1, 1, 128), np.float32)
        out, _, _ = self.sitzung.run(None, {"input": np.concatenate([kontext, rahmen], 1), "h": h, "c": h})
        return np.asarray(out).reshape(-1)

    def abgrenzen(self, audio: np.ndarray) -> np.ndarray:
        """Äußerung von der ersten Sprache (−0,1 s) bis 0,3 s nach der letzten (``vad.nachlauf_s``)."""
        p = self.wahrscheinlichkeiten(audio)
        sprache = np.flatnonzero(p > 0.5)
        if not sprache.size:
            return audio
        ende = sprache[-1] + int(np.argmax(p[sprache[-1]:] < 0.35) or len(p) - sprache[-1])
        return audio[max(0, sprache[0] * SILERO_RAHMEN - 1600): ende * SILERO_RAHMEN + 4800]

    def ist_sprache(self, audio: np.ndarray):
        """Rahmenweise Entscheidung mit Hysterese wie Silero (an ab 0,5, aus unter 0,35)."""
        folge = iter(self.wahrscheinlichkeiten(audio))
        zustand = {"an": False}

        def entscheide(rahmen: np.ndarray) -> bool:
            p = next(folge, 0.0) if rahmen.size == SILERO_RAHMEN else 0.0
            zustand["an"] = p > 0.5 or (zustand["an"] and p >= 0.35)
            return zustand["an"]
        return entscheide


def test_sprachbereich():
    rate = stt.RATE
    audio = np.concatenate([np.full(rate, 0.005, np.float32), np.full(rate, 0.3, np.float32),
                            np.full(rate, 0.005, np.float32)])
    audio[100:200] = 0.5                                   # Knacken < 100 ms
    teil = sprachbereich(audio)
    assert abs(len(teil) - int(1.6 * rate)) <= 320
    stille = np.zeros(rate, np.float32)
    assert len(sprachbereich(stille)) == rate


def test_wortfehler_hilfsfunktion():
    assert wortfehler("Merge-Konflikt lösen", "merge konflikt lösen") == (0, 3)
    assert wortfehler("a b c", "a x") == (2, 3)
    assert begriff_treffer(["Prompt Caching", "SQLite"], "das Prompt-Caching mit SQL Lite") == 1


@pytest.fixture(scope="module")
def referenz():
    if not (MODELL / "encoder-model.int8.onnx").exists():
        pytest.skip(f"Parakeet-Modell fehlt ({MODELL})")
    saetze = lade_saetze()
    if len(saetze) != 50 or not all((AUFNAHMEN / f"s{nr}.wav").exists() for nr, _, _ in saetze):
        pytest.skip(f"Referenzaufnahmen unvollständig ({AUFNAHMEN})")
    return saetze


def test_swr_voice_002_parakeet_v3_auf_50_aufnahmen(referenz, capsys):
    from jarvis.voice.stt_parakeet import ParakeetErkenner

    k = lade()
    worte = steuerwort.steuerworte(k.befehle)
    erk = ParakeetErkenner(MODELL, pruefen=(MODELL / "sha256.json").exists())
    vad = Silero() if SILERO.exists() else None
    fehler = woerter = treffer = begriffe = stuecke = 0
    abweichungen = []
    for nr, text, fb in referenz:
        audio = audiodatei.lade_audio(AUFNAHMEN / f"s{nr}.wav")
        if vad:
            audio = vad.abgrenzen(audio)
            vorab = stt.VorabErkennung.aus_konfiguration(erk, k.audio.stt, steuerworte=worte,
                                                         ist_sprache=vad.ist_sprache(audio), rahmen=SILERO_RAHMEN)
        else:
            audio = sprachbereich(audio)
            vorab = stt.VorabErkennung.aus_konfiguration(erk, k.audio.stt, steuerworte=worte)
        for i in range(0, len(audio), 512):            # Blöcke wie die VAD (32 ms)
            vorab.zufuehren(audio[i:i + 512])
        stuecke += vorab.stuecke
        erkannt = vorab.abschliessen()
        treffer += begriff_treffer(fb, erkannt)
        begriffe += len(fb)
        if nr not in ZAHLENSAETZE:
            f, w = wortfehler(text, erkannt)
            fehler, woerter = fehler + f, woerter + w
            if f:
                abweichungen.append(f"{nr}: {f}/{w} | {erkannt}")
    wer = fehler / woerter
    with capsys.disabled():
        print(f"\nVAD: {'Silero' if vad else 'Pegel'}")
        print(f"SWR-VOICE-002: WER {100 * wer:.1f} % ({fehler}/{woerter}), Fachbegriffe {treffer}/{begriffe}, "
              f"vorab erkannte Stücke {stuecke}")
        print("\n".join(abweichungen))
    assert begriffe == 33
    assert wer <= GRENZE_WER
    assert treffer >= MIN_BEGRIFFE


def test_vosk_erkennt_jarvis_weiter(referenz):
    if not VOSK.exists():
        pytest.skip(f"Vosk-Modell fehlt ({VOSK})")
    from jarvis.voice.stt_vosk import VoskWeiter

    erk = VoskWeiter(VOSK)
    assert erk.ist_weiter(audiodatei.lade_audio(AUFNAHMEN / "s01.wav"))       # „Jarvis weiter“
    assert not erk.ist_weiter(audiodatei.lade_audio(AUFNAHMEN / "s02.wav"))   # „Stopp“
    assert not erk.ist_weiter(np.zeros(16000, dtype=np.float32))
