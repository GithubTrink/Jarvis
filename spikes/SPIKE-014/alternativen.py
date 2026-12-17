"""SPIKE-044 – Zwei Alternativen zur Spracherkennung gegen whisper-base (Spike-venv, offline, ohne Kosten).

  python alternativen.py vorbereiten   # Modelle laden (≈ 7 GB) und für AVX2-CPUs quantisieren
  python alternativen.py messen [--varianten base,parakeet-de,parakeet-v3,turbo-de]

Alternative 1: NVIDIA Parakeet TDT 0.6B v3 (Transducer, ONNX über onnx-asr) – deutsche Nachschulung primeLine
               und mehrsprachiges Grundmodell.
Alternative 2: Whisper large-v3-turbo, deutsch nachtrainiert (primeLine), im faster-whisper-Stack.
Vergleich: whisper-base wie SPIKE-040/041 (10-s-Fenster, Teildurchläufe, Präfix).

Jede Variante mit ihren Optimierungen (Ergebnisse der Vorversuche im Bericht):
- Parakeet: int8 selbst quantisiert mit U8U8 (die veröffentlichten int8-Dateien nutzen U8S8 und liefern auf
  CPUs ohne VNNI leeren Text), 0,3 s Stille an beiden Rändern, Vorab-Erkennung an Sprechpausen während der
  Äußerung, Abgleich der Steuerworte bei kurzen Äußerungen.
- Whisper-turbo: Fenster 5 s (statt 30 s), Ausgabelänge nach Sprechdauer begrenzt, Wiederholungen abgeschnitten,
  Steuerwort-Vorgabe wie whisper-base; Teildurchläufe bringen nichts (der Encoder kostet, nicht der Decoder).
Messgröße Zeit: Wartezeit vom Sprechende bis zum fertigen Text, simulierte Zeitachse wie SPIKE-040
(VAD meldet die Pause nach 0,1 s; ein Rechenstrang). Die Rechnerlast schwankt: Zeiten nur innerhalb eines Laufs
vergleichen. Ergebnis: docs/spikes/SPIKE-044-alternativen.md und .csv
"""
import argparse
import csv
import difflib
import math
import os
import re
import shutil
import statistics
import sys
import time
from pathlib import Path

import numpy as np

SPIKE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SPIKE_DIR.parent / "SPIKE-003"))
import inkrementell as ik  # noqa: E402
from gemeinsam import AUFNAHMEN, MODELLE, RATE, begriff_treffer, lade_saetze, normalisiere, wortfehler  # noqa: E402

ERGEBNISSE = SPIKE_DIR.parent.parent / "docs" / "spikes"
SATZDATEIEN = [SPIKE_DIR.parent / "SPIKE-003" / "saetze.txt", SPIKE_DIR.parent / "SPIKE-003" / "saetze-2.txt"]
ZAHLENSAETZE = {"09", "14", "18", "46", "47", "48"}
STEUERWORTE = ["jarvis", "mute", "stopp", "weiter", "kürzer", "ausführlicher"]
RAND_S = 0.3                  # Stille an beiden Rändern (Parakeet)
MIN_PAUSE_MS = 200            # Schnitt nur an Sprechpausen ab dieser Länge
MIN_STUECK_S = 2.0            # und nur, wenn das Stück seit dem letzten Schnitt so lang ist
TURBO_FENSTER_S = 5
LANG_PAUSE_S = 0.25           # lange Äußerungen: zwei Fragen mit kurzer Pause verbunden
PAARE = [("06", "07"), ("08", "10"), ("11", "12"), ("13", "15"), ("16", "17"), ("19", "20"), ("07", "16"), ("10", "15"),
         ("26", "27"), ("30", "35"), ("40", "44")]

QUELLEN = {  # Ordner: (Hugging-Face-Repository, Dateien)
    "parakeet-primeline-fp32": ("OpenVoiceOS-Model-Exports/primeline-parakeet-onnx",
                                ["encoder-model.onnx", "encoder-model.onnx.data", "decoder_joint-model.onnx",
                                 "vocab.txt", "config.json"]),
    "parakeet-v3-fp32": ("istupakov/parakeet-tdt-0.6b-v3-onnx",
                         ["encoder-model.onnx", "encoder-model.onnx.data", "decoder_joint-model.onnx",
                          "vocab.txt", "config.json"]),
    "whisper-turbo-de": ("jimmymeister/whisper-large-v3-turbo-german-ct2", None),
}


# ── Vorbereitung ─────────────────────────────────────────────────────────────

