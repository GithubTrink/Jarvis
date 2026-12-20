"""Durchstich ``python -m jarvis``: vorhandene Teile zu einem lauffähigen Prototyp verdrahten.

Kette: Eingabe (Tastatur ``--text`` oder Mikrofon ``--sprache`` → VAD → Erkenner) → Dialog → Orchestrator →
schwärzender ``Modell``-Port → Adapter (Claude, oder ``--fake``) → Antwortmodus → Sprachausgabe (Piper) und Text im
Terminal; die Anzeige läuft als eigener Prozess und hängt am IPC-Server.

Regeln: Der Schlüssel kommt aus der Prozessumgebung (``ANTHROPIC_API_KEY``) oder, wenn dort keiner steht, aus der
Schlüsseldatei im Projektstamm; er wird nie ausgegeben. Ohne Schlüssel läuft das Fake-Modell mit Hinweis.
Je Lauf gilt eine harte Kostengrenze (Standard 1,00 USD, höchstens 1,00 USD). Fehlende Modelle, Stimme oder Anzeige
werden gemeldet und führen zu einem Rückfall (Text statt Sprache, Terminal statt Anzeige), nicht zum Absturz. Kein
Gedächtnis, keine Kostenbuchung über Läufe hinweg, kein Anfrageprotokoll (kommen später).
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import dataclasses
import importlib.util
import logging
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from os import environ as prozessumgebung
from pathlib import Path
from typing import Any

import numpy as np

from jarvis import sdnotify
from jarvis.config import KonfigFehler, lade
from jarvis.config.schema import Konfiguration
from jarvis.core.antwortmodus import Antwortmodus
from jarvis.core.aufbewahrung import Aufbewahrung
from jarvis.core.ausgabe import Ausgabe as Dateiausgabe
from jarvis.core.befehle import Befehlssatz
from jarvis.core.dialog import ZWISCHENMELDUNG_TEXT, Dialog, Zustand
from jarvis.core.gedaechtnis import Gedaechtnis, modell_zusammenfasser
from jarvis.core.gk_auftrag import Auftragsordner
from jarvis.core.gk_start import ArbeiterAufsicht
from jarvis.core.orchestrator import Orchestrator
from jarvis.core.ports import Aeusserung, Ausgabe
from jarvis.core.prompt import PromptBauer
from jarvis.core.protokoll import Anfrageprotokoll
from jarvis.core.tags import TagRegister
from jarvis.core.uhr import EchtzeitUhr
from jarvis.core.verlauf import Verlauf
from jarvis.einzelinstanz import DienstLaeuft, pid_datei, uebernehme
from jarvis.ipc.pfad import IpcFehler
from jarvis.ipc.server import AnzeigeServer
from jarvis.logdatei import Logdatei, ProtokollAdapter, StromQuelle, protokoll, standard_ordner
from jarvis.model.kostenbuch import Kostenbuch
from jarvis.model.laufkosten import Laufkosten
from jarvis.model.port import Modell, ModellAdapter
from jarvis.model.probe import ProbeAdapter
from jarvis.pfade import jarvis_home, modelle_verzeichnis
from jarvis.sec.schluesseldatei import lade_schluessel, standard_pfad
from jarvis.sec.schwaerzung import ProtokollFilter, Schwaerzer
from jarvis.voice import tts
from jarvis.voice.audio_aus import LautsprecherSenke
from jarvis.voice.audio_in import (
    EINSCHWINGZEIT_S,
    STANDARD_AEC_SENKE,
    Audioeingang,
    Audioquelle,
    DateiQuelle,
    SounddeviceQuelle,
    lade_echo_cancel,
)
from jarvis.voice.vad import EnergieVad, SileroVad, Sprachwahrscheinlichkeit, silero_modellpfad

RATE_HZ = 16000
VORLAUF_S = 0.5  # Aufnahme vor dem Sprachbeginn (die Pausenerkennung setzt spät ein)
EXIT_OK, EXIT_ARGUMENTE, EXIT_KOSTENGRENZE = 0, 2, 3
ENDE_WOERTER = frozenset({"ende", "exit", "quit", ":q"})
PARAKEET_ORDNER = "parakeet-v3-u8"
_ANZEIGE_UMGEBUNG = (
    "DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "XDG_RUNTIME_DIR", "XDG_SESSION_TYPE", "XDG_DATA_HOME",
    "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_DIRS", "XDG_CONFIG_DIRS", "HOME", "PATH", "LANG", "LC_ALL",
    "DBUS_SESSION_BUS_ADDRESS", "QT_QPA_PLATFORM", "QT_QUICK_BACKEND", "QT_SCALE_FACTOR", "QT_QPA_PLATFORMTHEME",
    "PYTHONPATH",
)

log = logging.getLogger("jarvis.app")


# ── Optionen ────────────────────────────────────────────────────


MODELL_EBENE = {"haiku": "ebene_1", "sonnet": "ebene_2", "opus": "ebene_3"}  # --modell → Ebene der Konfiguration


@dataclass
class Optionen:
    text: bool = False
    sprache: bool = False
    fake: bool = False
    audiodatei: Path | None = None
    kosten_max: float | None = None  # keine Grenze, solange der Nutzer sie nicht setzt
    ohne_anzeige: bool = False
    nachlauf_s: float | None = None  # Pause bis Äußerungsende; ``None`` = Konfiguration (0,3 s)
    modell: str | None = None        # haiku | sonnet | opus: Startmodell dieses Laufs; ``None`` = Konfiguration


def versions_text() -> str:
    """``0.0.1 · Stand 809b8f8`` (Paketversion und Commit des Arbeitsordners, falls erkennbar)."""
    from importlib import metadata

    try:
        version = metadata.version("jarvis")
    except metadata.PackageNotFoundError:
        version = "unbekannt"
    stand = ""
    try:
        wurzel = Path(__file__).resolve().parents[2]
        roh = subprocess.run(["git", "-C", str(wurzel), "rev-parse", "--short", "HEAD"], capture_output=True,
                             text=True, timeout=3, check=False).stdout.strip()
        stand = f" · Stand {roh}" if roh else ""
    except (OSError, subprocess.SubprocessError):
        pass
    return f"{version}{stand}"


def _kosten_max(wert: str) -> float:
    try:
        zahl = float(wert)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{wert!r} ist keine Zahl") from None
    if not zahl > 0:
        raise argparse.ArgumentTypeError("muss größer 0 sein")
    return zahl


def lese_optionen(argv: list[str] | None = None) -> Optionen:
    ap = argparse.ArgumentParser(prog="python -m jarvis", description="Jarvis – Prototyp (Durchstich)")
    art = ap.add_mutually_exclusive_group()
    art.add_argument("--text", action="store_true", help="Eingabe über die Tastatur (keine Spracherkennung)")
    art.add_argument("--sprache", action="store_true",
                     help="Mikrofon → VAD → Erkenner (fehlt etwas, Rückfall auf Text); Standard, wenn --text fehlt")
    ap.add_argument("--fake", action="store_true", help="Fake-Modell: ohne Schlüssel, ohne Netz, ohne Kosten")
    ap.add_argument("--audiodatei", type=Path, metavar="DATEI",
                    help="aufgezeichnete Datei statt Mikrofon (wie --sprache), z. B. zum Ausprobieren")
    ap.add_argument("--kosten-max", type=_kosten_max, default=None, metavar="USD",
                    help="optionale harte Kostengrenze dieses Laufs (Standard: keine)")
    ap.add_argument("--ohne-anzeige", action="store_true", help="Anzeige nicht starten (nur Terminal)")
    ap.add_argument("--nachlauf", type=float, metavar="S",
                    help="Pause in Sekunden, nach der eine Äußerung endet (Standard 0.3; bei zerhackter Erkennung 0.8)")
    ap.add_argument("--modell", choices=sorted(MODELL_EBENE), metavar="haiku|sonnet|opus",
                    help="Startmodell dieses Laufs (Standard: Haiku); zum Vergleichen der Antwortzeit")
    ap.add_argument("--version", action="version", version=f"Jarvis {versions_text()}")
    a = ap.parse_args(argv)
    return Optionen(a.text, not a.text, a.fake, a.audiodatei, a.kosten_max,
                    a.ohne_anzeige, a.nachlauf, a.modell)


@dataclass
class Bausteine:
    """Austauschbare Teile (Tests, Vorführung); ``None`` = das echte Teil wird gebaut."""

    ausgabe: Callable[[str], None] | None = None        # Terminal
    umgebung: Mapping[str, str] | None = None            # Prozessumgebung; ``None`` = die echte
    eingabe: Iterable[str] | None = None                 # Zeilen statt Tastatur
    adapter: ModellAdapter | None = None                 # statt Claude/Fake
    client_klasse: Callable[..., Any] | None = None      # statt des SDK-Clients (nur Tests)
    sprecher: Any = None                                 # statt Piper (``core.ports.Sprecher``)
    erkenner: Any = None                                 # statt Parakeet (``stt.Erkenner``)
    vad: Sprachwahrscheinlichkeit | None = None          # statt Silero
    quelle: Audioquelle | None = None                    # statt Mikrofon
    einschwingzeit_s: float | None = None
    ohne_anzeige_prozess: bool = False                   # Anzeige-Prozess nie starten (Tests)
    logordner: Path | None = None                       # Protokoll und Aufnahmen; ``None`` = keine (Tests)
    schluesseldatei: Path | None = None                  # Schlüsseldatei; ``None`` = keine lesen (Tests)
    echo_laden: Callable[[], Any] | None = None          # statt pactl load-module (Tests)
    kostenbuch_datei: Path | None = None                 # Kostensummen über Starts; ``None`` = nur im echten Lauf
    gedaechtnis_wurzel: Path | None = None               # Ablage des Gedächtnisses; ``None`` = nur im echten Lauf
    arbeiter_popen: Callable[..., Any] | None = None     # statt subprocess.Popen beim Start des Arbeiters (Tests)


# ── kleine Bausteine ────────────────────────────────────────────


class TextOderAudioErkenner:
    """Erkenner für Tastatur und Sprache: Text (Tastatur) gilt unverändert, Audio erkennt ``innen``."""

    def __init__(self, innen: Any = None, melde: Callable[[str], None] | None = None) -> None:
        self._innen = innen
        self._melde = melde

    def erkenne(self, inhalt: Any) -> str:
        if isinstance(inhalt, str):
            return inhalt
        beginn = time.monotonic()
        text = str(self._innen.erkenne(inhalt)) if self._innen is not None else ""
        if self._innen is not None:
            protokoll.info("ERKENNER %.2f s Audio → %r (%.2f s Rechenzeit)", len(inhalt) / RATE_HZ, text,
                           time.monotonic() - beginn)
        if self._melde is not None:
            self._melde(f"· erkannt: {text!r}")
        return text


class AusgabeSprecher:
    """Sprecher des Prototyps: jeder Satz erscheint als Text im Terminal und wird, wenn möglich, gesprochen."""

    def __init__(self, ausgabe: Callable[[str], None], innen: Any = None) -> None:
        self._ausgabe = ausgabe
        self._innen = innen

    @property
    def mit_stimme(self) -> bool:
        return self._innen is not None

    def sprich(self, text: str) -> Ausgabe:
        self._ausgabe(f"Jarvis: {text}")
        stimme = "ja" if self._innen is not None else "nein, nur Text"
        protokoll.info("LAUTSPRECHER sprich: %r (Stimme: %s)", text, stimme)
        ergebnis = self._innen.sprich(text) if self._innen is not None else Ausgabe(0, 0, False)
        protokoll.info("LAUTSPRECHER fertig: %s", ergebnis)
        return ergebnis

    def stopp(self) -> None:
        protokoll.info("LAUTSPRECHER stopp")
        if self._innen is not None:
            self._innen.stopp()

    def lauter(self) -> float:
        return self._innen.lauter() if self._innen is not None else 0.0

    def leiser(self) -> float:
        return self._innen.leiser() if self._innen is not None else 0.0

    def wiederholen(self) -> Ausgabe | None:
        return self._innen.wiederholen() if self._innen is not None else None


class _AnzeigeModus(Antwortmodus):
    """Antwortmodus, der die Langfassung (``anzeige`` der Modellantwort) an die Anzeige weitergibt."""

    def __init__(self, konf, bei_langfassung: Callable[[str], None]) -> None:
        super().__init__(konf)
        self._bei_langfassung = bei_langfassung

    def verarbeite(self, objekt: dict[str, Any]):
        ausgabe = super().verarbeite(objekt)
        langfassung = str(objekt.get("anzeige", "")).strip()
        if langfassung:
            self._bei_langfassung(langfassung)
        return ausgabe


def starte_anzeige(umgebung: Mapping[str, str], ausgabe: Callable[[str], None]) -> subprocess.Popen | None:
    """Startet die Anzeige als eigenen Prozess (ohne Geheimnisse in der Umgebung); sonst ``None`` mit Hinweis."""
    if not (umgebung.get("DISPLAY") or umgebung.get("WAYLAND_DISPLAY")):
        ausgabe("Hinweis: Anzeige übersprungen (keine grafische Sitzung: DISPLAY/WAYLAND_DISPLAY nicht gesetzt) – "
                "es geht ohne Anzeige weiter, Antworten erscheinen hier im Terminal.")
        return None
    if importlib.util.find_spec("PySide6") is None:
        ausgabe("Hinweis: Anzeige übersprungen (PySide6 nicht installiert) – es geht ohne Anzeige weiter.")
        return None
    env = {name: umgebung[name] for name in _ANZEIGE_UMGEBUNG if name in umgebung}
    try:
        prozess = subprocess.Popen([sys.executable, "-m", "jarvis.anzeige"], env=env, stdin=subprocess.DEVNULL)
    except OSError as exc:
        ausgabe(f"Hinweis: Anzeige konnte nicht gestartet werden ({type(exc).__name__}) – es geht ohne Anzeige weiter.")
        return None
    ausgabe("Anzeige wird als eigener Prozess gestartet.")
    return prozess


def _grenztext(grenze: float | None) -> str:
    return "keine" if grenze is None else f"{grenze:.2f} USD"


def _daten_verzeichnis() -> Path:
    return modelle_verzeichnis()


# ── Verdrahtung ─────────────────────────────────────────────────


class Laufzeit:
    """Baut alle Teile (``baue``) und betreibt sie (``lauf``)."""

    def __init__(self, opt: Optionen, b: Bausteine) -> None:
        self.opt, self.b = opt, b
        self.umgebung: Mapping[str, str] = prozessumgebung if b.umgebung is None else b.umgebung
        self.schwaerzer = Schwaerzer()
        self._log = Logdatei(b.logordner)
        self._log_handler = self._log.handler(self.schwaerzer)
        protokoll.addHandler(self._log_handler)
        protokoll.setLevel(logging.INFO)
        protokoll.propagate = False  # Protokollzeilen gehören in die Datei, nicht ins Terminal
        roh = b.ausgabe or self._terminal_und_log
        self.ausgabe: Callable[[str], None] = lambda text: roh(self.schwaerzer.schwaerze(text))
        self.konf: Konfiguration = lade()
        if self.opt.modell:  # Startmodell dieses Laufs: gewünschte Ebene wird zur ersten
            ebenen = {**self.konf.modelle.ebenen, "ebene_1": self.konf.modelle.ebenen[MODELL_EBENE[self.opt.modell]]}
            self.konf = dataclasses.replace(self.konf, modelle=dataclasses.replace(self.konf.modelle, ebenen=ebenen))
        self.loop: asyncio.AbstractEventLoop | None = None
        self.server: AnzeigeServer | None = None
        self.ende: asyncio.Event | None = None
        self.grenze_erreicht = False
        self._haupt_thread: int | None = None
        self._langfassung: str | None = None
        self._zaehler = 0
        self._anzeige_prozess: subprocess.Popen | None = None
        self._tastatur_aktiv = False
        self._rueckfall = False
        self._eingabe_zu_ende: asyncio.Event | None = None
        self._audio_thread: threading.Thread | None = None
        self._wachtel: asyncio.Future | None = None
        self._watchdog: asyncio.Future | None = None

        adapter, self.modell_name = self._waehle_adapter()
        adapter = ProtokollAdapter(adapter)
        buchdatei = b.kostenbuch_datei or (jarvis_home() / "kosten.json" if b.logordner is not None
                                           and not opt.fake else None)
        self.kostenbuch = Kostenbuch(buchdatei)
        self._uhr = EchtzeitUhr()
        self.kosten = Laufkosten(adapter, self.konf.preise, opt.kosten_max, bei_buchung=self._bei_buchung,
                                 bei_grenze=self._bei_grenze,
                                 buch=lambda usd: self.kostenbuch.buche(self._uhr.jetzt().date(), usd))
        self.modell = Modell(self.kosten, self.konf.modelle.ebenen, self.schwaerzer)  # schwärzender Port (A-9)
        self.modus = _AnzeigeModus(self.konf.antwort, self._neue_langfassung)
        stimme = b.sprecher if b.sprecher is not None else self._lade_sprecher()
        self.sprecher = AusgabeSprecher(self.ausgabe, stimme)
        self.befehle = Befehlssatz(self.konf.befehle, self.modus, self.sprecher, self.sende)
        wurzel = b.gedaechtnis_wurzel or (jarvis_home() if b.logordner is not None and not opt.fake
                                          else None)
        ki = self.konf.gedaechtnis_ki
        self._gk_wurzel = wurzel
        self._gk_aufsicht: ArbeiterAufsicht | None = None
        auftraege = (Auftragsordner(wurzel / "gk", EchtzeitUhr(), frist_s=ki.frist_s,
                                    herzschlag_ablauf_s=ki.herzschlag_ablauf_s)
                     if wurzel is not None and ki.aktiv else None)  # ``aktiv: false``: kein Arbeiter (TASK-119)
        verlauf = None if wurzel is None else Verlauf(
            wurzel, EchtzeitUhr(), self.schwaerzer, wortlaut_tage=ki.aufbewahrung.wortlaut_tage)
        gedaechtnis = None if wurzel is None else Gedaechtnis(
            wurzel, EchtzeitUhr(), modell_zusammenfasser(self.modell), schwaerzer=self.schwaerzer,
            auftraege=auftraege, fristen=ki.aufbewahrung,
            aufbewahrung=Aufbewahrung(wurzel, EchtzeitUhr(), ki.aufbewahrung, verlauf=verlauf))
        if gedaechtnis is not None:
            self.befehle.gedaechtnis_zuruecknehmen = gedaechtnis.zuruecknehmen_letzten  # „Gedächtnis zurücknehmen“
        ausgabe = None if wurzel is None else Dateiausgabe(self.konf.ausgabe, wurzel, EchtzeitUhr(), self.schwaerzer)
        tags = None if wurzel is None else TagRegister(wurzel / "brain", EchtzeitUhr(), self.schwaerzer)
        bauer = PromptBauer(EchtzeitUhr(), saetze_max=self.konf.antwort.kurz.saetze_max,
                            tags=None if tags is None or verlauf is None else lambda: tags.vorrat(verlauf.abschnitt()))
        self.orchestrator = Orchestrator(self.modell, self.konf.modelle, self.befehle, bauer, self.modus,
                                         fliesstext=True, gedaechtnis=gedaechtnis, verlauf=verlauf, ausgabe=ausgabe,
                                         tags=tags,
                                         protokoll=None if wurzel is None else Anfrageprotokoll(
                                             wurzel, EchtzeitUhr(), self.schwaerzer, self.konf.preise))
        self._richte_eingabe_ein()
        self.dialog = Dialog(self.erkenner, self.orchestrator, self.sprecher, self.sende, EchtzeitUhr(),
                             weiter_erkenner=self.weiter_erkenner, befehle=self.befehle)
        self.eingang: Audioeingang | None = None
        if self._quelle is not None and self._vad is not None:
            ein = EINSCHWINGZEIT_S if b.einschwingzeit_s is None else b.einschwingzeit_s
            vad_konf = self.konf.audio.vad
            if opt.nachlauf_s is not None:
                vad_konf = dataclasses.replace(vad_konf, nachlauf_s=opt.nachlauf_s)
            self.eingang = Audioeingang(self._quelle, self._vad, vad_konf, self._bei_aeusserung,
                                        bei_ereignis=self._bei_audio_ereignis, einschwingzeit_s=ein,
                                        vorlauf_s=VORLAUF_S)

    def _terminal_und_log(self, text: str) -> None:
        print(text, flush=True)
        self._log.schreibe(text)

    def hinweis(self, text: str) -> None:
        self.ausgabe(f"Hinweis: {text}")

    # ── Modell und Schlüssel ────────────────────────────────────

    def _waehle_adapter(self) -> tuple[ModellAdapter, str]:
        if self.b.adapter is not None:
            return self.b.adapter, "Modell"
        if self.opt.fake:
            return ProbeAdapter(), "Fake"
        from jarvis.model.anthropic_adapter import SCHLUESSEL, erzeuge

        # der Schlüssel wird aus der Umgebung genommen, für die Schwärzung registriert und nie ausgegeben
        if self.b.schluesseldatei is not None:  # ``main`` setzt den Projektstamm, Tests nur ihre eigene Datei
            for text in lade_schluessel(self.umgebung, self.b.schluesseldatei):  # type: ignore[arg-type]
                self.hinweis(text)
        schluessel = self.umgebung.pop(SCHLUESSEL, None)  # type: ignore[attr-defined] – nicht an Kindprozesse vererben
        if schluessel:
            self.schwaerzer.registriere(schluessel)
        else:
            self.hinweis(f"{SCHLUESSEL} ist nicht gesetzt – es läuft das Fake-Modell (Probeantworten, keine Kosten). "
                         f"Für echte Antworten in der eigenen Shell `export {SCHLUESSEL}=…` setzen und neu starten.")
            return ProbeAdapter(), "Fake"
        kwargs = {} if self.b.client_klasse is None else {"client_klasse": self.b.client_klasse}
        return erzeuge(schluessel, self.konf.modelle.zeitlimits_s, **kwargs), "Claude"

    # ── Eingabe: Tastatur oder Sprache ──────────────────────────

    def _lade_sprecher(self) -> Any:
        senke = None
        if self.opt.sprache and self.opt.audiodatei is None:
            # Ausgabe über die Echo-Senke, sonst kennt die Echo-Unterdrückung Jarvis' Stimme nicht
            pruefung = (self.b.echo_laden or lade_echo_cancel)()
            if pruefung.ok:
                if self.b.umgebung is None:
                    prozessumgebung["PULSE_SINK"] = STANDARD_AEC_SENKE
                senke = LautsprecherSenke("pulse")
        try:
            return tts.aus_konfiguration(self.konf, bei_pegel=self._pegel, senke=senke)
        except Exception as exc:  # fehlende Stimme, fehlendes Gerät, Importfehler: nur Text
            self.hinweis(f"Piper-Stimme {self.konf.audio.stimme} nicht verfügbar ({type(exc).__name__}: {exc}) – "
                         "Antworten nur als Text, nicht gesprochen.")
            return None

    def _richte_eingabe_ein(self) -> None:
        """Erkenner, VAD und Quelle für ``--sprache``; fehlt etwas, bleibt nur die Tastatur (mit Meldung)."""
        b, opt = self.b, self.opt
        innen = weiter = None
        self._vad: Sprachwahrscheinlichkeit | None = None
        self._quelle: Audioquelle | None = None
        if opt.sprache:
            innen = b.erkenner if b.erkenner is not None else self._lade_parakeet()
            if innen is None:
                self.hinweis("Spracherkennung nicht verfügbar – Rückfall auf Text (Eingabe über die Tastatur).")
            else:
                self._vad = b.vad if b.vad is not None else self._lade_vad()
                self._quelle = b.quelle if b.quelle is not None else self._lade_quelle()
                if self._quelle is not None and b.logordner is not None:
                    self._quelle = StromQuelle(self._quelle, self._log)
                if self._quelle is None:
                    self.hinweis("Keine Audioquelle – Rückfall auf Text (Eingabe über die Tastatur).")
                weiter = innen
        spur = self.ausgabe if opt.sprache else None  # Diagnose im Terminal: was wurde erkannt
        self.erkenner = TextOderAudioErkenner(innen, melde=spur)
        self.weiter_erkenner = TextOderAudioErkenner(weiter, melde=spur)
        self.spracheingang = self._quelle is not None and self._vad is not None

    def _lade_parakeet(self) -> Any:
        ordner = _daten_verzeichnis() / PARAKEET_ORDNER
        if not ordner.is_dir():
            self.hinweis(f"Spracherkennungsmodell (Parakeet) fehlt: {ordner} – Einrichtung: docs/model-setup.md §1.2.")
            return None
        try:
            from jarvis.voice.stt_parakeet import ParakeetErkenner

            return ParakeetErkenner(ordner)
        except Exception as exc:
            self.hinweis(f"Spracherkennung (Parakeet) konnte nicht geladen werden ({type(exc).__name__}: {exc}).")
            return None

    def _lade_vad(self) -> Sprachwahrscheinlichkeit:
        try:
            return SileroVad()
        except Exception as exc:
            self.hinweis(f"Silero-VAD nicht verfügbar ({type(exc).__name__}: {silero_modellpfad()}) – "
                         "es gilt eine einfache Pegelerkennung (ungenauer).")
            return EnergieVad()

    def _lade_quelle(self) -> Audioquelle | None:
        if self.opt.audiodatei is None:
            pruefung = (self.b.echo_laden or lade_echo_cancel)()
            if not pruefung.ok:
                self.hinweis(f"Echo-Unterdrückung konnte nicht geladen werden: {pruefung.meldung}")
            return SounddeviceQuelle(self.konf.audio.quelle)
        try:
            from jarvis.voice.audiodatei import lade_audio

            return DateiQuelle(lade_audio(self.opt.audiodatei), stille_nachher_s=1.5)
        except Exception as exc:
            self.hinweis(f"Audiodatei {self.opt.audiodatei} nicht lesbar ({type(exc).__name__}).")
            return None

    def _bei_aeusserung(self, aeusserung) -> None:
        audio = aeusserung.audio
        spitze = float(np.max(np.abs(audio))) if len(audio) else 0.0
        effektiv = float(np.sqrt(np.mean(np.square(audio)))) if len(audio) else 0.0
        datei = self._log.speichere_aufnahme(audio)
        protokoll.info("MIKROFON Äußerung %.2f s (Stream %.2f–%.2f s), Spitze %.3f, Effektiv %.4f, stumm=%s, "
                       "Aufnahme: %s", len(audio) / RATE_HZ, aeusserung.beginn_s, aeusserung.ende_s, spitze, effektiv,
                       aeusserung.im_mute, datei.name if datei else "-")
        self.dialog.melde_aeusserung(Aeusserung(audio, aeusserung.im_mute))

    def _bei_audio_ereignis(self, ereignis) -> None:
        """Aus dem Aufnahme-Thread: Zuhören nicht möglich → Rückfall auf die Tastatur, sonst weiter an den Dialog."""
        protokoll.info(f"MIKROFON Ereignis {ereignis.art} bei {ereignis.zeit_s:.2f} s {ereignis.text}".rstrip())
        if ereignis.art in ("echo_fehlt", "fehler"):
            self._rueckfall = True
            self.hinweis(f"Zuhören nicht möglich: {ereignis.text} – Rückfall auf Text (Eingabe über die Tastatur).")
            self._im_loop(self._starte_tastatur)
        else:
            if self.opt.sprache and ereignis.art in ("sprachbeginn", "sprachende"):
                self.ausgabe(f"· {ereignis.art}")
            self.dialog.melde_ereignis(ereignis)

    # ── Anzeige (IPC) ───────────────────────────────────────────

    def _im_loop(self, funktion: Callable[..., object], *args: object) -> None:
        if self.loop is not None:
            with contextlib.suppress(RuntimeError):  # Schleife schon geschlossen
                self.loop.call_soon_threadsafe(funktion, *args)

    def sende(self, nachricht: dict) -> bool:
        """An die Anzeige, aus jedem Thread (der IPC-Server gehört der Ereignisschleife)."""
        if self.opt.sprache and nachricht.get("typ") == "zustand":
            self.ausgabe(f"· Zustand: {nachricht.get('zustand')}")
        server = self.server
        if server is None or self.loop is None:
            return False
        if threading.get_ident() == self._haupt_thread:
            return server.sende(nachricht)
        self._im_loop(server.sende, nachricht)
        return True

    def _pegel(self, wert: float) -> None:
        self.sende({"typ": "pegel", "wert": wert})

    def _neue_langfassung(self, markdown: str) -> None:
        self._zaehler += 1
        antwort_id = f"a{self._zaehler}"
        self._langfassung = markdown[:200_000]
        self.befehle.melde_langfassung(antwort_id, self._langfassung)
        self.sende({"typ": "langfassung", "antwort_id": antwort_id, "markdown": self._langfassung})
        self.ausgabe(f"[Langfassung]\n{markdown}")

    def _kostenstand(self) -> dict:
        summe, grenze = self.kosten.summe_usd, self.kosten.grenze_usd
        tag = self._uhr.jetzt().date()
        stufe = ("gesperrt" if self.kosten.erreicht
                 else "warnung" if grenze is not None and summe >= 0.8 * grenze else "normal")
        return {"heute_usd": self.kostenbuch.heute(tag), "monat_usd": self.kostenbuch.monat(tag), "budget_usd": grenze,
                "rest_usd": None if grenze is None else max(0.0, grenze - summe),
                "warnstufe": stufe, "geschaetzt": True, "zugang": "gesperrt" if self.kosten.erreicht else "haupt",
                "zugang_name": self.modell_name}

    def _bei_buchung(self, _summe: float) -> None:
        self.sende({"typ": "kosten", "kosten": self._kostenstand()})

    def _bei_grenze(self) -> None:
        self.grenze_erreicht = True
        self._im_loop(self._grenze_melden)

    def _grenze_melden(self) -> None:
        self.sende({"typ": "kosten", "kosten": self._kostenstand()})
        self.sende({"typ": "meldung", "stufe": "fehler", "dauer_s": None,
                    "text": f"Kostengrenze {self.kosten.grenze_usd:.2f} USD erreicht – Lauf beendet"})
        if self.ende is not None:
            self.ende.set()

    def _abbild(self) -> dict:
        return {"zustand": self.dialog.zustandsname, "thema": None, "modus": self.modus.modus,
                "kosten": self._kostenstand(), "offline": bool(self.orchestrator.offline), "debug": False,
                "langfassung": self._langfassung, "schritte": None, "fenster": [],
                "zwischenmeldung": ZWISCHENMELDUNG_TEXT if self.dialog.zwischenmeldung else None}

    def _bei_nachricht(self, nachricht: dict) -> None:
        if nachricht["typ"] == "fenster_geschlossen":
            self.befehle.melde_fenster_geschlossen(nachricht["fenster_id"])
        elif nachricht["typ"] == "beenden":  # Kreuz am Kernfenster der Anzeige
            self.ende.set()

    # ── Tastatur ────────────────────────────────────────────────

    def _starte_tastatur(self) -> None:
        if self._tastatur_aktiv:
            return
        self._tastatur_aktiv = True
        loop = self.loop
        assert loop is not None
        interaktiv = self.b.eingabe is None and sys.stdin.isatty()
        zeilen = self.b.eingabe
        if zeilen is None:
            def lies():
                while True:
                    try:
                        yield input("Du> " if interaktiv else "")
                    except EOFError:
                        return

            zeilen = lies()
        puffer: asyncio.Queue[str | None] = asyncio.Queue()
        self._eingabe_zu_ende = asyncio.Event()

        def leser() -> None:
            try:
                for zeile in zeilen:
                    self._im_loop(puffer.put_nowait, zeile)
            finally:
                self._im_loop(puffer.put_nowait, None)

        threading.Thread(target=leser, name="jarvis-tastatur", daemon=True).start()
        self._tastatur_aufgabe = asyncio.ensure_future(
            self._tastatur(puffer, seriell=not interaktiv, echo=not interaktiv))

    async def _tastatur(self, puffer: asyncio.Queue, *, seriell: bool, echo: bool) -> None:
        assert self.ende is not None and self._eingabe_zu_ende is not None
        while not self.ende.is_set():
            zeile = await puffer.get()
            text = (zeile or "").strip()
            if zeile is None or text.casefold() in ENDE_WOERTER:
                if zeile is not None:
                    self.ende.set()
                break
            if not text:
                continue
            if echo:
                self.ausgabe(f"Du: {text}")
            self.dialog.aeusserung(Aeusserung(text))
            if seriell:
                await self._warte_ruhe()
        self._eingabe_zu_ende.set()

    async def _ueberwache_audio(self, einschwing_s: float) -> None:
        """Diagnose im Terminal: ab wann gehört wird, und ob das Mikrofon noch Ton liefert."""
        assert self.eingang is not None
        bereit, stand, steht, takt = False, -1.0, False, 0
        while True:
            await asyncio.sleep(1.0)
            zeit = self.eingang.zeit_s
            takt += 1
            if takt % 5 == 0:
                protokoll.info("MIKROFON Strom läuft, Zeit %.1f s", zeit)
            if not bereit and zeit >= einschwing_s:
                bereit = True
                self.ausgabe("· bereit – du kannst sprechen")
            if zeit == stand:
                if not steht:
                    steht = True
                    self.ausgabe("· Kein Ton vom Mikrofon (Aufnahme steht) – Jarvis neu starten, "
                                 "Mikrofon/Echo-Quelle prüfen.")
            elif steht:
                steht = False
                self.ausgabe("· Ton vom Mikrofon ist wieder da")
            stand = zeit

    async def _warte_ruhe(self, frist_s: float = 180.0) -> None:
        """Wartet, bis der Dialog nach einer Eingabe wieder zuhört (mehrere Zeilen nacheinander, Ende der Datei)."""
        assert self.ende is not None
        stabil, bis = 0, time.monotonic() + frist_s
        while not self.ende.is_set() and time.monotonic() < bis:
            stabil = stabil + 1 if self.dialog.zustand in (Zustand.ZUHOEREN, Zustand.MUTE) else 0
            if stabil >= 4:
                return
            await asyncio.sleep(0.05)

    # ── Betrieb ─────────────────────────────────────────────────

    def _banner(self) -> None:
        ebene = self.konf.modelle.ebenen["ebene_1"].id
        eingabe = "Sprache (Mikrofon oder Datei)" if self.spracheingang else "Tastatur"
        ausgabe = "Text und Stimme" if self.sprecher.mit_stimme else "nur Text"
        fake = self.modell_name == "Fake"
        modell = "Fake (Probeantworten, keine Kosten)" if fake else f"{self.modell_name} ({ebene})"
        self.ausgabe(f"Jarvis {versions_text()} Prototyp · Modell: {modell} · Eingabe: {eingabe} · "
                     f"Ausgabe: {ausgabe} · Kostengrenze: {_grenztext(self.kosten.grenze_usd)}")
        if not self.spracheingang:
            self.ausgabe("Frage eintippen und Enter; „ende“ oder Strg+D beendet. Befehle wie „stopp“ gehen auch.")

    def _pflege_schleife(self) -> None:
        """Alle 30 s: nach 10 min Pause räumt der Orchestrator das Gedächtnis auf (``Orchestrator.pflege``)."""
        while self.ende is not None and not self.ende.is_set():
            time.sleep(30)
            try:
                self.orchestrator.pflege()
            except Exception as exc:  # nie das Gespräch stören
                log.error("Gedächtnispflege fehlgeschlagen: %s", type(exc).__name__)
            try:
                if self._gk_aufsicht is not None:
                    self._gk_aufsicht.pruefe()  # Neustart nach Absturz (SIC-18)
            except Exception as exc:
                log.error("Aufsicht über den Arbeiter fehlgeschlagen: %s", type(exc).__name__)
            try:
                for hinweis in self.orchestrator.gk_hinweise():  # z. B. abgelehnter Schlüssel des freien Zugangs
                    self.sende({"typ": "meldung", "stufe": "warnung", "dauer_s": 10, "text": hinweis})
            except Exception as exc:
                log.error("Hinweise des Arbeiters nicht weitergegeben: %s", type(exc).__name__)

    async def lauf(self) -> int:
        self.loop = asyncio.get_running_loop()
        self._haupt_thread = threading.get_ident()
        self.ende = asyncio.Event()
        self._eingabe_zu_ende = asyncio.Event()
        for handler in logging.getLogger().handlers:
            handler.addFilter(ProtokollFilter(self.schwaerzer))
        with contextlib.suppress(NotImplementedError, ValueError, RuntimeError):
            self.loop.add_signal_handler(signal.SIGINT, self.ende.set)
            self.loop.add_signal_handler(signal.SIGTERM, self.ende.set)  # ältere Instanz sauber beenden
        self.server = AnzeigeServer(self._abbild, self.schwaerzer, self._bei_nachricht)
        try:
            await self.server.start()
        except (IpcFehler, OSError) as exc:
            self.hinweis(f"Anzeige nicht verfügbar (IPC: {exc}) – es geht ohne Anzeige weiter, nur Terminal.")
            self.server = None
        try:
            if self.server is not None and not self.opt.ohne_anzeige and not self.b.ohne_anzeige_prozess:
                self._anzeige_prozess = starte_anzeige(self.umgebung, self.ausgabe)
            if not self.opt.fake:  # Gedächtnis-Arbeiter nur bei ``aktiv: true`` (TASK-120)
                self._gk_aufsicht = ArbeiterAufsicht(
                    self.konf.gedaechtnis_ki, self._gk_wurzel, popen=self.b.arbeiter_popen or subprocess.Popen,
                    melde=lambda text: self.sende({"typ": "meldung", "stufe": "warnung", "dauer_s": 10, "text": text}))
                self._gk_aufsicht.starte()
            self._banner()
            if self.orchestrator.hat_gedaechtnis:
                threading.Thread(target=self._pflege_schleife, daemon=True).start()
            with contextlib.suppress(Exception):  # Neustart nach Absturz: Kontext der letzten Äußerung (CORE-017)
                if (n := self.orchestrator.stelle_wieder_her()):
                    self.ausgabe(f"Gesprächskontext wiederhergestellt ({n} Beiträge).")
            self.dialog.bereit()
            sdnotify.melde(sdnotify.READY)  # systemd: der Kern hört zu (Type=notify)
            if (intervall := sdnotify.watchdog_intervall_s()) is not None:
                self._watchdog = asyncio.ensure_future(self._melde_watchdog(intervall))
            if self.eingang is not None:
                self._audio_thread = self.eingang.starten()
                if self.opt.sprache and self.opt.audiodatei is None:
                    ein = EINSCHWINGZEIT_S if self.b.einschwingzeit_s is None else self.b.einschwingzeit_s
                    self._wachtel = asyncio.ensure_future(self._ueberwache_audio(ein))
            if not self.spracheingang:
                self._starte_tastatur()
            await self._warte_auf_ende()
        finally:
            await self._beende()
        if self.grenze_erreicht:
            self.ausgabe(f"Kostengrenze von {self.kosten.grenze_usd:.2f} USD erreicht (bisher "
                         f"{self.kosten.summe_usd:.4f} USD, geschätzt) – Lauf beendet.")
            code = EXIT_KOSTENGRENZE
        else:
            code = EXIT_OK
        self.ausgabe(f"Kosten dieses Laufs: {self.kosten.summe_usd:.4f} USD in {self.kosten.aufrufe} Aufrufen "
                     "(aus Tokens × Preistabelle geschätzt).")
        return code

    async def _melde_watchdog(self, intervall_s: float) -> None:
        """Meldet systemd, dass die Ereignisschleife lebt; bleibt sie hängen, bleibt die Meldung aus (Neustart)."""
        while True:
            sdnotify.melde(sdnotify.WATCHDOG)
            await asyncio.sleep(intervall_s)

    async def _warte_auf_ende(self) -> None:
        assert self.ende is not None and self._eingabe_zu_ende is not None
        while not self.ende.is_set():
            audio_fertig = self._audio_thread is None or not self._audio_thread.is_alive()
            tastatur_fertig = (not self._tastatur_aktiv and not self._rueckfall) or self._eingabe_zu_ende.is_set()
            if audio_fertig and tastatur_fertig:
                break
            await asyncio.sleep(0.05)
        if not self.ende.is_set():
            await self._warte_ruhe()

    async def _beende(self) -> None:
        assert self.loop is not None
        with contextlib.suppress(Exception):
            self.loop.remove_signal_handler(signal.SIGINT)
            self.loop.remove_signal_handler(signal.SIGTERM)
        if self._wachtel is not None:
            self._wachtel.cancel()
        if self._watchdog is not None:
            self._watchdog.cancel()
        sdnotify.melde(sdnotify.STOPPING)
        protokoll.removeHandler(self._log_handler)
        if self.eingang is not None:
            self.eingang.stoppen()
        await self.dialog.stoppen()
        if self.orchestrator.hat_gedaechtnis:  # offenen Dialog vor dem Ende ins Gedächtnis übernehmen
            with contextlib.suppress(Exception):
                await asyncio.wait_for(asyncio.to_thread(self.orchestrator.pflege, True), timeout=20)
        if self.server is not None:
            await self.server.stop()
        if self._anzeige_prozess is not None:
            with contextlib.suppress(Exception):
                self._anzeige_prozess.terminate()
                self._anzeige_prozess.wait(3)
        if self._gk_aufsicht is not None:
            self._gk_aufsicht.beende(3)


def baue(opt: Optionen, b: Bausteine | None = None) -> Laufzeit:
    return Laufzeit(opt, b or Bausteine())


async def lauf(opt: Optionen, b: Bausteine | None = None) -> int:
    try:
        laufzeit = baue(opt, b)
    except KonfigFehler as exc:
        (b.ausgabe if b and b.ausgabe else print)(f"Konfiguration ungültig: {exc}")
        return EXIT_ARGUMENTE
    return await laufzeit.lauf()


def main(argv: list[str] | None = None, *, bausteine: Bausteine | None = None) -> int:
    opt = lese_optionen(argv)
    logging.basicConfig(level=logging.WARNING)
    if bausteine is None:  # nur echte Läufe: eine ältere Instanz beenden
        try:
            uebernehme(pid_datei(), melde=print)
        except DienstLaeuft as exc:
            print(exc)
            return 1
    try:
        echt = Bausteine(schluesseldatei=standard_pfad(), logordner=standard_ordner())
        return asyncio.run(lauf(opt, bausteine or echt))
    except KeyboardInterrupt:
        return 130
