"""SPIKE-003 – Modelle laden und Piper-Audio erzeugen (läuft in der Spike-venv, aufgerufen von setup.sh).

Lädt: faster-whisper base und small (int8), Vosk klein (deutsch), optional Vosk groß,
Piper-Stimme de_DE-thorsten-medium. Erzeugt: jarvis_rede.wav (Echo-Test) und
synth/sNN.wav (Probelauf der Messung ohne Mikrofon).
"""
import subprocess
import sys
import urllib.request
import wave
import zipfile

from gemeinsam import JARVIS_REDE, MODELLE, REDE_TEXT, SYNTH, lade_saetze

VOSK = {
    "vosk-klein": "https://alphacephei.com/vosk/models/vosk-model-small-de-0.15.zip",
    "vosk-gross": "https://alphacephei.com/vosk/models/vosk-model-de-0.21.zip",
}
PIPER_STIMME = "de_DE-thorsten-medium"


def whisper() -> None:
    from faster_whisper import WhisperModel

    for groesse in ("base", "small"):
        print(f"faster-whisper {groesse} …", flush=True)
        WhisperModel(groesse, device="cpu", compute_type="int8", download_root=str(MODELLE / "whisper"))


def vosk(name: str) -> None:
    ziel = MODELLE / name
    if ziel.exists():
        return
    print(f"{name} …", flush=True)
    zip_pfad = MODELLE / f"{name}.zip"
    urllib.request.urlretrieve(VOSK[name], zip_pfad)
    with zipfile.ZipFile(zip_pfad) as z:
        wurzel = z.namelist()[0].split("/")[0]
        z.extractall(MODELLE)
    (MODELLE / wurzel).rename(ziel)
    zip_pfad.unlink()


def piper_stimme():
    from piper_tts import PiperVoice

    stimmen = MODELLE / "piper"
    modell = stimmen / f"{PIPER_STIMME}.onnx"
    if not modell.exists():
        print(f"Piper-Stimme {PIPER_STIMME} …", flush=True)
        stimmen.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-m", "piper.download_voices", PIPER_STIMME,
                        "--data-dir", str(stimmen)], check=True)
    return PiperVoice.load(str(modell))


def sprich(stimme, text: str, ziel) -> None:
    ziel.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ziel), "wb") as w:
        stimme.synthesize_wav(text, w)


def main() -> None:
    MODELLE.mkdir(parents=True, exist_ok=True)
    whisper()
    vosk("vosk-klein")
    if "--vosk-gross" in sys.argv:
        vosk("vosk-gross")
    stimme = piper_stimme()
    print("Jarvis-Rede und synthetische Sätze …", flush=True)
    sprich(stimme, REDE_TEXT, JARVIS_REDE)
    for satz in lade_saetze():
        sprich(stimme, satz.text, SYNTH / f"s{satz.nr}.wav")
    print("Vorbereitung fertig.")


if __name__ == "__main__":
    main()
