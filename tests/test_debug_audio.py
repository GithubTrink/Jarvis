"""TASK-020 / SWR-VOICE-008: Audio nur im Debugmodus speichern, nie im Mute, Löschung nach 24 h und bei „Debug aus“.

Das Datenverzeichnis ist über ``XDG_DATA_HOME`` das temporäre Verzeichnis der Leitplanken (tests/conftest.py).
"""

from __future__ import annotations

import os
import stat
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

from jarvis.config.schema import Vad
from jarvis.pfade import debug_verzeichnis, jarvis_home
from jarvis.voice.audio_in import Audioeingang, DateiQuelle
from jarvis.voice.debug_audio import DebugMitschnitt, datenverzeichnis
from jarvis.voice.vad import EnergieVad
from tests.audio_synthetisch import sprachersatz, stille
from tests.hilfen import SimulierteUhr

START = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)
KONFIG = Vad(nachlauf_s=0.3, block_s=0.032)


def _daten() -> Path:
    return Path(os.environ["JARVIS_DEBUG_DIR"])


def _alle_dateien() -> list[Path]:
    """Alle Dateien im Debugverzeichnis und im gesamten Datenverzeichnis ``jarvis_home()`` (SWR-VOICE-008)."""
    gefunden = {p for wurzel in (_daten(), jarvis_home()) if wurzel.exists() for p in wurzel.rglob("*") if p.is_file()}
    return sorted(gefunden)


def _dialog(uhr: SimulierteUhr, *, debug: bool, mute_ab: int | None = None) -> tuple[Audioeingang, list]:
    """Dialog von 10 Äußerungen; ab Äußerung ``mute_ab`` (1-basiert) schaltet der Orchestrator stumm."""
    teile = [stille(0.5)]
    for i in range(10):
        teile += [sprachersatz(3 + i % 3, frequenz=150 + 10 * i), stille(0.8)]
    aeusserungen: list = []
    eingang: Audioeingang

    def an_orchestrator(aeusserung):
        aeusserungen.append(aeusserung)
        uhr.vorspulen(60)
        if mute_ab is not None and len(aeusserungen) == mute_ab - 1:
            eingang.stumm = True

    eingang = Audioeingang(DateiQuelle(np.concatenate(teile)), EnergieVad(), KONFIG, an_orchestrator,
                           mitschnitt=DebugMitschnitt(uhr), debug=debug, einschwingzeit_s=0.0)
    assert eingang.laufen() is True
    assert len(aeusserungen) == 10
    return eingang, aeusserungen


def test_swr_voice_008_ohne_debug_keine_audiodatei():
    uhr = SimulierteUhr(START)
    _dialog(uhr, debug=False)
    assert _alle_dateien() == []


def test_swr_voice_008_mit_debug_dateien_ausser_im_mute():
    uhr = SimulierteUhr(START)
    _, aeusserungen = _dialog(uhr, debug=True, mute_ab=8)
    assert [a.im_mute for a in aeusserungen] == [False] * 7 + [True] * 3
    dateien = _alle_dateien()
    assert len(dateien) == 7
    verzeichnis = debug_verzeichnis() / "audio"
    assert all(d.parent == verzeichnis and d.suffix == ".wav" for d in dateien)
    assert stat.S_IMODE(verzeichnis.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(d.stat().st_mode) == 0o600 for d in dateien)


def test_swr_voice_008_debug_dateien_nach_24_h_geloescht():
    uhr = SimulierteUhr(START)
    _dialog(uhr, debug=True)
    assert len(_alle_dateien()) == 10
    uhr.vorspulen(timedelta(hours=23))
    assert len(_alle_dateien()) == 10
    uhr.vorspulen(timedelta(hours=1, minutes=10))
    assert _alle_dateien() == []


def test_swr_voice_008_debug_aus_loescht_sofort():
    uhr = SimulierteUhr(START)
    eingang, _ = _dialog(uhr, debug=True)
    assert len(_alle_dateien()) == 10
    eingang.debug = False
    assert _alle_dateien() == []
    assert eingang.debug is False
    uhr.vorspulen(timedelta(hours=25))  # abgebrochene Zeitgeber laufen ins Leere


def test_debug_an_nach_aus_speichert_wieder():
    uhr = SimulierteUhr(START)
    eingang, _ = _dialog(uhr, debug=False)
    eingang.debug = True
    assert eingang.debug is True
    mitschnitt = DebugMitschnitt(uhr)
    mitschnitt.speichern(np.zeros(160, dtype=np.float32))
    assert len(mitschnitt.dateien()) == 1


def test_debug_ohne_mitschnitt_speichert_nichts():
    aeusserungen: list = []
    audio = np.concatenate([stille(0.5), sprachersatz(3), stille(1.0)])
    eingang = Audioeingang(DateiQuelle(audio), EnergieVad(), KONFIG, aeusserungen.append, debug=True,
                           einschwingzeit_s=0.0)
    eingang.laufen()
    eingang.debug = False
    assert len(aeusserungen) == 1
    assert _alle_dateien() == []


def test_aufraeumen_beim_start_loescht_alte_dateien_eines_frueheren_laufs():
    alt = DebugMitschnitt(SimulierteUhr(START))
    alt.speichern(np.zeros(160, dtype=np.float32))
    fremd = alt.verzeichnis / "notiz.txt"
    fremd.write_text("bleibt")
    neu = DebugMitschnitt(SimulierteUhr(START + timedelta(hours=25)))
    assert neu.aufraeumen() == 1
    assert neu.dateien() == []
    assert fremd.exists()


def test_aufraeumen_behaelt_junge_dateien_und_ohne_verzeichnis_nichts_zu_tun():
    uhr = SimulierteUhr(START)
    mitschnitt = DebugMitschnitt(uhr)
    assert mitschnitt.aufraeumen() == 0
    assert mitschnitt.alle_loeschen() == 0
    mitschnitt.speichern(np.zeros(160, dtype=np.float32))
    assert DebugMitschnitt(SimulierteUhr(START + timedelta(hours=1))).aufraeumen() == 0


def test_zwei_dateien_in_derselben_zeit_ueberschreiben_sich_nicht():
    mitschnitt = DebugMitschnitt(SimulierteUhr(START))
    a = mitschnitt.speichern(np.zeros(160, dtype=np.float32))
    b = mitschnitt.speichern(np.zeros(160, dtype=np.float32))
    assert a != b
    assert len(mitschnitt.dateien()) == 2


def test_datei_ist_16_khz_mono_wav():
    import wave

    datei = DebugMitschnitt(SimulierteUhr(START)).speichern(np.full(1600, 0.5, dtype=np.float32))
    with wave.open(str(datei)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()) == (16000, 1, 2, 1600)


def test_datenverzeichnis_ohne_xdg(monkeypatch, tmp_path):
    monkeypatch.delenv("JARVIS_HOME")
    monkeypatch.setenv("HOME", str(tmp_path))
    assert datenverzeichnis() == tmp_path / ".jarvis"


def test_aufbewahrung_hoechstens_24_h():
    with pytest.raises(ValueError, match="24"):
        DebugMitschnitt(SimulierteUhr(START), aufbewahrung=timedelta(hours=25))
