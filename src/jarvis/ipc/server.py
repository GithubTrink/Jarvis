"""IPC-Server des Kerns für die Anzeige (docs/ipc-api.md v1).

Unix-Socket ``$XDG_RUNTIME_DIR/jarvis/anzeige.sock`` (Verzeichnis 0700, Socket 0600), Nachrichten als NDJSON.
Höchstens eine Anzeige; eine neue Verbindung ersetzt die alte. Nach ``hallo`` sendet der Kern das vollständige
Zustandsabbild – so stellt sich die Anzeige nach jeder Wiederverbindung her. Ausgehende Nachrichten werden geschwärzt.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import socket
import struct
from collections.abc import Callable
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path

from jarvis.ipc.pfad import IpcFehler, socket_pfad
from jarvis.sec.schwaerzung import Schwaerzer

MAX_ZEILE = 1024 * 1024  # Bytes je Zeile ohne Trenner
PUFFER = 256  # Nachrichten im Sendepuffer
_KOPF = ("v", "typ", "id", "zeit")

log = logging.getLogger("jarvis.ipc")


def peer_uid(sock: socket.socket) -> int | None:
    """UID des Gegenübers eines Unix-Sockets per ``SO_PEERCRED``; ``None``, wenn sie sich nicht ermitteln lässt."""
    try:
        roh = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
        uid = struct.unpack("3i", roh)[1]
        return uid if uid >= 0 else None  # -1: keine Credentials (nicht verbunden)
    except (OSError, AttributeError, struct.error):
        return None


def _jetzt() -> datetime:
    return datetime.now(UTC).astimezone()


class _Verbindung:
    def __init__(self, writer: asyncio.StreamWriter, puffer: int) -> None:
        self.writer = writer
        self.puffer: asyncio.Queue[bytes] = asyncio.Queue(maxsize=puffer)
        self.naechste_id = 0
        self.offen = True
        self.schreiber: asyncio.Task | None = None


class AnzeigeServer:
    def __init__(
        self,
        zustand_quelle: Callable[[], dict],
        schwaerzer: Schwaerzer,
        bei_nachricht: Callable[[dict], None] | None = None,
        *,
        pfad: Path | None = None,
        max_zeile: int = MAX_ZEILE,
        puffer: int = PUFFER,
        jetzt: Callable[[], datetime] = _jetzt,
        peer: Callable[[socket.socket], int | None] = peer_uid,
        erlaubte_uid: int | None = None,
    ) -> None:
        self._zustand_quelle = zustand_quelle
        self._schwaerzer = schwaerzer
        self._bei_nachricht = bei_nachricht
        self._pfad = pfad
        self._max_zeile = max_zeile
        self._puffer = puffer
        self._jetzt = jetzt
        self._peer = peer  # zusätzlich zu den Dateirechten 0600/0700 (SWR-CORE-022); in Tests ersetzbar
        self._erlaubte_uid = os.getuid() if erlaubte_uid is None else erlaubte_uid
        self._server: asyncio.Server | None = None
        self._verbindung: _Verbindung | None = None
        self._aufgaben: set[asyncio.Task] = set()
        self.pfad: Path | None = None

    @property
    def verbunden(self) -> bool:
        return self._verbindung is not None

    # ── Lebenszyklus ────────────────────────────────────────────

    async def start(self) -> None:
        if self._server is not None:
            raise IpcFehler("IPC-Server läuft bereits")
        self.pfad = self._pfad or socket_pfad()
        try:
            self.pfad.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with suppress(FileNotFoundError):
                self.pfad.unlink()  # Rest eines früheren Laufs; die Einzelinstanz-Regel sorgt für den Rest
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            alte_maske = os.umask(0o077)
            try:
                sock.bind(str(self.pfad))
            finally:
                os.umask(alte_maske)
            os.chmod(self.pfad, 0o600)
            self._server = await asyncio.start_unix_server(self._bediene, sock=sock, limit=self._max_zeile)
        except OSError as exc:
            raise IpcFehler(f"IPC-Socket nicht verfügbar: {exc}") from exc

    async def stop(self) -> None:
        if self._server is None:
            return
        self._server.close()
        if self._verbindung is not None:
            verbindung = self._verbindung
            self._trenne(verbindung)
            verbindung.writer.transport.abort()  # ungesendete Daten verwerfen: eine eingefrorene Anzeige liest nie
        for aufgabe in list(self._aufgaben):
            aufgabe.cancel()
        await asyncio.gather(*self._aufgaben, return_exceptions=True)
        with suppress(TimeoutError):
            await asyncio.wait_for(self._server.wait_closed(), timeout=2)  # nie ewig auf eine Gegenstelle warten
        self._server = None
        if self.pfad is not None:
            with suppress(FileNotFoundError):
                self.pfad.unlink()

    # ── Verbindung ──────────────────────────────────────────────

    async def _bediene(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        aufgabe = asyncio.current_task()
        self._aufgaben.add(aufgabe)
        try:
            if not self._peer_erlaubt(writer):
                writer.transport.abort()
                return
            if self._verbindung is not None:
                log.info("IPC: neue Anzeige ersetzt die bisherige Verbindung")
                self._trenne(self._verbindung)
            verbindung = _Verbindung(writer, self._puffer)
            self._verbindung = verbindung
            verbindung.schreiber = asyncio.create_task(self._schreibe(verbindung))
            self._aufgaben.add(verbindung.schreiber)
            verbindung.schreiber.add_done_callback(self._aufgaben.discard)
            try:
                await self._lies(reader, verbindung)
            finally:
                self._trenne(verbindung)
        finally:
            self._aufgaben.discard(aufgabe)

    def _peer_erlaubt(self, writer: asyncio.StreamWriter) -> bool:
        """Nur der eigene Benutzer darf sich verbinden; ist die UID nicht zu ermitteln, wird abgewiesen."""
        sock = writer.get_extra_info("socket")
        uid = self._peer(sock) if sock is not None else None
        if uid == self._erlaubte_uid:
            return True
        log.warning("IPC: Verbindung eines fremden oder unbekannten Benutzers abgewiesen (uid=%s)", uid)
        return False

    async def _lies(self, reader: asyncio.StreamReader, verbindung: _Verbindung) -> None:
        while verbindung.offen:
            try:
                roh = await reader.readuntil(b"\n")
            except asyncio.LimitOverrunError:
                log.warning("IPC: Zeile überschreitet die Länge von %d Bytes – Verbindung getrennt", self._max_zeile)
                return
            except (asyncio.IncompleteReadError, ConnectionError):
                return
            self._verarbeite(roh, verbindung)

    def _verarbeite(self, roh: bytes, verbindung: _Verbindung) -> None:
        try:
            nachricht = json.loads(roh.decode("utf-8"))
        except ValueError:
            log.warning("IPC: Zeile ist kein JSON – verworfen")
            return
        if not isinstance(nachricht, dict) or "typ" not in nachricht:
            log.warning("IPC: Nachricht ohne Typ – verworfen")
            return
        if nachricht["typ"] == "hallo":
            self._sende_abbild(verbindung)
        elif self._bei_nachricht is not None:
            try:
                self._bei_nachricht(nachricht)
            except Exception as exc:
                log.error("IPC: Fehler beim Verarbeiten einer Nachricht (typ=%s): %s", nachricht["typ"],
                          type(exc).__name__)

    def _sende_abbild(self, verbindung: _Verbindung) -> None:
        try:
            daten = self._zustand_quelle()
        except Exception as exc:
            log.error("IPC: Zustandsabbild nicht verfügbar: %s", type(exc).__name__)
            return
        self._einreihen(verbindung, {**daten, "typ": "zustand_voll"})

    # ── Ausgang ─────────────────────────────────────────────────

    def sende(self, inhalt: dict) -> bool:
        """Reiht eine Nachricht an die Anzeige ein (nie blockierend). ``False``: nicht gesendet."""
        verbindung = self._verbindung
        if verbindung is None:
            return False
        return self._einreihen(verbindung, inhalt)

    def _einreihen(self, verbindung: _Verbindung, inhalt: dict) -> bool:
        typ = inhalt.get("typ")
        if typ == "pegel" and not verbindung.puffer.empty():
            return False  # Rückstau: Pegel ist entbehrlich
        nachricht = {"v": 1, "typ": typ, "id": verbindung.naechste_id, "zeit": self._jetzt().isoformat()}
        nachricht.update((k, w) for k, w in inhalt.items() if k not in _KOPF)
        nachricht = self._schwaerzer.schwaerze_daten(nachricht)
        if verbindung.puffer.full():
            log.warning("IPC: Sendepuffer voll – Verbindung getrennt, die Anzeige holt sich das Abbild neu")
            self._trenne(verbindung)
            return False
        daten = json.dumps(nachricht, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(daten) > self._max_zeile:
            log.error("IPC: ausgehende Nachricht zu groß verworfen (typ=%s, %d Bytes)", typ, len(daten))
            return False
        verbindung.puffer.put_nowait(daten + b"\n")
        verbindung.naechste_id += 1
        return True

    async def _schreibe(self, verbindung: _Verbindung) -> None:
        try:
            while True:
                daten = await verbindung.puffer.get()
                verbindung.writer.write(daten)
                await verbindung.writer.drain()
        except ConnectionError:
            pass
        finally:
            self._trenne(verbindung)

    def _trenne(self, verbindung: _Verbindung) -> None:
        if not verbindung.offen:
            return
        verbindung.offen = False
        if self._verbindung is verbindung:
            self._verbindung = None
        if verbindung.schreiber is not None and verbindung.schreiber is not asyncio.current_task():
            verbindung.schreiber.cancel()
        verbindung.writer.close()
