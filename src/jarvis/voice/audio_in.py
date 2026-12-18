"""Audioeingang (ARCH-010, ARCH-009): echo-bereinigte Quelle lesen, VAD, Äußerungen ausschneiden.

- Port ``Audioquelle``: ``pruefen()`` (Startprüfung Echo-Unterdrückung), ``bloecke()`` (32-ms-Blöcke, 16 kHz
  mono, float32), ``schliessen()``. Adapter: ``SounddeviceQuelle`` (Betrieb, PipeWire über den Pulse-Weg) und
  ``DateiQuelle`` (aufgezeichnete WAV-Dateien in Tests).
- ``Audioeingang``: Startprüfung fail-closed (ohne ``module-echo-cancel`` und Quelle kein Zuhören, Meldung
  ``echo_fehlt``), Einschwingzeit der Echo-Unterdrückung (2 s) ohne VAD, Ereignisse ``sprachbeginn``,
  ``pausenbeginn``, ``sprachende``, Pegel mit 10 Hz, Äußerungen an den Orchestrator (Rückruf), Debug-Mitschnitt
  nur bei Debug an und nie im Mute. Der Rückruf läuft im Aufnahme-Thread; der Orchestrator reicht ihn mit
  ``loop.call_soon_threadsafe`` in die Ereignisschleife weiter (ARCH-009).
- Ohne Debugmodus bleibt Audio nur im Speicher (SWR-VOICE-008).
"""

from __future__ import annotations

import contextlib
import os
import queue
import re
import shlex
import threading
import time
import wave
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import numpy as np

from jarvis.config.schema import Vad
from jarvis.sec.umgebung import starte
from jarvis.voice.debug_audio import DebugMitschnitt
from jarvis.voice.vad import RATE, Segment, Segmentierer, Sprachwahrscheinlichkeit, pegel_dbfs

EINSCHWINGZEIT_S = 2.0
PEGEL_HZ = 10
STANDARD_AEC_QUELLE = "echo-cancel-source"
STANDARD_AEC_SENKE = "echo-cancel-sink"
_PEGEL_BODEN_DBFS = -60.0


@dataclass(frozen=True)
class Aeusserung:
    audio: np.ndarray = field(repr=False)
    beginn_s: float
    ende_s: float
    im_mute: bool


@dataclass(frozen=True)
class Ereignis:
    art: str  # sprachbeginn | pausenbeginn | sprachende | echo_fehlt | fehler
    zeit_s: float
    text: str = ""


@dataclass(frozen=True)
class EchoPruefung:
    ok: bool
    quelle: str | None
    meldung: str


class Audioquelle(Protocol):
    def pruefen(self) -> EchoPruefung: ...

    def bloecke(self) -> Iterator[np.ndarray]: ...

    def schliessen(self) -> None: ...


# ── Startprüfung Echo-Unterdrückung ──────────────────────────────────────────


def pruefe_echo_cancel(quelle: str | None, ausfuehren: Callable | None = None) -> EchoPruefung:
    """``module-echo-cancel`` geladen und Quelle vorhanden? Jeder Fehler gilt als „nein“ (fail-closed)."""
    ausfuehren = ausfuehren or starte

    def pactl(*args: str) -> str | None:
        try:
            ergebnis = ausfuehren(["pactl", *args], capture_output=True, text=True, timeout=5,
                                 zusatz_umgebung={"LC_ALL": "C"})
        except Exception:  # pactl fehlt, Zeitüberschreitung u. a. → fail-closed
            return None
        return ergebnis.stdout if ergebnis.returncode == 0 else None

    module = pactl("list", "short", "modules")
    if module is None:
        return EchoPruefung(False, quelle, "pactl nicht verfügbar – kein Zuhören ohne Echo-Unterdrückung")
    zeilen = [z.split("\t") for z in module.splitlines()]
    aec = [z for z in zeilen if len(z) > 1 and z[1] == "module-echo-cancel"]
    if not aec:
        return EchoPruefung(False, quelle, "module-echo-cancel ist nicht geladen – kein Zuhören")
    if quelle is None:
        argumente = dict(a.split("=", 1) for a in shlex.split(aec[0][2] if len(aec[0]) > 2 else "") if "=" in a)
        quelle = argumente.get("source_name", STANDARD_AEC_QUELLE)
    quellen = pactl("list", "short", "sources")
    namen = {z.split("\t")[1] for z in (quellen or "").splitlines() if "\t" in z}
    if quelle not in namen:
        return EchoPruefung(False, quelle, f"echo-bereinigte Quelle {quelle} fehlt – kein Zuhören")
    return EchoPruefung(True, quelle, "")


