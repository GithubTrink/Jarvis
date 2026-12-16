"""SPIKE-003 – Messung der Spracherkennung und Auswertung des Echo-Tests (läuft in der Spike-venv).

  python messung.py stt  [--quelle aufnahmen|synth] [--varianten whisper-base,whisper-small,vosk-klein] [--wdh N]
  python messung.py echo

Gemeinsamer Kern, je Variante ein Adapter (Profil agent-system: austauschbare Adapter, N ≥ 10).
Jede Variante läuft in einem eigenen Prozess, damit RAM und CPU sauber getrennt gemessen werden.
Ergebnisse: docs/spikes/SPIKE-003-messung-<quelle>.md und .csv bzw. SPIKE-003-echo.md
"""
import argparse
import csv
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

from gemeinsam import AUFNAHMEN, ECHO, MODELLE, RATE, SPIKE_DIR, SYNTH, begriff_treffer, lade_saetze, wortfehler

ERGEBNISSE = SPIKE_DIR.parent.parent / "docs" / "spikes"
VARIANTEN = ["whisper-base", "whisper-base+prompt", "whisper-small", "whisper-small+prompt", "vosk-klein"]
# „+prompt“: Steuerworte als Vorgabe (initial_prompt), wie Jarvis sie im Betrieb mitgeben würde
PROMPT = "Jarvis, Mute, Stopp, Jarvis weiter, kürzer, ausführlicher."
CHUNK_S = 0.2  # Paketgröße beim simulierten Streaming


def lade_audio(pfad: Path):
    """WAV über ffmpeg als float32, mono, 16 kHz (faster-whispers PyAV-Pfad passt nicht zu PyAV 15)."""
    import numpy as np

    roh = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(pfad), "-f", "s16le",
                          "-ac", "1", "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(roh, "<i2").astype(np.float32) / 32768.0


# ── Adapter ─────────────────────────────────────────────────────────────────
class WhisperAdapter:
    """faster-whisper auf der CPU, int8. Latenz = Zeit vom Satzende bis zum Text."""

    def __init__(self, groesse: str, prompt: str | None = None) -> None:
        from faster_whisper import WhisperModel

        self.prompt = prompt

        self.modell = WhisperModel(groesse, device="cpu", compute_type="int8", cpu_threads=4,
                                   download_root=str(MODELLE / "whisper"))

    def erkenne(self, audio) -> tuple[str, float]:
        t = time.perf_counter()
        segmente, _ = self.modell.transcribe(audio, language="de", beam_size=1,
                                             condition_on_previous_text=False, vad_filter=False,
                                             initial_prompt=self.prompt)
        text = " ".join(s.text.strip() for s in segmente)
        return text, time.perf_counter() - t


class VoskAdapter:
    """Vosk streamend. Simuliert Echtzeit: Pakete kommen alle 0,2 s; Latenz = Rückstau + Abschluss."""

    def __init__(self, name: str) -> None:
        import vosk

        vosk.SetLogLevel(-1)
        self.modell = vosk.Model(str(MODELLE / name))

    def erkenne(self, audio) -> tuple[str, float]:
        import numpy as np
        import vosk

        rec = vosk.KaldiRecognizer(self.modell, RATE)
        pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
        schritt = int(RATE * CHUNK_S) * 2
        rueckstau = 0.0
        for i in range(0, len(pcm), schritt):
            t = time.perf_counter()
            rec.AcceptWaveform(pcm[i:i + schritt])
            rueckstau = max(0.0, rueckstau + time.perf_counter() - t - CHUNK_S)
        t = time.perf_counter()
        text = json.loads(rec.FinalResult()).get("text", "")
        return text, rueckstau + time.perf_counter() - t


def baue_adapter(variante: str):
    if variante.startswith("whisper-"):
        groesse, _, zusatz = variante.split("-", 1)[1].partition("+")
        return WhisperAdapter(groesse, PROMPT if zusatz == "prompt" else None)
    if variante.startswith("vosk-"):
        return VoskAdapter(variante)
    raise SystemExit(f"Unbekannte Variante: {variante}")


