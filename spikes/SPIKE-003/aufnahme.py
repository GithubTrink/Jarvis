#!/usr/bin/env python3
"""SPIKE-003 – Aufnahmen für den Spracherkennungs- und Echo-Vergleich.

Nur Standardbibliothek und die PipeWire-Werkzeuge pw-record, pw-play und pactl.

  python3 aufnahme.py geraete                 Mikrofone und Lautsprecher anzeigen
  python3 aufnahme.py saetze  [--mikro NAME] [--datei saetze-2.txt]
                                              Testsätze aufnehmen (fortsetzbar; Standard: die 20 aus saetze.txt)
  python3 aufnahme.py echo    [--mikro NAME] [--lautsprecher NAME]
                                              Echo-Test: Jarvis spricht über die Lautsprecher,
                                              einmal ohne, einmal mit Echo-Unterdrückung

Die Aufnahmen landen unter ~/.local/share/jarvis-dev/spike-003/ (nicht im Repository).
"""
import argparse
import json
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from gemeinsam import AUFNAHMEN, ECHO, JARVIS_REDE, RATE, lade_saetze, wav_info

AEC_QUELLE = "jarvis_aec_quelle"
AEC_SENKE = "jarvis_aec_senke"


# ── Geräte ──────────────────────────────────────────────────────────────────
def _pactl(*args: str) -> str:
    return subprocess.run(["pactl", *args], capture_output=True, text=True, check=True).stdout


def mikrofone() -> list[str]:
    """Eingänge ohne die .monitor-Quellen der Lautsprecher."""
    namen = [z.split("\t")[1] for z in _pactl("list", "short", "sources").splitlines() if "\t" in z]
    return [n for n in namen if not n.endswith(".monitor") and not n.startswith("jarvis_aec")]


def lautsprecher() -> list[str]:
    namen = [z.split("\t")[1] for z in _pactl("list", "short", "sinks").splitlines() if "\t" in z]
    return [n for n in namen if not n.startswith("jarvis_aec")]


def standard_mikro() -> str:
    """Bevorzugt ein USB-Mikrofon (Raummikrofon), sonst die Standardquelle."""
    usb = [m for m in mikrofone() if "usb" in m.lower() and "iec958" not in m]
    return usb[0] if usb else _pactl("get-default-source").strip()


def standard_lautsprecher() -> str:
    return _pactl("get-default-sink").strip()


def cmd_geraete(_args) -> None:
    print("Mikrofone:")
    for m in mikrofone():
        print("  ", m, "  ← Vorschlag" if m == standard_mikro() else "")
    print("Lautsprecher:")
    for s in lautsprecher():
        print("  ", s, "  ← Standard" if s == standard_lautsprecher() else "")
    print("\nAnderes Gerät wählen: --mikro NAME bzw. --lautsprecher NAME")


# ── Aufnahme ────────────────────────────────────────────────────────────────
def starte_aufnahme(ziel: Path, quelle: str) -> subprocess.Popen:
    ziel.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        ["pw-record", "--target", quelle, "--rate", str(RATE), "--channels", "1", "--format", "s16", str(ziel)],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )


def stoppe_aufnahme(p: subprocess.Popen) -> None:
    p.send_signal(signal.SIGINT)
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        p.kill()


def pegel_hinweis(datei: Path) -> str:
    dauer, spitze = wav_info(datei)
    if spitze < 1000:
        warnung = "  ⚠ sehr leise – näher ans Mikrofon oder Eingangspegel erhöhen"
    elif spitze > 32000:
        warnung = "  ⚠ übersteuert – Eingangspegel senken"
    else:
        warnung = ""
    return f"{dauer:.1f} s, Spitze {100 * spitze / 32767:.0f} %{warnung}"


def cmd_saetze(args) -> None:
    quelle = args.mikro or standard_mikro()
    saetze = lade_saetze(Path(__file__).resolve().parent / args.datei) if args.datei else lade_saetze()
    print(f"Mikrofon: {quelle} · {len(saetze)} Sätze")
    print("Sprich so, wie du später mit Jarvis sprichst – normal laut, vom Arbeitsplatz aus.")
    print("Englische Begriffe einfach normal aussprechen. Tasten: Enter = weiter, w = wiederholen,")
    print("s = überspringen, q = beenden. Vorhandene Aufnahmen werden übersprungen (fortsetzbar).\n")
    for satz in saetze:
        ziel = AUFNAHMEN / f"s{satz.nr}.wav"
        if ziel.exists() and not args.neu:
            print(f"[{satz.nr}] schon aufgenommen – übersprungen")
            continue
        while True:
            print(f"\n[{satz.nr}]  »{satz.text}«")
            eingabe = input("   Enter = Aufnahme starten (s/q): ").strip().lower()
            if eingabe == "q":
                return
            if eingabe == "s":
                break
            p = starte_aufnahme(ziel, quelle)
            time.sleep(0.3)
            input("   ● Aufnahme läuft – Satz sprechen, danach Enter")
            time.sleep(0.4)  # letztes Wort nicht abschneiden
            stoppe_aufnahme(p)
            print("   ✔", pegel_hinweis(ziel))
            if input("   Enter = passt, w = wiederholen: ").strip().lower() != "w":
                break
    _meta(AUFNAHMEN / "meta.json", {"mikro": quelle})
    print(f"\nFertig. Aufnahmen: {AUFNAHMEN}")


