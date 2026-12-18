"""TASK-057: Audioeingang härten (Kritiker TASK-020 F-01..F-04).

Kein Mikrofon, kein echtes ``pactl``: nachgebautes ``pactl`` und ein Ersatz für ``sounddevice``.
"""

from __future__ import annotations

import os
import subprocess
import threading
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

from jarvis.config.schema import Vad
from jarvis.core.uhr import SimulierteUhr
from jarvis.voice.audio_in import Audioeingang, DateiQuelle, EchoPruefung, SounddeviceQuelle
from jarvis.voice.debug_audio import DebugMitschnitt
from jarvis.voice.vad import EnergieVad
from tests.audio_synthetisch import sprachersatz, stille

START = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)
KONFIG = Vad(nachlauf_s=0.3, block_s=0.032)
QUELLEN = ("48\talsa_input.usb-CMEDIA.mono-fallback\tPipeWire\ts16le 1ch 48000Hz\tSUSPENDED\n"
           "70\tjarvis_aec_quelle\tPipeWire\tfloat32le 1ch 16000Hz\tRUNNING\n")


def _source_outputs(quelle_index: int, pid: int | None = None) -> str:
    pid = os.getpid() if pid is None else pid
    return (f"Source Output #12\n\tDriver: PipeWire\n\tClient: 55\n\tSource: {quelle_index}\n"
            f"\tProperties:\n\t\tapplication.process.id = \"{pid}\"\n\t\tmedia.name = \"Record\"\n")


class _Pactl:
    def __init__(self, source_outputs: str | None) -> None:
        self.ausgaben = {("list", "short", "sources"): QUELLEN}
        if source_outputs is not None:
            self.ausgaben[("list", "source-outputs")] = source_outputs

    def __call__(self, args, **kwargs):
        text = self.ausgaben.get(tuple(args[1:]))
        return subprocess.CompletedProcess(args, 0 if text is not None else 1, stdout=text or "", stderr="")


class _Strom:
    def __init__(self, **kwargs) -> None:
        self.callback = kwargs["callback"]

    def start(self) -> None:
        for _ in range(3):
            self.callback(np.zeros((512, 1), dtype=np.float32), 512, None, None)

    def stop(self) -> None:
        pass

    def close(self) -> None:
        pass


def _sd():
    return types.SimpleNamespace(InputStream=_Strom)


def _eingang_mit(quelle, **kwargs):
    aeusserungen: list = []
    ereignisse: list = []
    eingang = Audioeingang(quelle, EnergieVad(), KONFIG, aeusserungen.append, bei_ereignis=ereignisse.append,
                           einschwingzeit_s=0.0, **kwargs)
    return eingang, aeusserungen, ereignisse


# ── F-01: Quellbindung ───────────────────────────────────────────────────────


def _sounddevice_quelle(source_outputs: str | None) -> SounddeviceQuelle:
    return SounddeviceQuelle("jarvis_aec_quelle", sd=_sd(), ausfuehren=_Pactl(source_outputs),
                             schlafen=lambda _s: None)


def test_strom_an_falscher_quelle_meldet_echo_fehlt_und_hoert_nicht_zu(monkeypatch):
    monkeypatch.delenv("PULSE_SOURCE", raising=False)
    quelle = _sounddevice_quelle(_source_outputs(48))  # Strom hängt am rohen Mikrofon
    eingang, aeusserungen, ereignisse = _eingang_mit(quelle)
    quelle.pruefen = lambda: EchoPruefung(True, "jarvis_aec_quelle", "")  # Modul und Quelle sind vorhanden
    assert eingang.laufen() is False
    assert [e.art for e in ereignisse] == ["echo_fehlt"]
    assert "jarvis_aec_quelle" in ereignisse[0].text
    assert aeusserungen == []


def test_strom_ohne_source_output_gilt_als_nicht_gebunden(monkeypatch):
    monkeypatch.delenv("PULSE_SOURCE", raising=False)
    quelle = _sounddevice_quelle(None)  # pactl list source-outputs scheitert
    assert quelle.bindung_pruefen().ok is False
    assert _sounddevice_quelle(_source_outputs(70, pid=1)).bindung_pruefen().ok is False  # fremder Prozess


def test_strom_an_echo_quelle_wird_zugelassen(monkeypatch):
    monkeypatch.delenv("PULSE_SOURCE", raising=False)
    quelle = _sounddevice_quelle(_source_outputs(70))
    assert quelle.bindung_pruefen().ok is True
    quelle.pruefen = lambda: EchoPruefung(True, "jarvis_aec_quelle", "")
    eingang, _, ereignisse = _eingang_mit(quelle)
    thread = eingang.starten()
    eingang.stoppen()
    thread.join(5)
    assert "echo_fehlt" not in [e.art for e in ereignisse]


# ── F-02: Löschung über Neustart ─────────────────────────────────────────────


def _dateien(mitschnitt: DebugMitschnitt) -> list[Path]:
    return mitschnitt.dateien()


