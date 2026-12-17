"""TASK-020 mit echten Aufnahmen des PO (SPIKE-003/014) und Silero-VAD – nur lokal.

Die Aufnahmen liegen außerhalb des Repos (``~/.local/share/jarvis-dev/spike-003``, anders:
``JARVIS_AUFNAHMEN``); das Silero-Modell kommt aus der Spike-Umgebung (anders: ``JARVIS_SILERO_VAD``).
Fehlt eins davon (z. B. in der CI), werden die Tests mit Grund übersprungen. Die Dateien werden nur gelesen.
Pfade werden beim Import festgehalten, weil die Leitplanken ``HOME`` je Test umlenken.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from jarvis.config.schema import Vad
from jarvis.voice.audio_in import Audioeingang, DateiQuelle
from jarvis.voice.vad import SileroVad

_SPIKE = Path(os.path.expanduser("~")) / ".local" / "share" / "jarvis-dev" / "spike-003"
AUFNAHMEN = Path(os.getenv("JARVIS_AUFNAHMEN") or _SPIKE)
SILERO = Path(
    os.getenv("JARVIS_SILERO_VAD")
    or _SPIKE / "venv" / "lib" / "python3.12" / "site-packages" / "faster_whisper" / "assets" / "silero_vad_v6.onnx"
)
KONFIG = Vad(nachlauf_s=0.3, block_s=0.032)
EINSCHWINGZEIT_S = 2.0


def _voraussetzung(*pfade: Path) -> None:
    for pfad in (SILERO, *pfade):
        if not pfad.exists():
            pytest.skip(f"echte Aufnahme bzw. Silero-Modell fehlt: {pfad}")


def _lauf(datei: Path, **kwargs):
    aeusserungen: list = []
    ereignisse: list = []
    eingang = Audioeingang(DateiQuelle(datei, **kwargs), SileroVad(SILERO), KONFIG, aeusserungen.append,
                           bei_ereignis=ereignisse.append, einschwingzeit_s=EINSCHWINGZEIT_S)
    assert eingang.laufen() is True
    return aeusserungen, ereignisse


@pytest.mark.parametrize("nr", range(1, 11))
def test_swr_voice_001_echte_aufnahmen(nr):
    """10/10: Nach Start und Einschwingzeit wird die Äußerung ohne Schlüsselwort übergeben."""
    datei = AUFNAHMEN / "aufnahmen" / f"s{nr:02d}.wav"
    _voraussetzung(datei)
    aeusserungen, _ = _lauf(datei, stille_vorher_s=EINSCHWINGZEIT_S + 0.5, stille_nachher_s=0.5)
    assert len(aeusserungen) == 1
    assert len(aeusserungen[0].audio) / 16000 >= 0.5


def test_swr_voice_003_echte_echo_laeufe():
    """≥ 9 von 10 Läufen: nach 2 s Einschwingzeit keine VAD-Auslösung und keine Äußerung, während Jarvis spricht."""
    meta_datei = AUFNAHMEN / "echo" / "meta-d14.json"
    _voraussetzung(meta_datei)
    laeufe = json.loads(meta_datei.read_text(encoding="utf-8"))["laeufe"]
    assert len(laeufe) == 10
    sauber = 0
    for lauf in laeufe:
        aeusserungen, ereignisse = _lauf(AUFNAHMEN / "echo" / lauf["datei"])
        a0 = lauf["rede_start_s"] + EINSCHWINGZEIT_S
        b = lauf["rede_start_s"] + lauf["rede_dauer_s"]
        fremd = [e for e in ereignisse if e.art == "sprachbeginn" and a0 <= e.zeit_s < b]
        fremd += [a for a in aeusserungen if a.ende_s > a0 and a.beginn_s < b]
        sauber += not fremd
    print(f"Echo-Test: {sauber}/10 Läufe ohne Auslösung")
    assert sauber >= 9
