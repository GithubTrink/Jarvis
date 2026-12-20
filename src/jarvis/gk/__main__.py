"""``python -m jarvis.gk``: der Gedächtnis-Arbeiter als eigener Prozess (niedrige Priorität, nur Hintergrund).

Mit ``aktiv: false`` (Vorgabe) arbeitet er mit dem Fake-Planer (TASK-119). Mit ``aktiv: true`` plant er über den freien
Modellzugang (TASK-120); den Schlüssel liest nur dieser Prozess aus seiner eigenen Datei. Fehlt er, meldet der Arbeiter
„kein Modell“ und der Kern arbeitet nach dem bisherigen Verfahren.
"""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from jarvis.config.laden import KonfigFehler, lade
from jarvis.core.gedaechtnis_schreiber import (
    LaufUnbekannt,
    LaufUngueltig,
    Schreiber,
    SchreiberFehler,
)
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.uhr import EchtzeitUhr, Uhr
from jarvis.gk.arbeiter import Arbeiter, fake_planer
from jarvis.gk.aufsicht import anthropic_namen, bereite_prozess_vor
from jarvis.gk.datenklassen import Freigabe
from jarvis.gk.pruefung import bericht, hinweis, in_ordnung, konfig_fehler_punkt, pruefe
from jarvis.gk.sperre import Instanzsperre
from jarvis.gk.vaultpruefer import pruefe_vault
from jarvis.gk.zugang import planer_aus_konfiguration
from jarvis.pfade import jarvis_home
from jarvis.sec.schwaerzung import ProtokollFilter, Schwaerzer


def _kein_modell(_auftrag: object) -> None:
    return None


def _ruecknahme(a: argparse.Namespace, wurzel: Path, uhr: Uhr) -> int:
    """``--laeufe`` und ``--zuruecknehmen`` (TASK-130): ohne Netz, Schlüssel und Konfiguration.
    Exit-Code 0 Erfolg, 1 Fehler, 2 unbekannter Lauf. Ausgaben nennen nie Dateiinhalt."""
    schreiber = Schreiber(wurzel, uhr, Schwaerzer(), modell="kommandozeile")
    if a.laeufe:
        for info in schreiber.laeufe(20):
            print(f"{info.lauf}  {info.zeit}  {info.modell}  {info.dateien} Dateien  {info.status}")
        return 0
    try:
        ergebnis = schreiber.zuruecknehmen(a.zuruecknehmen)
    except LaufUnbekannt:
        print("Unbekannter Lauf.", file=sys.stderr)
        return 2
    except LaufUngueltig:
        print("Ungültige Laufkennung (erwartet JJJJMMTTThhmmss-…).", file=sys.stderr)
        return 1
    except SchreiberFehler as exc:
        print(f"Nicht zurückgenommen: {exc}.", file=sys.stderr)
        return 1
    if ergebnis.status == "schon_zurueckgenommen":
        print("Dieser Lauf war schon zurückgenommen.")
    else:
        print(f"Zurückgenommen: {ergebnis.dateien} Dateien ({ergebnis.papierkorb} neue im Papierkorb), "
              f"{len(ergebnis.konflikte)} von Hand geänderte nicht angefasst.")
        if ergebnis.notbremse:
            print("Notbremse ausgelöst: der Arbeiter bleibt bis morgen abgeschaltet.")
    return 0


