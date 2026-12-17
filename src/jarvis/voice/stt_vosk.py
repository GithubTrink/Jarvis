"""Adapter Vosk small mit fester Wortliste – nur „Jarvis weiter“ im Mute (ARCH-001).

Die Grammatik enthält nur die Wendung und ``[unk]``; alles andere ergibt leeren Text.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from jarvis.voice.steuerwort import normalisiere
from jarvis.voice.stt import RATE

WEITER = "jarvis weiter"


class VoskWeiter:
    def __init__(self, ordner: Path, saetze: Sequence[str] = (WEITER,), rate: int = RATE, *, modul=None) -> None:
        if modul is None:
            import vosk as modul
        modul.SetLogLevel(-1)
        self._modul = modul
        self._modell = modul.Model(str(ordner))
        self._grammatik = json.dumps([*saetze, "[unk]"])
        self._rate = rate

    def erkenne(self, audio: np.ndarray) -> str:
        rec = self._modul.KaldiRecognizer(self._modell, self._rate, self._grammatik)
        pcm = (np.clip(np.asarray(audio, dtype=np.float32), -1.0, 1.0) * 32767).astype("<i2")
        rec.AcceptWaveform(pcm.tobytes())
        text = json.loads(rec.FinalResult()).get("text", "")
        return " ".join(w for w in text.split() if w != "[unk]")

    def ist_weiter(self, audio: np.ndarray) -> bool:
        return normalisiere(self.erkenne(audio)) == WEITER.split()
