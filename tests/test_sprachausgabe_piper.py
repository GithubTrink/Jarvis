"""TASK-022 / SWR-VOICE-005: echte Piper-Synthese bei gesperrtem Netz, Stimme de_DE-thorsten aus der Konfiguration.

Die Netzsperre aus ``tests/leitplanken.py`` ist in jedem Test aktiv. Die Stimme wird nie heruntergeladen: Fehlt sie
im Entwicklungsverzeichnis (oder in ``JARVIS_TEST_STIMMEN``), wird der Test übersprungen.
"""

from __future__ import annotations

import os
import socket
from pathlib import Path

import numpy as np
import pytest

from jarvis.config import lade
from jarvis.voice.audio_aus import FakeSenke
from jarvis.voice.tts import aus_konfiguration
from tests.leitplanken import NetzGesperrtFehler

# beim Import festhalten, bevor die Leitplanken HOME auf ein Testverzeichnis umlenken
STIMMEN = Path(os.environ.get("JARVIS_TEST_STIMMEN")
               or Path.home() / ".local" / "share" / "jarvis-dev" / "spike-003" / "modelle" / "piper")


@pytest.fixture(scope="module")
def konf():
    return lade()


@pytest.fixture
def sprecher(konf):
    if not (STIMMEN / f"{konf.audio.stimme}.onnx").is_file():
        pytest.skip(f"Piper-Stimme {konf.audio.stimme} nicht unter {STIMMEN} eingerichtet")
    pytest.importorskip("piper_tts")
    return aus_konfiguration(konf, verzeichnis=STIMMEN, senke=FakeSenke())


def test_sprachausgabe_bei_gesperrtem_netz_mit_thorsten(konf, sprecher):
    with pytest.raises(NetzGesperrtFehler):  # Netzsperre ist wirklich aktiv
        socket.create_connection(("1.1.1.1", 443), timeout=0.1)

    assert konf.audio.stimme == "de_DE-thorsten-medium"
    synthese = sprecher.synthese
    assert synthese.stimme == konf.audio.stimme
    assert synthese.sprache == "de_DE" and synthese.datensatz == "thorsten"

    ergebnis = sprecher.sprich("Guten Morgen. Ich bin Jarvis und spreche ohne Netz.")
    senke: FakeSenke = sprecher.senke
    assert not ergebnis.abgebrochen and ergebnis.saetze == 2
    assert senke.rate == synthese.rate == 22050
    dauer = senke.samples.size / senke.rate
    assert 1.0 < dauer < 10.0
    rms = float(np.sqrt(np.mean(senke.samples ** 2)))
    assert rms > 0.01  # hörbares Audio, keine Stille
    assert np.max(np.abs(senke.samples)) <= konf.audio.lautstaerke + 1e-6
    # Anfangsstille abgeschnitten (SPIKE-041): erstes Sample ist hörbar (Schwelle vor der Lautstärke)
    assert abs(senke.samples[0]) > 0.02 * konf.audio.lautstaerke


class _StoppNachEinemBlock(FakeSenke):
    def __init__(self) -> None:
        super().__init__()
        self.sprecher = None

    def schreibe(self, block):
        super().schreibe(block)
        self.sprecher.stopp()


def test_echte_ausgabe_mitten_im_satz_stoppen(konf):
    if not (STIMMEN / f"{konf.audio.stimme}.onnx").is_file():
        pytest.skip(f"Piper-Stimme {konf.audio.stimme} nicht unter {STIMMEN} eingerichtet")
    senke = _StoppNachEinemBlock()
    sprecher = aus_konfiguration(konf, verzeichnis=STIMMEN, senke=senke)
    senke.sprecher = sprecher
    ergebnis = sprecher.sprich("Das ist ein ziemlich langer Satz, der mittendrin abgebrochen wird.")
    assert ergebnis.abgebrochen and len(senke.bloecke) == 1 and senke.geleert