def vorbereiten() -> None:
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")   # Xet-Übertragung blieb im Spike hängen
    from huggingface_hub import snapshot_download
    from onnxruntime.quantization import QuantType, quantize_dynamic
    for ordner, (repo, dateien) in QUELLEN.items():
        print("lade", repo, flush=True)
        snapshot_download(repo, local_dir=MODELLE / ordner, allow_patterns=dateien)
    for name in ["parakeet-primeline", "parakeet-v3"]:
        src, dst = MODELLE / f"{name}-fp32", MODELLE / f"{name}-u8"
        dst.mkdir(exist_ok=True)
        for f in ["config.json", "vocab.txt"]:
            shutil.copy(src / f, dst / f)
        for teil in ["decoder_joint-model", "encoder-model"]:
            quantize_dynamic(str(src / f"{teil}.onnx"), str(dst / f"{teil}.int8.onnx"), weight_type=QuantType.QUInt8,
                             per_channel=False, op_types_to_quantize=["MatMul", "Gemm"])
        print("quantisiert", dst, flush=True)


# ── Erkenner ─────────────────────────────────────────────────────────────────

def steuerwort_abgleich(text: str) -> str:
    """Kurze Äußerung (≤ 4 Wörter): Wörter, die einem Steuerwort ähneln, auf dieses setzen („Javis“ → „jarvis“)."""
    woerter = normalisiere(text)
    if not woerter or len(woerter) > 4:
        return text
    out = [(difflib.get_close_matches(w, STEUERWORTE, n=1, cutoff=0.75) or [w])[0] for w in woerter]
    return " ".join(out)


def ohne_wiederholung(text: str, max_n: int = 8) -> str:
    """Whisper wiederholt bei kurzen Fenstern Satz oder Wortgruppen; nur das erste Vorkommen bleibt."""
    w = text.split()
    norm = [re.sub(r"[^\w]", "", x.lower()) for x in w]
    for k in range(2, len(w)):                          # Satz beginnt erneut (auch abgebrochen)
        rest = norm[k:]
        if len(rest) >= 2 and norm[:len(rest)] == rest:
            return " ".join(w[:k]).rstrip(",;")
    for i in range(len(w)):                             # direkt wiederholte Wortgruppe
        for n in range(1, max_n + 1):
            if i + 2 * n <= len(w) and norm[i:i + n] == norm[i + n:i + 2 * n]:
                return " ".join(w[:i + n]).rstrip(",;")
    return text


class Parakeet:
    def __init__(self, ordner: str, threads: int = 4) -> None:
        import onnx_asr
        import onnxruntime as rt
        so = rt.SessionOptions()
        so.intra_op_num_threads = threads
        so.inter_op_num_threads = 1
        self.m = onnx_asr.load_model("nemo-parakeet-tdt-0.6b-v3", str(MODELLE / ordner), quantization="int8",
                                     sess_options=so)
        self.erkenne(np.zeros(RATE, dtype=np.float32))  # aufwärmen

    def erkenne(self, stueck) -> str:
        z = np.zeros(int(RAND_S * RATE), dtype=np.float32)
        return self.m.recognize(np.concatenate([z, stueck, z]))

    def schnitte(self, audio) -> list[int]:
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        ts = get_speech_timestamps(audio, VadOptions(min_speech_duration_ms=100, min_silence_duration_ms=MIN_PAUSE_MS,
                                                     speech_pad_ms=30))
        out, letzter = [], 0
        for a, b in zip(ts, ts[1:], strict=False):
            mitte = (a["end"] + b["start"]) // 2
            if (mitte - letzter) / RATE >= MIN_STUECK_S and (len(audio) - mitte) / RATE >= 0.5:
                out.append(mitte)
                letzter = mitte
        return out

    def lauf(self, rede) -> tuple[str, float, int]:
        """(Text, Wartezeit nach Sprechende, Stücke): fertige Stücke werden schon während der Äußerung erkannt."""
        grenzen = [0] + self.schnitte(rede) + [len(rede)]
        frei, texte = 0.0, []
        for a, b in zip(grenzen, grenzen[1:], strict=False):
            start = max(b / RATE + ik.PAUSE_ERKANNT_S, frei)
            t = time.perf_counter()
            texte.append(self.erkenne(rede[a:b]))
            frei = start + time.perf_counter() - t
        return " ".join(t for t in texte if t), frei - len(rede) / RATE, len(grenzen) - 1