def main(argv: list[str] | None = None, *, vorbereiten: Callable[[], None] = bereite_prozess_vor,
         uhr: Uhr | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m jarvis.gk", description="Gedächtnis-Arbeiter (Hintergrundprozess)")
    ap.add_argument("--wurzel", type=Path, default=None, help="Datenwurzel (Standard: JARVIS_HOME)")
    ap.add_argument("--einmal", action="store_true", help="einen Durchgang und beenden")
    ap.add_argument("--pruefe", action="store_true", help="Startprüfung ausgeben und beenden (kein Netz)")
    ap.add_argument("--laeufe", action="store_true", help="jüngste Läufe auflisten (ohne Inhalte) und beenden")
    ap.add_argument("--pruefe-vault", action="store_true", help="Obsidian-Prüfer: Vault nur lesend prüfen und beenden")
    ap.add_argument("--zuruecknehmen", metavar="LAUF", default=None, help="einen Lauf zurücknehmen und beenden")
    a = ap.parse_args(argv)
    if a.pruefe_vault:  # nur lesend, ohne Netz, Schlüssel und Konfiguration
        befunde = pruefe_vault((a.wurzel or jarvis_home()) / "brain")
        for befund in befunde:
            print(befund.zeile())
        print("Vault in Ordnung." if not befunde else f"{len(befunde)} Befund(e).")
        return 1 if befunde else 0
    if a.laeufe or a.zuruecknehmen is not None:  # braucht weder Netz noch Schlüssel noch Konfiguration
        return _ruecknahme(a, a.wurzel or jarvis_home(), uhr or EchtzeitUhr())
    fremde = anthropic_namen()
    if fremde:  # der Arbeiter bekommt nie einen Anthropic-Schlüssel (SIC-18); nur Namen, nie Werte
        print("Abbruch: Umgebungsvariable(n) " + ", ".join(fremde) + " gesetzt – der Arbeiter nutzt keinen "
              "Anthropic-Schlüssel. Variable(n) entfernen und neu starten.", file=sys.stderr)
        return 2
    vorbereiten()  # umask 077, nice 19, SCHED_IDLE – nie im Sprechpfad
    wurzel = a.wurzel or jarvis_home()
    try:
        gesamt = lade()
    except KonfigFehler as fehler:  # kaputte Standarddatei: ein Befund, kein Traceback
        punkt = konfig_fehler_punkt(fehler)
        print(punkt.zeile(), file=sys.stdout if a.pruefe else sys.stderr)
        return 1
    konf = gesamt.gedaechtnis_ki
    warnungen = tuple(getattr(gesamt, "warnungen", ()))
    if a.pruefe:
        punkte = pruefe(konf, wurzel, warnungen=warnungen)
        print(bericht(punkte))
        return 0 if in_ordnung(punkte) else 1
    uhr = uhr or EchtzeitUhr()
    schwaerzer = Schwaerzer()
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    for handler in logging.getLogger().handlers:
        handler.addFilter(ProtokollFilter(schwaerzer))  # Schlüssel und Schlüsselform nie im Protokoll
    hinweise = Auftragsordner(wurzel / "gk", uhr).hinweis_schreiben  # Meldungen an die Anzeige, über den Kern
    if konf.aktiv:
        punkte = pruefe(konf, wurzel, warnungen=warnungen)
        if in_ordnung(punkte):
            planer = planer_aus_konfiguration(konf, wurzel, uhr, schwaerzer, melde=hinweise)
        else:  # Befund: freier Zugang gar nicht erst bauen, genau ein Hinweis, der Kern arbeitet wie bisher
            hinweise(hinweis(punkte))
            planer = _kein_modell
    else:
        planer = fake_planer
    arbeiter = Arbeiter(wurzel, uhr, planer, modell="frei" if konf.aktiv else "fake", schwaerzer=schwaerzer,
                        freigabe=Freigabe(konf.datenklassen), schwelle=konf.gruppen_schwelle,
                        betriebsart=konf.betriebsart, fakt_schwelle=konf.fakt_meldung_schwelle,
                        aufbewahrung=konf.aufbewahrung)
    if a.einmal:
        sperre = Instanzsperre(wurzel / "gk")  # SEC-F-25: auch ein Einzellauf nur, wenn kein anderer Arbeiter läuft
        if not sperre.halte():
            print("Abbruch: Ein anderer Arbeiter läuft bereits für diesen Ordner.", file=sys.stderr)
            return 3
        try:
            arbeiter.lauf_einmal()
        finally:
            sperre.gib_frei()
        return 0
    stopp = threading.Event()
    for signal_nr in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signal_nr, lambda *_: stopp.set())
    arbeiter.schleife(stopp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