# ── Echo-Test ───────────────────────────────────────────────────────────────
def echo_lauf(name: str, quelle: str, senke: str, stopp: bool) -> dict:
    """Spielt die Jarvis-Rede über die Senke und nimmt gleichzeitig die Quelle auf."""
    dauer, _ = wav_info(JARVIS_REDE)
    ziel = ECHO / f"{name}.wav"
    if stopp:
        print("   Sag laut »Stopp«, sobald JETZT erscheint – sonst still bleiben.")
    else:
        print("   Bitte still sein, bis die Rede zu Ende ist.")
    input("   Enter = starten")
    rec = starte_aufnahme(ziel, quelle)
    t0 = time.monotonic()
    time.sleep(0.5)
    play = subprocess.Popen(["pw-play", "--target", senke, str(JARVIS_REDE)], stderr=subprocess.PIPE)
    t_play = time.monotonic() - t0
    t_jetzt = None
    if stopp:
        time.sleep(min(5.0, dauer / 2))
        t_jetzt = time.monotonic() - t0
        print("\n   >>> JETZT: »Stopp« <<<\n")
    play.wait()
    time.sleep(1.0)
    stoppe_aufnahme(rec)
    print("   ✔", pegel_hinweis(ziel))
    return {"datei": ziel.name, "quelle": quelle, "senke": senke, "stopp": stopp,
            "rede_start_s": round(t_play, 2), "rede_dauer_s": round(dauer, 2),
            "jetzt_s": round(t_jetzt, 2) if t_jetzt else None}


def lade_aec(mikro: str, senke: str) -> str:
    """Lädt das PipeWire-Modul echo-cancel (WebRTC) und gibt die Modulnummer zurück."""
    nr = _pactl("load-module", "module-echo-cancel", "aec_method=webrtc",
                f"source_master={mikro}", f"sink_master={senke}",
                f"source_name={AEC_QUELLE}", f"sink_name={AEC_SENKE}").strip()
    time.sleep(1.5)
    return nr


def cmd_echo(args) -> None:
    if not JARVIS_REDE.exists():
        sys.exit(f"{JARVIS_REDE} fehlt – zuerst setup.sh ausführen (erzeugt die Rede mit Piper).")
    mikro = args.mikro or standard_mikro()
    senke = args.lautsprecher or standard_lautsprecher()
    print(f"Mikrofon: {mikro}\nLautsprecher: {senke}")
    print("Lautstärke der Monitorlautsprecher bitte so einstellen, wie du Jarvis später hören willst.\n")
    laeufe = []
    print("1/4  ohne Echo-Unterdrückung, du bleibst still")
    laeufe.append(echo_lauf("roh_still", mikro, senke, stopp=False))
    print("\n2/4  ohne Echo-Unterdrückung, du unterbrichst")
    laeufe.append(echo_lauf("roh_stopp", mikro, senke, stopp=True))
    nr = lade_aec(mikro, senke)
    try:
        print("\n3/4  mit Echo-Unterdrückung, du bleibst still")
        laeufe.append(echo_lauf("aec_still", AEC_QUELLE, AEC_SENKE, stopp=False))
        print("\n4/4  mit Echo-Unterdrückung, du unterbrichst")
        laeufe.append(echo_lauf("aec_stopp", AEC_QUELLE, AEC_SENKE, stopp=True))
    finally:
        _pactl("unload-module", nr)
        print("\nEcho-Unterdrückung wieder entladen.")
    _meta(ECHO / "meta.json", {"mikro": mikro, "lautsprecher": senke, "laeufe": laeufe})
    print(f"Fertig. Aufnahmen: {ECHO}")


def _meta(datei: Path, daten: dict) -> None:
    datei.parent.mkdir(parents=True, exist_ok=True)
    daten["zeit"] = datetime.now().isoformat(timespec="seconds")
    datei.write_text(json.dumps(daten, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("geraete").set_defaults(fn=cmd_geraete)
    s = sub.add_parser("saetze")
    s.add_argument("--mikro")
    s.add_argument("--neu", action="store_true", help="vorhandene Aufnahmen neu aufnehmen")
    s.add_argument("--datei", help="andere Satzdatei im Ordner SPIKE-003, z. B. saetze-2.txt")
    s.set_defaults(fn=cmd_saetze)
    e = sub.add_parser("echo")
    e.add_argument("--mikro")
    e.add_argument("--lautsprecher")
    e.set_defaults(fn=cmd_echo)
    kurz = {"1": "geraete", "2": "saetze", "3": "echo"}
    argv = [kurz.get(a, a) if i == 0 else a for i, a in enumerate(sys.argv[1:])]  # „aufnahme.py 2“ = saetze
    args = ap.parse_args(argv)
    if not args.cmd:  # ohne Unterbefehl: Auswahlmenü
        print("SPIKE-003 Aufnahme\n  1  Geräte anzeigen\n  2  Sätze aufnehmen (20 oder weitere 30)\n  3  Echo-Test\n  q  beenden")
        wahl = input("Auswahl: ").strip()
        if wahl not in ("1", "2", "3"):
            return
        args = ap.parse_args([{"1": "geraete", "2": "saetze", "3": "echo"}[wahl]])
        if wahl == "2" and input("Weitere 30 Sätze (21–50) statt der ersten 20? [j/N] ").strip().lower() == "j":
            args.datei = "saetze-2.txt"
    try:
        args.fn(args)
    except KeyboardInterrupt:
        print("\nAbgebrochen.")


if __name__ == "__main__":
    main()
