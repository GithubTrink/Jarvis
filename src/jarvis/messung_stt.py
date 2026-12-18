"""Messung der Spracherkennung mit Referenzsätzen (TASK-088): ``python -m jarvis.messung_stt``.

Zehn feste Sätze werden vorgelesen und gleichzeitig vom rohen Mikrofon und von der echo-bereinigten Quelle
aufgenommen. Beide Aufnahmen laufen durch Parakeet; je Quelle wird die Wortfehlerrate (WER) gegen den Referenzsatz
berechnet. Ergebnis: ``logs/messung/ergebnis.md`` und die Aufnahmen ``logs/messung/NN-roh.wav`` / ``NN-aec.wav``
(nicht versioniert, lokal). Kein Modellaufruf, keine Kosten, kein Netz.
"""

from __future__ import annotations

import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np

from jarvis.logdatei import standard_ordner

RATE = 16000
SAETZE = (
    "Jarvis, wie wird das Wetter morgen in Berlin?",
    "Stelle bitte einen Wecker auf sieben Uhr dreißig.",
    "Was ist die Hauptstadt von Australien?",
    "Erkläre mir kurz, wie eine Wärmepumpe funktioniert.",
    "Jarvis, stopp.",
    "Ich möchte mit dir ein wissenschaftliches Problem diskutieren.",
    "Wie viel ist siebzehn mal vierundzwanzig?",
    "Lies mir bitte die letzten drei Nachrichten vor.",
    "Kannst du mir ein Rezept für Spaghetti Carbonara vorschlagen?",
    "Die Aussagen werden immer abgeschnitten, das muss besser werden.",
)


def normalisiere(text: str) -> list[str]:
    """Kleinschreibung, ohne Satzzeichen; ß bleibt, Umlaute bleiben."""
    return re.sub(r"[^\wäöüß ]", " ", text.lower()).split()


def wortfehlerrate(referenz: str, erkannt: str) -> float:
    """(Ersetzungen + Einfügungen + Löschungen) / Wörter der Referenz, über die Levenshtein-Distanz der Wörter."""
    ref, hyp = normalisiere(referenz), normalisiere(erkannt)
    if not ref:
        return 0.0 if not hyp else 1.0
    zeile = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        neu = [i]
        for j, h in enumerate(hyp, 1):
            neu.append(min(zeile[j] + 1, neu[j - 1] + 1, zeile[j - 1] + (r != h)))
        zeile = neu
    return zeile[-1] / len(ref)


def _pactl(*args: str) -> str:
    return subprocess.run(["pactl", *args], capture_output=True, text=True, timeout=5, check=False).stdout


def rohe_quelle() -> str | None:
    """Erste echte Aufnahmequelle (kein Monitor, nicht die Echo-Quelle)."""
    for zeile in _pactl("list", "short", "sources").splitlines():
        teile = zeile.split("\t")
        if len(teile) > 1 and not teile[1].endswith(".monitor") and "echo-cancel" not in teile[1]:
            return teile[1]
    return None


def _aufnahme_starten(quelle: str, roh_datei: Path) -> subprocess.Popen:
    """``parec`` schreibt direkt in eine Datei (eine Pipe würde bei langen Sätzen volllaufen)."""
    ziel = roh_datei.open("wb")
    try:
        # kleine Latenz: parec liefert sonst nur 2-Sekunden-Blöcke, der Satzschluss ginge verloren
        befehl = ["parec", "-d", quelle, f"--rate={RATE}", "--channels=1", "--format=s16le", "--latency-msec=30"]
        return subprocess.Popen(befehl, stdout=ziel, stderr=subprocess.DEVNULL)
    finally:
        ziel.close()


def _warte_auf_daten(dateien: list[Path], frist_s: float = 6.0) -> bool:
    """Die Quelle ist im Ruhezustand und liefert erst nach etwa einer Sekunde; erst dann darf gesprochen werden."""
    ende = time.monotonic() + frist_s
    while time.monotonic() < ende:
        if all(d.exists() and d.stat().st_size >= 8000 for d in dateien):
            return True
        time.sleep(0.05)
    return False


