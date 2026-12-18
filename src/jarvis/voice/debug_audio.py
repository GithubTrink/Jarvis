"""Debug-Mitschnitt des Audioeingangs (SWR-VOICE-008, P-08): nur bei Debug an, höchstens 24 h.

Dateien liegen unter ``<Datenverzeichnis>/debug/audio/`` (Verzeichnis 0700, Dateien 0600). Der Zeitpunkt steht
im Dateinamen (Zeit der ``Uhr``), damit die Löschung auch mit simulierter Uhr und nach einem Neustart greift:
je Datei ein Zeitgeber über die Aufbewahrung, dazu ``aufraeumen()`` beim Start. „Debug aus“ löscht alles.
Ob überhaupt gespeichert wird (Debug an, nicht im Mute), entscheidet der Audioeingang.
"""

from __future__ import annotations

import os
import threading
import wave
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from jarvis.core.uhr import Uhr, Zeitgeber

AUFBEWAHRUNG_MAX = timedelta(hours=24)
_FORMAT = "%Y%m%dT%H%M%S%f%z"
_PRAEFIX = "aeusserung-"


def datenverzeichnis() -> Path:
    basis = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(basis) / "jarvis"


class DebugMitschnitt:
    def __init__(self, uhr: Uhr, verzeichnis: Path | None = None, aufbewahrung: timedelta = AUFBEWAHRUNG_MAX) -> None:
        if aufbewahrung > AUFBEWAHRUNG_MAX:
            raise ValueError("Debug-Audio wird höchstens 24 h aufbewahrt")
        self._uhr = uhr
        self.verzeichnis = verzeichnis or datenverzeichnis() / "debug" / "audio"
        self._aufbewahrung = aufbewahrung
        self._zeitgeber: dict[Path, Zeitgeber] = {}
        self._sperre = threading.Lock()

    def speichern(self, audio: np.ndarray, rate: int = 16000) -> Path:
        self.verzeichnis.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.verzeichnis.chmod(0o700)
        stempel = self._uhr.jetzt().strftime(_FORMAT)
        with self._sperre:
            nr = 0
            while (pfad := self.verzeichnis / f"{_PRAEFIX}{stempel}-{nr}.wav").exists():
                nr += 1
            fd = os.open(pfad, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as datei, wave.open(datei, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes((np.clip(audio, -1.0, 1.0) * 32767).astype("<i2").tobytes())
            self._zeitgeber[pfad] = self._uhr.zeitgeber(self._aufbewahrung.total_seconds(),
                                                        lambda: self._loeschen(pfad))
        return pfad

    def dateien(self) -> list[Path]:
        if not self.verzeichnis.is_dir():
            return []
        return sorted(p for p in self.verzeichnis.iterdir() if p.name.startswith(_PRAEFIX) and p.suffix == ".wav")

    def aufraeumen(self) -> int:
        """Löscht Dateien, die älter als die Aufbewahrung sind (z. B. aus einem früheren Lauf), und setzt für die
        übrigen einen Zeitgeber mit der Restzeit, damit die 24-h-Grenze auch über einen Neustart hält."""
        jetzt = self._uhr.jetzt()
        geloescht = 0
        for pfad in self.dateien():
            zeitpunkt = _zeitpunkt(pfad)
            if zeitpunkt is None:
                continue  # fremder Dateiname: nicht anfassen
            rest = (zeitpunkt + self._aufbewahrung - jetzt).total_seconds()
            if rest <= 0:
                self._loeschen(pfad)
                geloescht += 1
            else:
                with self._sperre:
                    if pfad not in self._zeitgeber:
                        self._zeitgeber[pfad] = self._uhr.zeitgeber(rest, lambda p=pfad: self._loeschen(p))
        return geloescht

    def alle_loeschen(self) -> int:
        """„Debug aus“: alles sofort löschen."""
        dateien = self.dateien()
        for pfad in dateien:
            self._loeschen(pfad)
        return len(dateien)

    def _loeschen(self, pfad: Path) -> None:
        with self._sperre:
            zeitgeber = self._zeitgeber.pop(pfad, None)
            if zeitgeber is not None:
                zeitgeber.abbrechen()
            pfad.unlink(missing_ok=True)


def _zeitpunkt(pfad: Path) -> datetime | None:
    stempel = pfad.stem.removeprefix(_PRAEFIX).rsplit("-", 1)[0]
    try:
        return datetime.strptime(stempel, _FORMAT)
    except ValueError:
        return None
