"""Protokoll des Prototyps (TASK-088): Terminalzeilen und Aufnahmen im Projektordner ``logs/`` (nicht versioniert).

``logs/jarvis.log`` wird je Lauf neu angelegt (der vorige Lauf liegt als ``jarvis.alt.log`` daneben), ``logs/audio/``
enthält die Aufnahmen der erkannten Äußerungen als WAV (16 kHz, mono). Alles nur für den Eigentümer (0600/0700).
Aufnahmen älter als 24 Stunden werden beim Start gelöscht (wie die Debug-Mitschnitte, SWR-VOICE-008). Ohne Ordner
(``None``, z. B. in Tests) passiert nichts. Die Zeilen sind schon geschwärzt, wenn sie hier ankommen.
"""

from __future__ import annotations

import time
import wave
from pathlib import Path
from typing import Any

import numpy as np

AUFNAHME_MAX_ALTER_S = 24 * 3600


def standard_ordner() -> Path:
    """``logs/`` im Projektstamm (zwei Ebenen über ``src/jarvis``)."""
    return Path(__file__).resolve().parents[2] / "logs"


class Logdatei:
    def __init__(self, ordner: Path | None) -> None:
        self.ordner = ordner
        self.pfad = None if ordner is None else ordner / "jarvis.log"
        self._datei: Any = None
        self._defekt = ordner is None
        self._zaehler = 0

    def _bereit(self) -> bool:
        if self._defekt or self.ordner is None or self.pfad is None:
            return False
        if self._datei is not None:
            return True
        try:
            self.ordner.mkdir(parents=True, exist_ok=True, mode=0o700)
            (self.ordner / "audio").mkdir(exist_ok=True, mode=0o700)
            if self.pfad.exists():
                self.pfad.replace(self.ordner / "jarvis.alt.log")
            self._datei = self.pfad.open("w", encoding="utf-8")
            self.pfad.chmod(0o600)
            self._alte_aufnahmen_loeschen()
        except OSError:
            self._defekt = True  # kein Log ist besser als ein Absturz
            return False
        return True

    def _alte_aufnahmen_loeschen(self) -> None:
        grenze = time.time() - AUFNAHME_MAX_ALTER_S
        for datei in (self.ordner / "audio").glob("*.wav"):  # type: ignore[union-attr]
            try:
                if datei.stat().st_mtime < grenze:
                    datei.unlink()
            except OSError:
                pass

    def schreibe(self, text: str) -> None:
        if not self._bereit():
            return
        try:
            self._datei.write(f"{time.strftime('%H:%M:%S')} {text}\n")
            self._datei.flush()
        except OSError:
            self._defekt = True

    def speichere_aufnahme(self, audio: np.ndarray, rate: int = 16000) -> Path | None:
        """Schreibt eine Äußerung als WAV nach ``logs/audio/`` und liefert den Pfad (sonst ``None``)."""
        if not self._bereit() or self.ordner is None:
            return None
        self._zaehler += 1
        pfad = self.ordner / "audio" / f"{time.strftime('%H%M%S')}-{self._zaehler:03d}.wav"
        try:
            pcm = (np.clip(np.asarray(audio, dtype=np.float32), -1.0, 1.0) * 32767).astype("<i2")
            with wave.open(str(pfad), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(pcm.tobytes())
            pfad.chmod(0o600)
        except OSError:
            return None
        return pfad


class ProtokollAdapter:
    """Umhüllt einen ``ModellAdapter`` und protokolliert Anfrage und Antwort (schon geschwärzt, nur in die Logdatei)."""

    def __init__(self, adapter: Any, protokoll: Any) -> None:
        self._adapter = adapter
        self._protokoll = protokoll

    def sende(self, anfrage: Any, abbruch: Any):
        p = anfrage.prompt
        nachrichten = " | ".join(f"{n.rolle}: {n.text}" for n in p.nachrichten)
        self._protokoll(f"MODELL ← Anfrage {anfrage.modell_id} max_tokens={anfrage.max_tokens} "
                        f"denken={anfrage.denken} effort={anfrage.effort}\n"
                        f"   system(fest): {p.fest!r}\n   system(variabel): {p.variabel!r}\n"
                        f"   nachrichten: {nachrichten}")
        teile: list[str] = []
        for ereignis in self._adapter.sende(anfrage, abbruch):
            art = type(ereignis).__name__
            if art == "TextTeil":
                teile.append(ereignis.text)
            elif art == "Fertig":
                self._protokoll(f"MODELL → Antwort {''.join(teile)!r} | Stop: {ereignis.stop_grund} | "
                                f"Nutzung: {ereignis.nutzung}")
            elif art == "Fehler":
                self._protokoll(f"MODELL → Fehler {ereignis.art}: {ereignis.meldung} | bisher: {''.join(teile)!r}")
            elif art == "Abgebrochen":
                self._protokoll(f"MODELL → abgebrochen | bisher: {''.join(teile)!r}")
            yield ereignis