class WhisperBase:
    """Stand SPIKE-040/041: 10-s-Fenster, Teildurchläufe je Sekunde, Schlussdurchlauf mit stabilem Präfix."""

    def __init__(self) -> None:
        self.e = ik.Erkenner()
        self.e.kurz(np.zeros(RATE, dtype=np.float32))

    def lauf(self, rede) -> tuple[str, float, int]:
        ik.FENSTER_MIN_S = 10
        txt, t_schluss, start_schluss, t_teile, _ = ik.inkrementell(self.e, rede)
        return txt, start_schluss + t_schluss, len(t_teile) + 1


class WhisperTurboDe(ik.Erkenner):
    def __init__(self) -> None:  # noqa: D107 – wie ik.Erkenner, anderes Modell
        import ctranslate2
        from faster_whisper import WhisperModel
        from faster_whisper.tokenizer import Tokenizer
        self.ct2 = ctranslate2
        self.m = WhisperModel(str(MODELLE / "whisper-turbo-de"), device="cpu", compute_type="int8", cpu_threads=4)
        self.tok = Tokenizer(self.m.hf_tokenizer, True, task="transcribe", language="de")
        self.vorspann = [self.tok.sot_prev] + self.tok.encode(" " + ik.STEUER_PROMPT)
        self.erkenne(np.zeros(RATE, dtype=np.float32))

    def erkenne(self, audio, fenster_s: int = TURBO_FENSTER_S) -> str:
        dauer = len(audio) / RATE
        sek = min(30, max(fenster_s, math.ceil(dauer) + 1))
        audio = np.pad(audio, (0, max(0, sek * RATE - len(audio))))
        f = self.m.feature_extractor(audio)[:, :sek * ik.FRAMES_JE_S].astype(np.float32)
        prompt = self.vorspann + list(self.tok.sot_sequence) + [self.tok.no_timestamps]
        res = self.m.model.generate(self.ct2.StorageView.from_array(np.ascontiguousarray(f[None])), [prompt],
                                    beam_size=1, max_length=len(prompt) + int(6 * dauer) + 6, suppress_blank=True,
                                    suppress_tokens=[-1], no_repeat_ngram_size=0)
        return ohne_wiederholung(self.tok.decode([t for t in res[0].sequences_ids[0] if t < self.tok.eot]).strip())

    def lauf(self, rede) -> tuple[str, float, int]:
        t = time.perf_counter()
        txt = self.erkenne(rede)
        return txt, ik.PAUSE_ERKANNT_S + time.perf_counter() - t, 1


VARIANTEN = {
    "base": ("whisper-base (heute)", WhisperBase),
    "parakeet-de": ("Parakeet TDT deutsch (primeLine)", lambda: Parakeet("parakeet-primeline-u8")),
    "parakeet-v3": ("Parakeet TDT v3 mehrsprachig", lambda: Parakeet("parakeet-v3-u8")),
    "turbo-de": (f"Whisper-turbo deutsch, {TURBO_FENSTER_S}-s-Fenster", WhisperTurboDe),
}


# ── Messung ──────────────────────────────────────────────────────────────────

def faelle() -> tuple[list[dict], list[str]]:
    saetze = [s for d in SATZDATEIEN if d.exists() for s in lade_saetze(d)]
    fehlt = [s.nr for s in saetze if not (AUFNAHMEN / f"s{s.nr}.wav").exists()]
    from messung import lade_audio
    rede, out = {}, []
    for s in saetze:
        if s.nr in fehlt:
            continue
        a = lade_audio(AUFNAHMEN / f"s{s.nr}.wav")
        s0, s1 = ik.sprachbereich(a)
        rede[s.nr] = a[s0:s1]
        out.append({"fall": s.nr, "art": "einzeln", "text": s.text, "begriffe": s.begriffe, "audio": rede[s.nr],
                    "zahl": s.nr in ZAHLENSAETZE})
    nach_nr = {s.nr: s for s in saetze}
    pause = np.zeros(int(LANG_PAUSE_S * RATE), dtype=np.float32)
    for a, b in PAARE:
        if a in rede and b in rede:
            out.append({"fall": f"{a}+{b}", "art": "lang", "text": nach_nr[a].text + " " + nach_nr[b].text,
                        "begriffe": nach_nr[a].begriffe + nach_nr[b].begriffe,
                        "audio": np.concatenate([rede[a], pause, rede[b]]), "zahl": False})
    return out, fehlt