def _aufnahme_beenden(prozess: subprocess.Popen, roh_datei: Path) -> np.ndarray:
    prozess.terminate()
    prozess.wait(3)
    roh = roh_datei.read_bytes()
    roh_datei.unlink()
    pcm = np.frombuffer(roh[: len(roh) // 2 * 2], dtype="<i2")
    return pcm.astype(np.float32) / 32767


def _speichere(pfad: Path, audio: np.ndarray) -> None:
    with wave.open(str(pfad), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


def _erkenner():
    from jarvis.app import PARAKEET_ORDNER, _daten_verzeichnis
    from jarvis.voice.stt_parakeet import ParakeetErkenner

    return ParakeetErkenner(_daten_verzeichnis() / PARAKEET_ORDNER)


def main() -> int:
    from jarvis.voice.audio_in import lade_echo_cancel

    if not lade_echo_cancel().ok:
        print("Die Echo-Unterdrückung (module-echo-cancel) läuft nicht und ließ sich nicht laden.")
        return 2
    roh = rohe_quelle()
    if roh is None:
        print("Keine rohe Aufnahmequelle gefunden (pactl list short sources).")
        return 2
    ordner = standard_ordner() / "messung" / time.strftime("%H%M%S")  # je Lauf ein Ordner
    ordner.mkdir(parents=True, exist_ok=True)
    pegel = _pactl("get-source-volume", roh).split("/")
    print(f"Eingangspegel des rohen Mikrofons: {pegel[1].strip() if len(pegel) > 1 else 'unbekannt'}")
    print(f"Quellen: roh = {roh} · bereinigt = echo-cancel-source\n"
          "Lies jeden Satz in normaler Lautstärke und Geschwindigkeit vor. Jarvis darf dabei nicht laufen.\n")
    aufnahmen: list[tuple[np.ndarray, np.ndarray]] = []
    for nr, satz in enumerate(SAETZE, 1):
        print(f"[{nr}/{len(SAETZE)}] {satz}")
        input("   Enter = Aufnahme starten … ")
        fa, fb = ordner / "tmp-roh.raw", ordner / "tmp-aec.raw"
        a, b = _aufnahme_starten(roh, fa), _aufnahme_starten("echo-cancel-source", fb)
        if not _warte_auf_daten([fa, fb]):
            print("   (Die Aufnahme liefert keine Daten – Mikrofon prüfen.)")
        input("   >>> JETZT SPRECHEN <<<  danach Enter = Satz beendet ")
        time.sleep(0.3)
        aufnahmen.append((_aufnahme_beenden(a, fa), _aufnahme_beenden(b, fb)))
        _speichere(ordner / f"{nr:02d}-roh.wav", aufnahmen[-1][0])
        _speichere(ordner / f"{nr:02d}-aec.wav", aufnahmen[-1][1])
    print("\nErkennung läuft …")
    erkenner = _erkenner()
    zeilen = ["# Messung Spracherkennung", "", "| Nr | Referenz | roh | WER roh | bereinigt | WER bereinigt |",
              "|---|---|---|---|---|---|"]
    summe = [0.0, 0.0]
    for nr, (satz, (a, b)) in enumerate(zip(SAETZE, aufnahmen, strict=True), 1):
        ta, tb = erkenner.erkenne(a), erkenner.erkenne(b)
        wa, wb = wortfehlerrate(satz, ta), wortfehlerrate(satz, tb)
        summe[0] += wa
        summe[1] += wb
        zeilen.append(f"| {nr} | {satz} | {ta} | {wa:.0%} | {tb} | {wb:.0%} |")
    n = len(SAETZE)
    zeilen += ["", f"**Mittlere WER:** roh {summe[0] / n:.1%} · echo-bereinigt {summe[1] / n:.1%} (Ziel ≤ 8 %)"]
    (ordner / "ergebnis.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print("\n".join(zeilen))
    print(f"\nErgebnis: {ordner / 'ergebnis.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