def test_mitschnitt_23_h_alt_beim_start_wird_eine_stunde_spaeter_geloescht():
    alt = DebugMitschnitt(SimulierteUhr(START))
    alt.speichern(np.zeros(160, dtype=np.float32))
    uhr = SimulierteUhr(START + timedelta(hours=23))  # Neustart
    neu = DebugMitschnitt(uhr)
    assert neu.aufraeumen() == 0
    assert len(_dateien(neu)) == 1
    uhr.vorspulen(timedelta(minutes=59))
    assert len(_dateien(neu)) == 1
    uhr.vorspulen(timedelta(minutes=2))
    assert _dateien(neu) == []


def test_start_mit_debug_aus_loescht_nach_ablauf_ebenfalls():
    DebugMitschnitt(SimulierteUhr(START)).speichern(np.zeros(160, dtype=np.float32))
    uhr = SimulierteUhr(START + timedelta(hours=23))
    mitschnitt = DebugMitschnitt(uhr)
    eingang = Audioeingang(DateiQuelle(stille(0.2)), EnergieVad(), KONFIG, lambda _a: None, mitschnitt=mitschnitt,
                           debug=False, einschwingzeit_s=0.0)
    assert eingang.laufen() is True
    assert len(_dateien(mitschnitt)) == 1
    uhr.vorspulen(timedelta(hours=1, minutes=1))
    assert _dateien(mitschnitt) == []


def test_aufraeumen_laeuft_auch_ohne_bestandene_echo_pruefung():
    DebugMitschnitt(SimulierteUhr(START)).speichern(np.zeros(160, dtype=np.float32))
    mitschnitt = DebugMitschnitt(SimulierteUhr(START + timedelta(hours=25)))

    class OhneEcho(DateiQuelle):
        def pruefen(self) -> EchoPruefung:
            return EchoPruefung(False, "x", "kein Echo")

    eingang = Audioeingang(OhneEcho(stille(0.2)), EnergieVad(), KONFIG, lambda _a: None, mitschnitt=mitschnitt)
    assert eingang.laufen() is False
    assert _dateien(mitschnitt) == []


def test_aufraeumen_ueberspringt_fremde_dateinamen():
    mitschnitt = DebugMitschnitt(SimulierteUhr(START))
    mitschnitt.speichern(np.zeros(160, dtype=np.float32))
    fremd = mitschnitt.verzeichnis / "aeusserung-kaputt.wav"
    fremd.write_bytes(b"")
    assert DebugMitschnitt(SimulierteUhr(START + timedelta(hours=25))).aufraeumen() == 1
    assert fremd.exists()


# ── F-03: Fehler im Aufnahme-Thread ──────────────────────────────────────────


class _KaputteQuelle:
    def pruefen(self) -> EchoPruefung:
        return EchoPruefung(True, "x", "")

    def bloecke(self):
        yield np.zeros(512, dtype=np.float32)
        raise OSError("Gerät weg")

    def schliessen(self) -> None:
        pass


def test_geraetefehler_im_aufnahme_thread_erzeugt_fehlerereignis(monkeypatch):
    unbehandelt: list = []
    monkeypatch.setattr(threading, "excepthook", unbehandelt.append)
    eingang, _, ereignisse = _eingang_mit(_KaputteQuelle())
    thread = eingang.starten()
    thread.join(5)
    assert not thread.is_alive()
    assert unbehandelt == []
    fehler = [e for e in ereignisse if e.art == "fehler"]
    assert len(fehler) == 1
    assert "OSError" in fehler[0].text


# ── F-04: Debug aus beim Speichern, Mute ab Sprachbeginn ─────────────────────


def test_debug_aus_waehrend_des_speicherns_loescht_die_datei_dennoch():
    uhr = SimulierteUhr(START)
    mitschnitt = DebugMitschnitt(uhr)
    audio = np.concatenate([stille(0.5), sprachersatz(3), stille(1.0)])
    eingang, aeusserungen, _ = _eingang_mit(DateiQuelle(audio), mitschnitt=mitschnitt, debug=True)
    echtes_speichern = mitschnitt.speichern

    def speichern_und_debug_aus(*args, **kwargs):
        eingang.debug = False  # „Debug aus“ löscht alles, bevor die Datei fertig geschrieben ist (anderer Thread)
        return echtes_speichern(*args, **kwargs)

    mitschnitt.speichern = speichern_und_debug_aus
    eingang.laufen()
    assert len(aeusserungen) == 1
    assert _dateien(mitschnitt) == []


def test_aeusserung_die_im_mute_beginnt_wird_nicht_mitgeschnitten():
    uhr = SimulierteUhr(START)
    mitschnitt = DebugMitschnitt(uhr)
    audio = np.concatenate([stille(0.5), sprachersatz(4), stille(1.0)])
    ereignisse: list = []
    aeusserungen: list = []

    def bei_ereignis(e):
        ereignisse.append(e)
        if e.art == "pausenbeginn":
            eingang.stumm = False  # Mute endet mitten in der Äußerung

    eingang = Audioeingang(DateiQuelle(audio), EnergieVad(), KONFIG, aeusserungen.append,
                           bei_ereignis=bei_ereignis, mitschnitt=mitschnitt, debug=True, einschwingzeit_s=0.0)
    eingang.stumm = True
    eingang.laufen()
    assert len(aeusserungen) == 1
    assert aeusserungen[0].im_mute is True
    assert _dateien(mitschnitt) == []
