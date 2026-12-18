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
        self.umgebungen: list = []
        self.ausgaben = {("list", "short", "sources"): QUELLEN}
        if source_outputs is not None:
            self.ausgaben[("list", "source-outputs")] = source_outputs

    def __call__(self, args, **kwargs):
        self.umgebungen.append(kwargs.get("zusatz_umgebung"))
        text = self.ausgaben.get(tuple(args[1:]))
        if text is not None and args[1:] == ["list", "source-outputs"] and (kwargs.get("zusatz_umgebung") or {}).get(
                "LC_ALL") != "C":
            text = text.replace("Source Output", "Quellausgabe").replace("Source:", "Quelle:")  # de_DE.UTF-8
        return subprocess.CompletedProcess(args, 0 if text is not None else 1, stdout=text or "", stderr="")


class _Strom:
    def __init__(self, **kwargs) -> None:
        self.callback = kwargs["callback"]

    def start(self) -> None:
        for _ in range(4):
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
    ende = threading.Event()
    eingang._bei_pegel = lambda _p: ende.set()  # erster Pegel = Blöcke werden verarbeitet (kein Timing-Raten)
    thread = eingang.starten()
    assert ende.wait(5)  # Blöcke wurden verarbeitet, die Bindung war also geprüft und gut
    eingang.stoppen()
    thread.join(5)
    assert "echo_fehlt" not in [e.art for e in ereignisse]


def test_pactl_laeuft_mit_lc_all_c_und_deutsche_ausgabe_wird_nicht_verlangt(monkeypatch):
    monkeypatch.delenv("PULSE_SOURCE", raising=False)
    pactl = _Pactl(_source_outputs(70))
    quelle = SounddeviceQuelle("jarvis_aec_quelle", sd=_sd(), ausfuehren=pactl, schlafen=lambda _s: None)
    assert quelle.bindung_pruefen().ok is True
    assert pactl.umgebungen and all(u == {"LC_ALL": "C"} for u in pactl.umgebungen)


def test_strom_erscheint_erst_beim_dritten_versuch(monkeypatch):
    monkeypatch.delenv("PULSE_SOURCE", raising=False)
    pactl = _Pactl(_source_outputs(70))
    gut = pactl.ausgaben[("list", "source-outputs")]
    antworten = iter(["", "Source Output #1\n\tSource: 70\n", gut])

    def verzoegert(args, **kwargs):
        if args[1:] == ["list", "source-outputs"]:
            pactl.ausgaben[("list", "source-outputs")] = next(antworten)
        return pactl(args, **kwargs)

    pausen: list = []
    quelle = SounddeviceQuelle("jarvis_aec_quelle", sd=_sd(), ausfuehren=verzoegert, schlafen=pausen.append)
    assert quelle.bindung_pruefen().ok is True
    assert len(pausen) == 2


def test_mehrere_eigene_straeme_alle_muessen_an_der_echo_quelle_haengen(monkeypatch):
    monkeypatch.delenv("PULSE_SOURCE", raising=False)
    zwei_gut = _source_outputs(70) + _source_outputs(70).replace("#12", "#13")
    gemischt = _source_outputs(70) + _source_outputs(48).replace("#12", "#13")
    assert _sounddevice_quelle(zwei_gut).bindung_pruefen().ok is True
    assert _sounddevice_quelle(gemischt).bindung_pruefen().ok is False


class _KaputteQuelle:
    def pruefen(self) -> EchoPruefung:
        return EchoPruefung(True, "x", "")

    def bloecke(self):
        yield np.zeros(512, dtype=np.float32)
        raise OSError("Gerät weg")

    def schliessen(self) -> None:
        pass


# ── Strom schließen, Fehler beim Aufräumen ───────────────────────────────────


class _MerkSchliessen(_KaputteQuelle):
    def __init__(self) -> None:
        self.geschlossen = 0

    def schliessen(self) -> None:
        self.geschlossen += 1


def test_nach_geraetefehler_wird_die_quelle_geschlossen():
    quelle = _MerkSchliessen()
    eingang, _, ereignisse = _eingang_mit(quelle)
    assert eingang.laufen() is False
    assert quelle.geschlossen >= 1
    assert "fehler" in [e.art for e in ereignisse]


def test_nach_vad_fehler_wird_die_quelle_geschlossen():
    quelle = _MerkSchliessen()

    def kaputt(_block):
        raise RuntimeError("VAD")

    eingang, _, ereignisse = _eingang_mit(quelle)
    eingang._vad = kaputt
    assert eingang.laufen() is False
    assert quelle.geschlossen >= 1


def test_sounddevice_quelle_stoppt_den_strom_wenn_der_leser_abbricht(monkeypatch):
    monkeypatch.delenv("PULSE_SOURCE", raising=False)
    gestoppt: list = []

    class Strom(_Strom):
        def stop(self) -> None:
            gestoppt.append("stop")

        def close(self) -> None:
            gestoppt.append("close")

    quelle = SounddeviceQuelle("jarvis_aec_quelle", sd=types.SimpleNamespace(InputStream=Strom))
    bloecke = quelle.bloecke()
    next(bloecke)
    bloecke.close()  # Leser bricht ab (Ausnahme im Verbraucher)
    assert gestoppt == ["stop", "close"]


def test_fehler_in_aufraeumen_erzeugt_fehlerereignis():
    class Kaputt(DebugMitschnitt):
        def aufraeumen(self) -> int:
            raise PermissionError("Verzeichnis")

    eingang, _, ereignisse = _eingang_mit(DateiQuelle(stille(0.2)), mitschnitt=Kaputt(SimulierteUhr(START)))
    assert eingang.laufen() is False
    assert [e.art for e in ereignisse] == ["fehler"]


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
