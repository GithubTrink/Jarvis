"""SPIKE-043 – Erkennungsgüte je Fenstergröße auf allen Aufnahmen (Spike-venv, offline, ohne Kosten).

  python guete.py [--fenster 10,20,30]

Misst für saetze.txt (01–20) und saetze-2.txt (21–50) je Fenstergröße den Schlussdurchlauf der
inkrementellen Erkennung (SPIKE-040): Wortfehlerrate ohne Zahlensätze, Fachbegriffe, Zeit (nur relativ,
die Rechnerlast schwankt). Fehlende Aufnahmen werden übersprungen und gemeldet.
Ergebnis: docs/spikes/SPIKE-043-guete.md und .csv (Bezug SWR-VOICE-002: ≤ 15 % und ≥ 10 von 14 Fachbegriffen
auf dem ursprünglichen Satz; hier zusätzlich auf allen 50).
"""
import argparse
import csv
import os
import statistics
import sys
import time
from pathlib import Path

import numpy as np

SPIKE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SPIKE_DIR.parent / "SPIKE-003"))
import inkrementell as ik  # noqa: E402
from gemeinsam import AUFNAHMEN, RATE, lade_saetze, wortfehler  # noqa: E402
from messung import lade_audio  # noqa: E402

ERGEBNISSE = SPIKE_DIR.parent.parent / "docs" / "spikes"
SATZDATEIEN = [SPIKE_DIR.parent / "SPIKE-003" / "saetze.txt", SPIKE_DIR.parent / "SPIKE-003" / "saetze-2.txt"]
ZAHLENSAETZE = {"09", "14", "18", "46", "47", "48"}
BEFEHLE = {"01", "02", "03", "04", "05", "21", "22", "23", "24", "25"}


def gruppe(nr: str) -> str:
    return "Zahl" if nr in ZAHLENSAETZE else "Befehl" if nr in BEFEHLE else "Frage"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fenster", default="10,20,30")
    fenster = [int(x) for x in ap.parse_args().fenster.split(",")]
    saetze = [s for d in SATZDATEIEN if d.exists() for s in lade_saetze(d)]
    fehlt = [s.nr for s in saetze if not (AUFNAHMEN / f"s{s.nr}.wav").exists()]
    saetze = [s for s in saetze if s.nr not in fehlt]
    print(f"{len(saetze)} Aufnahmen, fehlen: {', '.join(fehlt) or 'keine'} · Load {os.getloadavg()[0]:.1f}", flush=True)
    e = ik.Erkenner()
    e.kurz(np.zeros(RATE, dtype=np.float32))
    rede = {}
    for s in saetze:
        a = lade_audio(AUFNAHMEN / f"s{s.nr}.wav")
        s0, s1 = ik.sprachbereich(a)
        rede[s.nr] = a[s0:s1]
    zeilen = []
    for f in fenster:
        ik.FENSTER_MIN_S = f
        for s in saetze:
            t = time.perf_counter()
            text = e.kurz(rede[s.nr])
            dauer = time.perf_counter() - t
            fe, wo = wortfehler(s.text, text)
            treffer = sum(b.lower() in text.lower() for b in s.begriffe)
            zeilen.append({"fenster_s": f, "nr": s.nr, "gruppe": gruppe(s.nr), "sprechdauer_s": round(len(rede[s.nr]) / RATE, 2),
                           "zeit_s": round(dauer, 3), "fehler": fe, "woerter": wo, "begriffe": len(s.begriffe),
                           "treffer": treffer, "text": text})
        print(f"  Fenster {f} s fertig", flush=True)
    schreibe(zeilen, fenster, fehlt)


def quote(zz: list[dict]) -> str:
    w = sum(z["woerter"] for z in zz)
    return f"{100 * sum(z['fehler'] for z in zz) / w:.1f} % ({sum(z['fehler'] for z in zz)}/{w})" if w else "–"


def schreibe(zeilen: list[dict], fenster: list[int], fehlt: list[str]) -> None:
    md = ["# SPIKE-043 – Erkennungsgüte je Fenstergröße", "",
          f"Aufnahmen: {len({z['nr'] for z in zeilen})} · fehlen: {', '.join(fehlt) or 'keine'} · Load {os.getloadavg()[0]:.1f} "
          "(Zeiten nur relativ vergleichen)", "",
          "Wortfehler ohne Zahlensätze (09, 14, 18, 46–48). SWR-VOICE-002: ≤ 15 % und ≥ 10 von 14 Fachbegriffen (Satz 01–20).", "",
          "| Fenster | Zeit Median | WER 01–20 | Begriffe 01–20 | WER alle | Begriffe alle | WER Befehle | WER Fragen |",
          "|---|---|---|---|---|---|---|---|"]
    for f in fenster:
        zz = [z for z in zeilen if z["fenster_s"] == f]
        alt = [z for z in zz if int(z["nr"]) <= 20]
        ohne = [z for z in zz if z["gruppe"] != "Zahl"]
        md.append(f"| {f} s | {statistics.median(z['zeit_s'] for z in zz):.2f} | "
                  f"{quote([z for z in alt if z['gruppe'] != 'Zahl'])} | {sum(z['treffer'] for z in alt)}/{sum(z['begriffe'] for z in alt)} | "
                  f"{quote(ohne)} | {sum(z['treffer'] for z in zz)}/{sum(z['begriffe'] for z in zz)} | "
                  f"{quote([z for z in zz if z['gruppe'] == 'Befehl'])} | {quote([z for z in zz if z['gruppe'] == 'Frage'])} |")
    lang = sorted({(z["nr"], z["sprechdauer_s"]) for z in zeilen if z["sprechdauer_s"] > 9})
    md += ["", f"Äußerungen über 9 s (Fenster wächst mit): {', '.join(f's{n} ({d} s)' for n, d in lang) or 'keine'}", "",
           "## Abweichungen je Satz (Fenster " + str(fenster[0]) + " s)", "", "| Satz | Fehler | erkannt |", "|---|---|---|"]
    md += [f"| {z['nr']} | {z['fehler']}/{z['woerter']} | {z['text']} |"
           for z in zeilen if z["fenster_s"] == fenster[0] and z["fehler"]]
    text = "\n".join(md) + "\n"
    (ERGEBNISSE / "SPIKE-043-guete.md").write_text(text, encoding="utf-8")
    with open(ERGEBNISSE / "SPIKE-043-guete.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(zeilen[0]))
        w.writeheader()
        w.writerows(zeilen)
    print(text)


if __name__ == "__main__":
    main()