def messen(varianten: list[str]) -> None:
    fl, fehlt = faelle()
    n_ein, n_lang = sum(f["art"] == "einzeln" for f in fl), sum(f["art"] == "lang" for f in fl)
    print(f"{n_ein} Aufnahmen, {n_lang} lange Äußerungen, "
          f"fehlen: {', '.join(fehlt) or 'keine'} · Load {os.getloadavg()[0]:.1f}", flush=True)
    zeilen = []
    for v in varianten:
        name, fabrik = VARIANTEN[v]
        erk = fabrik()
        for f in fl:
            roh, warten, stuecke = erk.lauf(f["audio"])
            txt = steuerwort_abgleich(roh)          # für alle gleich (whisper kennt die Worte zusätzlich per Vorgabe)
            fe_roh, _ = wortfehler(f["text"], roh)
            fe, wo = wortfehler(f["text"], txt)
            zeilen.append({"variante": v, "fall": f["fall"], "art": f["art"], "zahl": f["zahl"],
                           "sprechdauer_s": round(len(f["audio"]) / RATE, 2), "warten_s": round(warten, 3),
                           "stuecke": stuecke, "fehler_roh": fe_roh, "fehler": fe, "woerter": wo,
                           "begriffe": len(f["begriffe"]),
                           "treffer": begriff_treffer(f["begriffe"], txt), "text": txt})
        print(f"  {name} fertig · Load {os.getloadavg()[0]:.1f}", flush=True)
        del erk
    schreibe(zeilen, varianten, fehlt)


def quote(zz: list[dict]) -> str:
    w = sum(z["woerter"] for z in zz)
    f = sum(z["fehler"] for z in zz)
    return f"{100 * f / w:.1f} % ({f}/{w})" if w else "–"


def p90(werte: list[float]) -> float:
    w = sorted(werte)
    return w[max(0, math.ceil(0.9 * len(w)) - 1)]


def schreibe(zeilen: list[dict], varianten: list[str], fehlt: list[str]) -> None:
    n_ein = len({z["fall"] for z in zeilen if z["art"] == "einzeln"})
    md = ["# SPIKE-044 – Alternativen zur Spracherkennung: Messung", "",
          f"Aufnahmen: {n_ein} · fehlen: {', '.join(fehlt) or 'keine'}"
          f" · Load am Ende {os.getloadavg()[0]:.1f} (Zeiten nur innerhalb dieses Laufs vergleichen)", "",
          "Wortfehler ohne Zahlensätze. Warten = Sprechende bis fertiger Text "
          "(inkl. 0,1 s bis die VAD die Pause meldet).",
          "Lange Äußerungen: je zwei Fragen mit 0,25 s Pause verbunden.", "",
          "| Variante | WER einzeln | ohne Steuerwort-Abgleich | Begriffe | WER Befehle | WER lang "
          "| Warten Median | Warten P90 | Warten lang Median |",
          "|---|---|---|---|---|---|---|---|---|"]
    for v in varianten:
        zz = [z for z in zeilen if z["variante"] == v]
        ein = [z for z in zz if z["art"] == "einzeln"]
        lang = [z for z in zz if z["art"] == "lang"]
        ohne = [z for z in ein if not z["zahl"]]
        roh = [{**z, "fehler": z["fehler_roh"]} for z in ohne]
        lang_med = f"{statistics.median(z['warten_s'] for z in lang):.2f}" if lang else "–"
        md.append(f"| {VARIANTEN[v][0]} | {quote(ohne)} | {quote(roh)} | "
                  f"{sum(z['treffer'] for z in ein)}/{sum(z['begriffe'] for z in ein)} | "
                  f"{quote([z for z in ein if z['woerter'] <= 3])} | {quote(lang)} | "
                  f"{statistics.median(z['warten_s'] for z in ein):.2f} | {p90([z['warten_s'] for z in ein]):.2f} | "
                  f"{lang_med} |")
    for v in varianten:
        md += ["", f"## Abweichungen {VARIANTEN[v][0]}", "", "| Fall | Fehler | erkannt |", "|---|---|---|"]
        md += [f"| {z['fall']} | {z['fehler']}/{z['woerter']} | {z['text']} |"
               for z in zeilen if z["variante"] == v and z["fehler"] and not z["zahl"]]
    text = "\n".join(md) + "\n"
    (ERGEBNISSE / "SPIKE-044-alternativen.md").write_text(text, encoding="utf-8")
    with open(ERGEBNISSE / "SPIKE-044-alternativen.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(zeilen[0]))
        w.writeheader()
        w.writerows(zeilen)
    print(text)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("befehl", choices=["vorbereiten", "messen"])
    ap.add_argument("--varianten", default=",".join(VARIANTEN))
    args = ap.parse_args()
    if args.befehl == "vorbereiten":
        vorbereiten()
    else:
        messen(args.varianten.split(","))


if __name__ == "__main__":
    main()
