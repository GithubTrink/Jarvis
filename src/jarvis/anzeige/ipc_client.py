"""IPC-Client der Anzeige (ARCH-005, docs/ipc-api.md v1): ``QLocalSocket``, NDJSON, Schemaprüfung, Wiederverbindung.

Die Anzeige ist nur Client; sie sendet ``hallo`` und ``fenster_geschlossen`` (Zusatzfenster per Maus/Esc geschlossen,
SWR-UI-006) – keine Befehle, die Daten oder den Dialog ändern.
Ungültige Nachrichten werden verworfen und ohne Inhalt protokolliert; Rahmenfehler oder unbekannte Version trennen.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import QLocalSocket

from jarvis.ipc.schema import AUSGEHEND, pruefe
from jarvis.ipc.server import IpcFehler, socket_pfad

log = logging.getLogger(__name__)

MAX_ZEILE = 1024 * 1024
CLIENT_NAME = "jarvis-anzeige"
CLIENT_VERSION = "0.1.0"


def _lehne_konstante_ab(konstante: str):
    raise ValueError(f"{konstante} ist kein JSON")


class IpcClient(QObject):
    nachricht = Signal(dict)
    verbunden_geaendert = Signal(bool)

    def __init__(self, pfad: Path | None = None, wiederverbindung_ms: int = 1000, parent: QObject | None = None):
        super().__init__(parent)
        self._pfad = pfad
        self._puffer = b""
        self._id = 0
        self._verbunden = False
        self._laeuft = False
        self._socket = QLocalSocket(self)
        self._socket.connected.connect(self._bei_verbunden)
        self._socket.disconnected.connect(self._bei_getrennt)
        self._socket.readyRead.connect(self._bei_daten)
        self._socket.errorOccurred.connect(self._bei_fehler)
        self._timer = QTimer(self)
        self._timer.setInterval(wiederverbindung_ms)
        self._timer.timeout.connect(self._versuche)

    @property
    def verbunden(self) -> bool:
        return self._verbunden

    def start(self) -> None:
        self._laeuft = True
        self._versuche()
        self._timer.start()

    def stop(self) -> None:
        self._laeuft = False
        self._timer.stop()
        self._socket.abort()
        self._setze(False)

    def sende_fenster_geschlossen(self, fenster_id: str, ursache: str) -> None:
        """Meldet ein per Maus/Esc geschlossenes Zusatzfenster (ursache: maus oder tastatur); ohne Verbindung nichts."""
        if self._verbunden:
            self._sende({"typ": "fenster_geschlossen", "fenster_id": fenster_id, "ursache": ursache})

    # ── Verbindung ──────────────────────────────────────────────

    def _versuche(self) -> None:
        if not self._laeuft or self._socket.state() != QLocalSocket.LocalSocketState.UnconnectedState:
            return
        try:
            pfad = self._pfad or socket_pfad()
        except IpcFehler as exc:
            log.warning("IPC: Socket-Pfad nicht verfügbar: %s", exc)
            return
        self._socket.connectToServer(str(pfad))

    def _setze(self, verbunden: bool) -> None:
        if verbunden != self._verbunden:
            self._verbunden = verbunden
            self.verbunden_geaendert.emit(verbunden)

    def _bei_verbunden(self) -> None:
        self._puffer = b""
        self._setze(True)
        self._sende(
            {"typ": "hallo", "client": CLIENT_NAME, "client_version": CLIENT_VERSION}
        )

    def _bei_getrennt(self) -> None:
        self._puffer = b""
        self._setze(False)

    def _bei_fehler(self, _fehler) -> None:
        self._setze(False)  # Neuer Versuch über den Timer

    def _sende(self, inhalt: dict) -> None:
        daten = {"v": 1, "id": self._id, "zeit": datetime.now().astimezone().isoformat(), **inhalt}
        self._id += 1
        self._socket.write(json.dumps(daten, ensure_ascii=False, separators=(",", ":")).encode() + b"\n")
        self._socket.flush()

    # ── Eingang ─────────────────────────────────────────────────

    def _bei_daten(self) -> None:
        self._puffer += bytes(self._socket.readAll().data())
        while True:
            ende = self._puffer.find(b"\n")
            if ende < 0:
                if len(self._puffer) > MAX_ZEILE:
                    log.warning("IPC: Zeile zu lang – Verbindung getrennt")
                    self._socket.abort()
                return
            zeile, self._puffer = self._puffer[:ende], self._puffer[ende + 1 :]
            if len(zeile) > MAX_ZEILE:
                log.warning("IPC: Zeile zu lang – Verbindung getrennt")
                self._socket.abort()
                return
            if not self._verarbeite(zeile):
                self._socket.abort()
                return

    def _verarbeite(self, zeile: bytes) -> bool:
        """``False`` heißt Rahmenfehler oder unbekannte Version – Verbindung trennen."""
        try:
            n = json.loads(zeile.decode("utf-8"), parse_constant=_lehne_konstante_ab)
        except (ValueError, RecursionError):
            log.warning("IPC: Rahmenfehler (kein JSON in UTF-8)")
            return True  # eine fehlerhafte Zeile wird verworfen, die Verbindung bleibt
        if not isinstance(n, dict):
            log.warning("IPC: Nachricht ist kein Objekt")
            return True
        v = n.get("v")
        if v != 1 or isinstance(v, bool):
            log.warning("IPC: unbekannte Protokollversion – Verbindung getrennt")
            return False
        grund = pruefe(n, AUSGEHEND)
        if grund is not None:
            log.warning("IPC: Nachricht verworfen: %s", grund)
            return True
        self.nachricht.emit(n)
        return True