def lade_echo_cancel(ausfuehren: Callable | None = None, quelle: str = STANDARD_AEC_QUELLE) -> EchoPruefung:
    """Lädt ``module-echo-cancel`` selbst, wenn es fehlt (TASK-088); liefert die Prüfung danach (fail-closed)."""
    vorher = pruefe_echo_cancel(None, ausfuehren)
    if vorher.ok:
        return vorher
    ausfuehren = ausfuehren or starte
    with contextlib.suppress(Exception):
        ausfuehren(["pactl", "load-module", "module-echo-cancel", f"source_name={quelle}",
                    f"sink_name={quelle.removesuffix('-source')}-sink"], capture_output=True, text=True, timeout=10,
                   zusatz_umgebung={"LC_ALL": "C"})
    return pruefe_echo_cancel(None, ausfuehren)


def _source_output_quellen(text: str, pid: int) -> list[str]:
    """Quell-Indizes aller Aufnahmeströme des Prozesses ``pid`` aus ``pactl list source-outputs``."""
    indizes = []
    for block in re.split(r"^Source Output #\d+\s*$", text, flags=re.MULTILINE)[1:]:
        quelle = re.search(r"^\s*Source:\s*(\d+)\s*$", block, flags=re.MULTILINE)
        prozess = re.search(r'application\.process\.id\s*=\s*"(\d+)"', block)
        if quelle and prozess and int(prozess.group(1)) == pid:
            indizes.append(quelle.group(1))
    return indizes


# ── Quellen ──────────────────────────────────────────────────────────────────


def lies_wav(pfad: Path) -> np.ndarray:
    """WAV mit 16 kHz mono 16 Bit als float32 (−1 … 1)."""
    with wave.open(str(pfad), "rb") as w:
        if w.getframerate() != RATE or w.getnchannels() != 1:
            raise ValueError(f"{pfad}: erwartet 16 kHz mono, nicht {w.getframerate()} Hz × {w.getnchannels()}")
        if w.getsampwidth() != 2:
            raise ValueError(f"{pfad}: erwartet 16 Bit")
        daten = w.readframes(w.getnframes())
    return np.frombuffer(daten, dtype="<i2").astype(np.float32) / 32768.0


class DateiQuelle:
    """Aufgezeichnete Datei (oder Array) als Audioquelle; die Aufnahme ist bereits echo-bereinigt."""

    def __init__(self, audio: Path | np.ndarray, *, block: int = 512, stille_vorher_s: float = 0.0,
                 stille_nachher_s: float = 0.0) -> None:
        daten = lies_wav(audio) if isinstance(audio, Path) else np.asarray(audio, dtype=np.float32)
        teile = [np.zeros(int(stille_vorher_s * RATE), np.float32), daten,
                 np.zeros(int(stille_nachher_s * RATE), np.float32)]
        self._audio = np.concatenate(teile)
        self._block = block

    def pruefen(self) -> EchoPruefung:
        return EchoPruefung(True, "datei", "")

    def bloecke(self) -> Iterator[np.ndarray]:
        for start in range(0, len(self._audio), self._block):
            block = self._audio[start:start + self._block]
            if len(block) < self._block:
                block = np.concatenate([block, np.zeros(self._block - len(block), np.float32)])
            yield block

    def schliessen(self) -> None:
        pass