# ── Messung einer Variante (eigener Prozess) ────────────────────────────────
def miss_variante(variante: str, quelle: Path, wdh: int) -> dict:
    import psutil

    proz = psutil.Process()
    t = time.perf_counter()
    adapter = baue_adapter(variante)
    ladezeit = time.perf_counter() - t
    saetze = [s for s in lade_saetze() if (quelle / f"s{s.nr}.wav").exists()]
    if not saetze:
        raise SystemExit(f"Keine Aufnahmen in {quelle}")
    adapter.erkenne(lade_audio(quelle / f"s{saetze[0].nr}.wav"))  # Aufwärmen, zählt nicht
    ram_spitze = proz.memory_info().rss
    zeilen = []
    for satz in saetze:
        audio = lade_audio(quelle / f"s{satz.nr}.wav")
        latenzen, cpu_last = [], []
        for _ in range(wdh):
            c0, w0 = proz.cpu_times(), time.perf_counter()
            text, latenz = adapter.erkenne(audio)
            c1, w1 = proz.cpu_times(), time.perf_counter()
            latenzen.append(latenz)
            cpu_last.append((c1.user + c1.system - c0.user - c0.system) / max(w1 - w0, 1e-6))
            ram_spitze = max(ram_spitze, proz.memory_info().rss)
        fehler, woerter = wortfehler(satz.text, text)
        zeilen.append({
            "variante": variante, "satz": satz.nr, "dauer_s": round(len(audio) / RATE, 2),
            "latenz_s": round(statistics.median(latenzen), 3), "cpu_kerne": round(statistics.mean(cpu_last), 2),
            "fehler": fehler, "woerter": woerter,
            "begriffe": len(satz.begriffe), "begriffe_ok": begriff_treffer(satz.begriffe, text),
            "referenz": satz.text, "erkannt": text,
        })
    return {"variante": variante, "ladezeit_s": round(ladezeit, 2),
            "ram_mb": round(ram_spitze / 2**20), "zeilen": zeilen}


# ── Zusammenfassung ─────────────────────────────────────────────────────────
def zusammenfassung(ergebnis: dict) -> dict:
    z = ergebnis["zeilen"]
    lat = sorted(r["latenz_s"] for r in z)
    p90 = lat[min(len(lat) - 1, round(0.9 * (len(lat) - 1)))]
    befehle = [r for r in z if int(r["satz"]) <= 5]
    begriffe = sum(r["begriffe"] for r in z)
    return {
        "Variante": ergebnis["variante"],
        "N": len(z),
        "Latenz Median s": f"{statistics.median(lat):.2f}",
        "Latenz P90 s": f"{p90:.2f}",
        "Latenz max s": f"{lat[-1]:.2f}",
        "WER %": f"{100 * sum(r['fehler'] for r in z) / max(1, sum(r['woerter'] for r in z)):.1f}",
        "Befehle richtig": f"{sum(1 for r in befehle if r['fehler'] == 0)}/{len(befehle)}",
        "Fachbegriffe": f"{sum(r['begriffe_ok'] for r in z)}/{begriffe}",
        "CPU Kerne": f"{statistics.mean(r['cpu_kerne'] for r in z):.1f}",
        "RAM MB": ergebnis["ram_mb"],
        "Laden s": ergebnis["ladezeit_s"],
    }


