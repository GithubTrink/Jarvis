"""Piper-Adapter der Sprachausgabe (ARCH-012, ARCH-001): Stimme aus der Konfiguration, lokal, ohne Download.

Piper läuft im Prozess (ARCH-009: Synthese im Thread-Pool, onnxruntime gibt die GIL frei, 1–2 Threads).
Die Stimme wird nur aus dem Modellverzeichnis geladen; fehlt sie, gibt es eine klare Meldung statt eines
Downloads (SD-01). piper-tts ist GPL-3.0 und nur für den privaten Einsatz freigegeben.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path

import numpy as np

THREADS = 2
_NAME = re.compile(r"[A-Za-z0-9_-]+")


class StimmeFehlt(FileNotFoundError):
    """Die konfigurierte Piper-Stimme ist nicht eingerichtet."""


def stimmen_verzeichnis() -> Path:
    basis = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(basis) / "jarvis" / "modelle" / "piper"


class PiperSynthese:
    def __init__(self, stimme: str, verzeichnis: Path) -> None:
        if not _NAME.fullmatch(stimme):
            raise ValueError(f"Ungültiger Stimmenname {stimme!r}")
        modell = Path(verzeichnis) / f"{stimme}.onnx"
        if not modell.is_file():
            raise StimmeFehlt(f"Piper-Stimme {stimme} fehlt unter {verzeichnis} (Einrichtung ausführen)")
        import onnxruntime
        from piper_tts import PiperConfig, PiperVoice

        with open(f"{modell}.json", encoding="utf-8") as datei:
            roh = json.load(datei)
        optionen = onnxruntime.SessionOptions()
        optionen.intra_op_num_threads = THREADS
        optionen.inter_op_num_threads = 1
        self._stimme = PiperVoice(
            config=PiperConfig.from_dict(roh),
            session=onnxruntime.InferenceSession(str(modell), sess_options=optionen,
                                                 providers=["CPUExecutionProvider"]),
            download_dir=Path(verzeichnis),
        )
        self.stimme = stimme
        self.rate: int = self._stimme.config.sample_rate
        self.sprache: str = roh.get("language", {}).get("code", "")
        self.datensatz: str = roh.get("dataset", "")

    def saetze(self, text: str) -> Iterator[np.ndarray]:
        for stueck in self._stimme.synthesize(text):
            yield np.asarray(stueck.audio_float_array, dtype=np.float32)