class SounddeviceQuelle:
    """PipeWire-Quelle über PortAudio (``sounddevice``). Die benannte Quelle wird über ``PULSE_SOURCE`` am
    Pulse-Gerät gewählt (ARCH-009 Variante a). Der Rückruf kopiert nur Blöcke in eine Warteschlange."""

    def __init__(self, quelle_name: str | None, *, block: int = 512, geraet: str | int = "pulse", sd=None,
                 ausfuehren: Callable | None = None, schlafen: Callable[[float], None] = time.sleep) -> None:
        self.quelle_name = quelle_name
        self._block = block
        self._geraet = geraet
        self._sd = sd
        self._ausfuehren = ausfuehren
        self._schlafen = schlafen
        self._warteschlange: queue.Queue[np.ndarray | None] = queue.Queue()
        self._stream = None

    def pruefen(self) -> EchoPruefung:
        pruefung = pruefe_echo_cancel(self.quelle_name, self._ausfuehren)
        self.quelle_name = pruefung.quelle
        return pruefung

    def bindung_pruefen(self) -> EchoPruefung:
        """Nach dem Stromstart: hängt unser Aufnahmestrom wirklich an der echo-bereinigten Quelle? Jeder Fehler
        oder eine andere Quelle gilt als „nein“ (fail-closed, ARCH-009 Prüfpunkt 1)."""
        ausfuehren = self._ausfuehren or starte
        name = self.quelle_name

        def pactl(*args: str) -> str | None:
            try:
                ergebnis = ausfuehren(["pactl", *args], capture_output=True, text=True, timeout=5,
                                 zusatz_umgebung={"LC_ALL": "C"})
            except Exception:
                return None
            return ergebnis.stdout if ergebnis.returncode == 0 else None

        meldung = f"Aufnahmestrom hängt nicht an der echo-bereinigten Quelle {name} – kein Zuhören"
        for versuch in range(5):  # der Strom erscheint erst kurz nach dem Start
            if versuch:
                self._schlafen(0.1)
            ausgabe = pactl("list", "source-outputs")
            quellen = pactl("list", "short", "sources")
            if ausgabe is None or quellen is None:
                continue
            index_zu_name = {z.split("\t")[0]: z.split("\t")[1] for z in quellen.splitlines() if z.count("\t") >= 1}
            eigene = _source_output_quellen(ausgabe, os.getpid())
            if eigene:
                ok = name is not None and all(index_zu_name.get(i) == name for i in eigene)
                return EchoPruefung(ok, name, "" if ok else meldung)
        return EchoPruefung(False, name, meldung)

    def bloecke(self) -> Iterator[np.ndarray]:
        sd = self._sd
        if sd is None:
            import sounddevice as sd
        if self.quelle_name:
            os.environ["PULSE_SOURCE"] = self.quelle_name

        def rueckruf(daten, _frames, _zeit, _status) -> None:
            self._warteschlange.put(np.array(daten[:, 0], dtype=np.float32, copy=True))

        self._stream = sd.InputStream(callback=rueckruf, blocksize=self._block, samplerate=RATE, channels=1,
                                      dtype="float32", device=self._geraet)
        try:
            self._stream.start()
            while (block := self._warteschlange.get()) is not None:
                yield block
        finally:  # Leser bricht ab oder Fehler: Mikrofon-Strom nie weiterlaufen lassen
            self.schliessen()

    def schliessen(self) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        self._warteschlange.put(None)


# ── Audioeingang ─────────────────────────────────────────────────────────────


