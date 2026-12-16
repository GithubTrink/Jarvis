"""SPIKE-040 – Erkennung schon während der Äußerung: Prototyp und Messung (Spike-venv von SPIKE-003, Wegwerf-Code).

  python inkrementell.py            # offline auf den Aufnahmen, ohne Netz und ohne Kosten

Drei Varianten je Äußerung (dieselben 20 Anfragen wie SPIKE-014, Variante haiku-warm+cache):
  referenz      faster-whisper wie bisher: jedes Stück auf 30 s aufgefüllt, Start nach dem Nachlauf
  kurzfenster   Encoder über 10 s statt 30 s (länger, wenn die Äußerung länger ist), Start nach dem Nachlauf
  inkrementell  Teildurchläufe je 1 s während der Äußerung; Schlussdurchlauf ab Pausenbeginn mit dem
                stabilen Anfang (LocalAgreement der letzten zwei Durchläufe, ohne letztes Wort) als Präfix
Gesamtzeit = Erkennung bereit (frühestens Nachlauf bestätigt) + Haiku erster Satz + Piper erster Satz
(gemessen in SPIKE-014 für dieselbe Äußerung, Stille am Anfang abgeschnitten) + Ausgabepuffer.
Ergebnis: docs/spikes/SPIKE-040-inkrementell.md und .csv
"""
import csv
import math
import statistics
import sys
import time
from pathlib import Path

import numpy as np

SPIKE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SPIKE_DIR.parent / "SPIKE-003"))
from gemeinsam import AUFNAHMEN, MODELLE, RATE, lade_saetze, wortfehler  # noqa: E402

ERGEBNISSE = SPIKE_DIR.parent.parent / "docs" / "spikes"
STEUER_PROMPT = "Jarvis, Mute, Stopp, Jarvis weiter, kürzer, ausführlicher."
NACHLAUF_S = 0.30
VAD_BLOCK_S = 0.032
PAUSE_ERKANNT_S = 0.10       # Annahme: so lange nach Sprechende meldet die VAD den Pausenbeginn
TEIL_ABSTAND_S = 1.0         # Teildurchlauf je Sekunde Sprache
AUSGABE_PUFFER_S = 0.05      # Annahme wie SPIKE-014
FRAMES_JE_S = 100            # Mel-Frames je Sekunde (Hop 160 bei 16 kHz)
FENSTER_MIN_S = 10           # kürzere Fenster verschlechtern die Erkennung deutlich (8 s: 22 %, Länge+1 s: 43 % Wortfehler)


class Erkenner:
    def __init__(self) -> None:
        import ctranslate2
        from faster_whisper import WhisperModel
        from faster_whisper.tokenizer import Tokenizer

        self.ct2 = ctranslate2
        self.m = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=4,
                              download_root=str(MODELLE / "whisper"))
        self.tok = Tokenizer(self.m.hf_tokenizer, True, task="transcribe", language="de")
        self.vorspann = [self.tok.sot_prev] + self.tok.encode(" " + STEUER_PROMPT)

    def referenz(self, audio) -> str:
        seg, _ = self.m.transcribe(audio, language="de", beam_size=1, condition_on_previous_text=False,
                                   vad_filter=False, initial_prompt=STEUER_PROMPT)
        return " ".join(s.text.strip() for s in seg).strip()

    def kurz(self, audio, praefix: str = "") -> str:
        """Encoder nur über die tatsächliche Länge; optional mit festem Textanfang (Präfix)."""
        sek = min(30, max(FENSTER_MIN_S, math.ceil(len(audio) / RATE) + 1))
        audio = np.pad(audio, (0, max(0, sek * RATE - len(audio))))     # echte Stille statt Null-Merkmalen
        n = sek * FRAMES_JE_S
        f = self.m.feature_extractor(audio)[:, :n].astype(np.float32)
        prompt = self.vorspann + list(self.tok.sot_sequence) + [self.tok.no_timestamps]
        if praefix:
            prompt += self.tok.encode(" " + praefix.strip())
        res = self.m.model.generate(self.ct2.StorageView.from_array(np.ascontiguousarray(f[None])), [prompt],
                                    beam_size=1, max_length=len(prompt) + 8 * sek + 10, suppress_blank=True,
                                    suppress_tokens=[-1], no_repeat_ngram_size=0)
        # CTranslate2 liefert den Präfix als Teil der Ausgabe mit zurück
        return self.tok.decode([t for t in res[0].sequences_ids[0] if t < self.tok.eot]).strip()