def tabelle(zeilen: list[dict]) -> str:
    kopf = list(zeilen[0])
    out = ["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)]
    out += ["| " + " | ".join(str(z[k]).replace("|", "/") for k in kopf) + " |" for z in zeilen]
    return "\n".join(out)


def cmd_stt(args) -> None:
    quelle = {"aufnahmen": AUFNAHMEN, "synth": SYNTH}[args.quelle]
    ergebnisse = []
    for v in args.varianten.split(","):
        print(f"Messe {v} …", flush=True)
        p = subprocess.run([sys.executable, __file__, "_einzeln", v, str(quelle), str(args.wdh)],
                           capture_output=True, text=True, check=False)
        if p.returncode:
            print(p.stderr[-2000:], file=sys.stderr)
            raise SystemExit(f"{v} fehlgeschlagen")
        ergebnisse.append(json.loads(p.stdout.strip().splitlines()[-1]))
    ERGEBNISSE.mkdir(parents=True, exist_ok=True)
    name = f"SPIKE-003-messung-{args.quelle}"
    alle = [r for e in ergebnisse for r in e["zeilen"]]
    with open(ERGEBNISSE / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(alle[0]))
        w.writeheader()
        w.writerows(alle)
    zus = [zusammenfassung(e) for e in ergebnisse]
    md = [f"# SPIKE-003 – Messung ({args.quelle})", "",
          (f"Erzeugt von `spikes/SPIKE-003/messung.py` am {time.strftime('%Y-%m-%d %H:%M')} · "
           f"{len(alle) // max(1, len(ergebnisse))} Sätze je Variante · Wiederholungen je Satz: {args.wdh} · "
           "Latenz = Satzende bis Text (Vosk: simuliertes Streaming) · Rohdaten: "
           f"`{name}.csv`"), "", tabelle(zus), "", "## Einzelwerte", ""]
    for e in ergebnisse:
        md += [f"### {e['variante']}", "",
               tabelle([{k: r[k] for k in ("satz", "latenz_s", "fehler", "woerter", "begriffe_ok", "erkannt")}
                        for r in e["zeilen"]]), ""]
    (ERGEBNISSE / f"{name}.md").write_text("\n".join(md), encoding="utf-8")
    print(tabelle(zus))
    print(f"\nBericht: {ERGEBNISSE / (name + '.md')}")


# ── Echo-Auswertung ─────────────────────────────────────────────────────────
def cmd_echo(_args) -> None:
    import numpy as np
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    meta = json.loads((ECHO / "meta.json").read_text(encoding="utf-8"))
    stt = WhisperAdapter("base")
    zeilen = []
    for lauf in meta["laeufe"]:
        audio = lade_audio(ECHO / lauf["datei"])
        a, b = lauf["rede_start_s"], lauf["rede_start_s"] + lauf["rede_dauer_s"]
        rede = audio[int(a * RATE):int(b * RATE)]
        pegel = 20 * np.log10(np.sqrt(np.mean(rede**2)) + 1e-9)
        segmente = get_speech_timestamps(audio, VadOptions(min_speech_duration_ms=250))
        sprache = [(s["start"] / RATE, s["end"] / RATE) for s in segmente]
        if lauf["stopp"]:
            j = lauf["jetzt_s"]
            fremd = [s for s in sprache if s[1] > a and s[0] < b and not (j - 0.5 <= s[0] <= j + 3)]  # Nutzer beginnt nach JETZT
            fenster = audio[int(max(0, j - 0.3) * RATE):int((j + 3) * RATE)]
            text, _ = stt.erkenne(fenster)
            erkannt = "ja" if "stopp" in text.lower() or "stop" in text.lower() else "nein"
        else:
            fremd = [s for s in sprache if s[1] > a and s[0] < b]
            text, erkannt = "", "–"
        zeilen.append({
            "Lauf": lauf["datei"].removesuffix(".wav"),
            "Pegel während Rede dBFS": f"{pegel:.1f}",
            "Fehlauslösungen (VAD)": len(fremd),
            "Fehl-Sprache s": f"{sum(e - s for s, e in fremd):.1f}",
            "Fehlabschnitte s": ", ".join(f"{s:.1f}–{e:.1f}" for s, e in fremd) or "–",
            "»Stopp« erkannt": erkannt,
            "Text im Stopp-Fenster": text,
        })
    ERGEBNISSE.mkdir(parents=True, exist_ok=True)
    md = ["# SPIKE-003 – Echo-Test", "",
          f"Mikrofon `{meta['mikro']}` · Lautsprecher `{meta['lautsprecher']}` · aufgenommen {meta['zeit']}", "",
          ("Fehlauslösung = Sprache erkannt (Silero VAD), während nur Jarvis spricht – führt im Betrieb zur "
           "Selbstunterbrechung. Ziel: 0 mit Echo-Unterdrückung, »Stopp« trotzdem erkannt."), "",
          tabelle(zeilen)]
    (ERGEBNISSE / "SPIKE-003-echo.md").write_text("\n".join(md), encoding="utf-8")
    print(tabelle(zeilen))


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "_einzeln":
        print(json.dumps(miss_variante(sys.argv[2], Path(sys.argv[3]), int(sys.argv[4])), ensure_ascii=False))
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stt")
    s.add_argument("--quelle", choices=["aufnahmen", "synth"], default="aufnahmen")
    s.add_argument("--varianten", default=",".join(VARIANTEN))
    s.add_argument("--wdh", type=int, default=1)
    s.set_defaults(fn=cmd_stt)
    sub.add_parser("echo").set_defaults(fn=cmd_echo)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