class Audioeingang:
    def __init__(
        self,
        quelle: Audioquelle,
        vad: Sprachwahrscheinlichkeit,
        vad_konfig: Vad,
        bei_aeusserung: Callable[[Aeusserung], None],
        *,
        bei_ereignis: Callable[[Ereignis], None] | None = None,
        bei_pegel: Callable[[float], None] | None = None,
        mitschnitt: DebugMitschnitt | None = None,
        debug: bool = False,
        einschwingzeit_s: float = EINSCHWINGZEIT_S,
        vorlauf_s: float = 0.1,
    ) -> None:
        self._quelle = quelle
        self._vad = vad
        self._bei_aeusserung = bei_aeusserung
        self._bei_ereignis = bei_ereignis or (lambda _e: None)
        self._bei_pegel = bei_pegel or (lambda _p: None)
        self._mitschnitt = mitschnitt
        self._debug = debug
        self._einschwingzeit_s = einschwingzeit_s
        self._segmentierer = Segmentierer(vad_konfig.nachlauf_s, vad_konfig.block_s,
                                          self._melde, self._aeusserung, vorlauf_s=vorlauf_s)
        self._zeit_s = 0.0
        self._pegel_puffer: list[np.ndarray] = []
        self._pegel_samples = 0
        self._gestoppt = threading.Event()
        self._mute_beginn = False
        self.stumm = False

    @property
    def debug(self) -> bool:
        return self._debug

    @debug.setter
    def debug(self, an: bool) -> None:
        self._debug = an
        if not an and self._mitschnitt is not None:
            self._mitschnitt.alle_loeschen()

    def laufen(self) -> bool:
        """Startprüfung, dann Blöcke bis Quellenende oder ``stoppen()``. False = nicht zugehört (fail-closed)."""
        try:
            if self._mitschnitt is not None:
                self._mitschnitt.aufraeumen()  # unabhängig von Echo-Prüfung und Debug (24-h-Grenze, SWR-VOICE-008)
            pruefung = self._quelle.pruefen()
            if not pruefung.ok:
                self._bei_ereignis(Ereignis("echo_fehlt", 0.0, pruefung.meldung))
                return False
            bindung = getattr(self._quelle, "bindung_pruefen", None)
            gebunden = bindung is None
            for block in self._quelle.bloecke():
                if self._gestoppt.is_set():
                    break
                if not gebunden:  # erster Block: der Strom läuft, jetzt prüfen, woran er hängt (ARCH-009)
                    gebunden = True
                    pruefung = bindung()
                    if not pruefung.ok:
                        self._bei_ereignis(Ereignis("echo_fehlt", self._zeit_s, pruefung.meldung))
                        return False
                self.verarbeite(block)
            self._segmentierer.ende(self._zeit_s)
        except Exception as fehler:  # Gerätefehler im Aufnahme-Thread: melden statt still enden
            self._bei_ereignis(Ereignis("fehler", self._zeit_s, f"{type(fehler).__name__}: {fehler}"))
            return False
        finally:
            self._quelle.schliessen()
        return True

    @property
    def zeit_s(self) -> float:
        """Länge des bisher gelesenen Stroms in Sekunden."""
        return self._zeit_s

    def starten(self) -> threading.Thread:
        thread = threading.Thread(target=self.laufen, name="jarvis-audioeingang", daemon=True)
        thread.start()
        return thread

    def stoppen(self) -> None:
        self._gestoppt.set()
        self._quelle.schliessen()

    def verarbeite(self, block: np.ndarray) -> None:
        beginn = self._zeit_s
        self._zeit_s += len(block) / RATE
        self._pegel(block)
        if beginn < self._einschwingzeit_s:
            return  # Echo-Unterdrückung schwingt ein: keine VAD (SWR-VOICE-003)
        self._segmentierer.block(block, self._vad(block), beginn)

    def _pegel(self, block: np.ndarray) -> None:
        self._pegel_puffer.append(block)
        self._pegel_samples += len(block)
        je_meldung = RATE // PEGEL_HZ
        if self._pegel_samples < je_meldung:
            return
        daten = np.concatenate(self._pegel_puffer)
        self._bei_pegel(float(np.clip(1.0 - pegel_dbfs(daten[:je_meldung]) / _PEGEL_BODEN_DBFS, 0.0, 1.0)))
        rest = daten[je_meldung:]
        self._pegel_puffer = [rest]
        self._pegel_samples = len(rest)

    def _melde(self, art: str, zeit_s: float) -> None:
        if art == "sprachbeginn":
            self._mute_beginn = self.stumm  # Mute gilt ab Sprachbeginn für die ganze Äußerung
        self._bei_ereignis(Ereignis(art, zeit_s))

    def _aeusserung(self, segment: Segment) -> None:
        aeusserung = Aeusserung(segment.audio, segment.beginn_s, segment.ende_s, self.stumm or self._mute_beginn)
        if self._debug and not aeusserung.im_mute and self._mitschnitt is not None:
            self._mitschnitt.speichern(aeusserung.audio)
            if not self._debug:  # „Debug aus“ kam während des Speicherns: Datei dennoch löschen
                self._mitschnitt.alle_loeschen()
        self._bei_aeusserung(aeusserung)