def gemeinsamer_anfang(a: str, b: str) -> list[str]:
    wa, wb, out = a.split(), b.split(), []
    for x, y in zip(wa, wb, strict=False):
        if x != y:
            break
        out.append(x)
    return out


def sprachbereich(audio) -> tuple[int, int]:
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    opt = VadOptions(min_speech_duration_ms=250, min_silence_duration_ms=int(NACHLAUF_S * 1000), speech_pad_ms=100)
    ts = get_speech_timestamps(audio, opt)
    return ts[0]["start"], ts[-1]["end"]


def gemessen(dauer_fn):
    t = time.perf_counter()
    erg = dauer_fn()
    return erg, time.perf_counter() - t


def p90(werte):
    w = sorted(werte)
    return w[max(0, math.ceil(0.9 * len(w)) - 1)]


def inkrementell(e: "Erkenner", rede) -> tuple[str, float, float, list[float], list[str]]:
    """Teildurchläufe je TEIL_ABSTAND_S während der Äußerung, dann Schlussdurchlauf mit stabilem Präfix.

    Rückgabe: (Text, Dauer Schlussdurchlauf, Start des Schlussdurchlaufs relativ zum Sprechende,
    Dauern der Teildurchläufe, stabiler Wortanfang). Zeitachse simuliert: ein noch laufender
    Teildurchlauf verzögert den nächsten bzw. den Schlussdurchlauf.
    """
    dauer = len(rede) / RATE
    teile, t_teile, letzter_ende, k = [], [], 0.0, 1
    while k * TEIL_ABSTAND_S < dauer:
        start = max(k * TEIL_ABSTAND_S, letzter_ende)
        if start >= dauer:
            break
        txt, d = gemessen(lambda n=int(start * RATE): e.kurz(rede[:n]))
        teile.append(txt)
        t_teile.append(d)
        letzter_ende = start + d
        k += 1
    stabil = gemeinsamer_anfang(teile[-2], teile[-1]) if len(teile) >= 2 else []
    txt, t_ink = gemessen(lambda p=" ".join(stabil[:-1]): e.kurz(rede, p))
    return txt, t_ink, max(dauer + PAUSE_ERKANNT_S, letzter_ende) - dauer, t_teile, stabil


