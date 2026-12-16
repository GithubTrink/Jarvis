"""SPIKE-003 – gemeinsame Bausteine: Pfade, Testsätze, Normalisierung, Wortfehlerrate."""
import os
import re
import wave
from dataclasses import dataclass
from pathlib import Path

SPIKE_DIR = Path(__file__).resolve().parent
DATEN = Path(os.environ.get("JARVIS_SPIKE_DATEN", Path.home() / ".local/share/jarvis-dev/spike-003"))
VENV = DATEN / "venv"
MODELLE = DATEN / "modelle"
AUFNAHMEN = DATEN / "aufnahmen"      # eigene Sätze über das Raummikrofon (nie einchecken)
ECHO = DATEN / "echo"                # Echo-Test
SYNTH = DATEN / "synth"              # Piper-Sätze für den Probelauf ohne Mikrofon
JARVIS_REDE = DATEN / "jarvis_rede.wav"
REDE_TEXT = (
    "Gern erkläre ich das ausführlicher. Ein Sprachmodell zerlegt den Text zuerst in kleine Stücke, "
    "sogenannte Token. Dann berechnet es Schritt für Schritt, welches Stück am wahrscheinlichsten folgt. "
    "Die Langfassung mit Beispielen siehst du gleich auf der Anzeige."
)
RATE = 16000


@dataclass
class Satz:
    """Ein Testsatz mit Referenztext und markierten Fachbegriffen."""

    nr: str
    text: str            # ohne Sternchen
    begriffe: list[str]  # englische Fachbegriffe


def lade_saetze(datei: Path = SPIKE_DIR / "saetze.txt") -> list[Satz]:
    """Liest saetze.txt (Kommentare mit #)."""
    saetze = []
    for zeile in datei.read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if not zeile or zeile.startswith("#"):
            continue
        nr, roh = zeile.split(" ", 1)
        saetze.append(Satz(nr, roh.replace("*", ""), re.findall(r"\*([^*]+)\*", roh)))
    return saetze


def normalisiere(text: str) -> list[str]:
    """Kleinschreibung, Satzzeichen weg, Bindestriche als Leerzeichen."""
    text = text.lower().replace("-", " ").replace("ß", "ss")
    text = re.sub(r"[^\w\s]", " ", text)
    return text.split()


def wortfehler(referenz: str, hypothese: str) -> tuple[int, int]:
    """(Fehler, Referenzwörter) nach Levenshtein auf Wortebene."""
    r, h = normalisiere(referenz), normalisiere(hypothese)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        vorher, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            alt = d[j]
            d[j] = min(d[j] + 1, d[j - 1] + 1, vorher + (r[i - 1] != h[j - 1]))
            vorher = alt
    return d[len(h)], len(r)


def begriff_treffer(begriffe: list[str], hypothese: str) -> int:
    """Anzahl der Fachbegriffe, die vollständig im erkannten Text stehen."""
    h = " ".join(normalisiere(hypothese))
    return sum(1 for b in begriffe if " ".join(normalisiere(b)) in h)


def wav_info(pfad: Path) -> tuple[float, int]:
    """(Dauer in s, Spitzenpegel 0..32767) einer 16-bit-WAV-Datei."""
    import array

    with wave.open(str(pfad), "rb") as w:
        n, rate, breite = w.getnframes(), w.getframerate(), w.getsampwidth()
        daten = w.readframes(n)
    if breite != 2 or not daten:
        return n / rate if rate else 0.0, 0
    a = array.array("h", daten)
    return n / rate, max(abs(min(a)), max(a))