def main() -> None:
    from messung import lade_audio

    saetze = {s.nr: s for s in lade_saetze()}
    zeilen = [z for z in csv.DictReader(open(ERGEBNISSE / "SPIKE-014-messung.csv", encoding="utf-8"))
              if z["variante"] == "haiku-warm+cache"]
    e = Erkenner()
    e.kurz(np.zeros(RATE, dtype=np.float32))  # aufwärmen
    erg = []
    for z in zeilen:
        nr = z["nr"]
        a = lade_audio(AUFNAHMEN / f"s{nr}.wav")
        s0, s1 = sprachbereich(a)
        rede = a[s0:s1]
        dauer = len(rede) / RATE
        ref_txt, t_ref = gemessen(lambda r=rede: e.referenz(r))
        kurz_txt, t_kurz = gemessen(lambda r=rede: e.kurz(r))
        ink_txt, t_ink, start_schluss, t_teile, stabil = inkrementell(e, rede)
        bestaetigt = NACHLAUF_S + VAD_BLOCK_S
        nach = float(z["t_erster_satz"]) + float(z["t_tts"]) + AUSGABE_PUFFER_S
        ref = saetze[nr].text
        erg.append({
            "nr": nr, "dauer_s": round(dauer, 2),
            "t_referenz": t_ref, "t_kurz": t_kurz, "t_inkr_schluss": t_ink,
            "t_teil_max": max(t_teile, default=0.0), "teile": len(t_teile), "praefix_woerter": len(stabil[:-1]) if stabil else 0,
            "wer_referenz": wortfehler(ref, ref_txt), "wer_kurz": wortfehler(ref, kurz_txt),
            "wer_inkr": wortfehler(ref, ink_txt),
            "gesamt_referenz": bestaetigt + t_ref + nach,
            "gesamt_kurz": bestaetigt + t_kurz + nach,
            "gesamt_inkr": max(bestaetigt, start_schluss + t_ink) + nach,
            "text_inkr": ink_txt,
        })
        print(f"{nr} {dauer:4.1f}s ref {t_ref:.2f} kurz {t_kurz:.2f} inkr {t_ink:.2f} (Präfix {erg[-1]['praefix_woerter']} W, "
              f"Teile max {erg[-1]['t_teil_max']:.2f}) | {ink_txt}", flush=True)
    schreibe(erg)


def schreibe(erg: list[dict]) -> None:
    def wer(k):
        f = sum(x[k][0] for x in erg)
        n = sum(x[k][1] for x in erg)
        return 100 * f / n

    zeilen = [
        "# SPIKE-040 – Erkennung während der Äußerung (Messung offline)", "",
        f"N = {len(erg)} Äußerungen (Anfragen aus SPIKE-014, haiku-warm+cache) · Nachlauf {int(NACHLAUF_S * 1000)} ms · "
        f"Pausenbeginn erkannt nach {PAUSE_ERKANNT_S} s (Annahme) · Haiku/Piper-Zeiten aus SPIKE-014, Stille abgeschnitten", "",
        "Zeiten in s, Median / P90.", "",
        "| Variante | Erkennung nach Satzende | Wortfehler % | gesamt Satzende → erste Silbe |",
        "|---|---|---|---|",
    ]
    for name, t, w, g in [("referenz (30 s)", "t_referenz", "wer_referenz", "gesamt_referenz"),
                          ("kurzfenster (10 s)", "t_kurz", "wer_kurz", "gesamt_kurz"),
                          ("inkrementell", "t_inkr_schluss", "wer_inkr", "gesamt_inkr")]:
        tv, gv = [x[t] for x in erg], [x[g] for x in erg]
        zeilen.append(f"| {name} | {statistics.median(tv):.2f} / {p90(tv):.2f} | {wer(w):.1f} | "
                      f"{statistics.median(gv):.2f} / {p90(gv):.2f} |")
    tm = [x["t_teil_max"] for x in erg]
    zeilen += ["", f"Teildurchläufe: längster je Äußerung Median {statistics.median(tm):.2f} s, Maximum {max(tm):.2f} s "
               f"(Echtzeit gehalten, wenn < {TEIL_ABSTAND_S} s); Präfix im Median "
               f"{statistics.median(x['praefix_woerter'] for x in erg)} Wörter.", ""]
    (ERGEBNISSE / "SPIKE-040-inkrementell.md").write_text("\n".join(zeilen), encoding="utf-8")
    with open(ERGEBNISSE / "SPIKE-040-inkrementell.csv", "w", newline="", encoding="utf-8") as f:
        felder = [k for k in erg[0] if k != "text_inkr"]
        w = csv.DictWriter(f, fieldnames=felder, extrasaction="ignore")
        w.writeheader()
        for x in erg:
            w.writerow({k: (f"{x[k][0]}/{x[k][1]}" if isinstance(x[k], tuple) else x[k]) for k in felder})
    print("\n".join(zeilen))


if __name__ == "__main__":
    main()
