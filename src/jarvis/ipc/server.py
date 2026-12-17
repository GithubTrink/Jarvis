"""IPC-Server des Kerns für die Anzeige (ARCH-005, ARCH-025, docs/ipc-api.md v1).

Unix-Socket ``$XDG_RUNTIME_DIR/jarvis/anzeige.sock`` (Verzeichnis 0700, Socket 0600), Peer-UID-Prüfung per
``SO_PEERCRED``, NDJSON mit Längengrenze, Typ-Allowlist und Schema je Richtung (A-4), Schwärzung jeder
ausgehenden Nachricht (A-9). Höchstens eine Anzeige; eine neue Verbindung ersetzt die alte. Nach ``hallo``
sendet der Kern das vollständige Zustandsabbild – so stellt sich die Anzeige nach jeder Wiederverbindung her.
"""

from __future__ import annotations

import asyncio
import errno
import fcntl
import json
import logging
import os
import re
import socket
import stat
import struct
from collections.abc import Callable
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path

from jarvis.ipc.schema import AUSGEHEND, EINGEHEND, pruefe
from jarvis.sec.schwaerzung import Schwaerzer

MAX_ZEILE = 1024 * 1024  # Bytes je Zeile ohne Trenner
PUFFER = 256  # Nachrichten im Sendepuffer
MAX_ABLEHNUNGEN = 20  # abgewiesene Nachrichten je Verbindung, danach wird getrennt (N-2)
_PFAD_MAX = 107  # sun_path abzüglich abschließender Null
_KOPF = ("v", "typ", "id", "zeit")
_LESBAR = re.compile(r"^[a-z_]{1,40}$")
# Steuerzeichen außer \n und \t (C0, DEL, C1) sowie einzelne Surrogate (nicht als UTF-8 kodierbar)
_STEUER = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff]")
_SPERRDATEI = "anzeige.lock"

log = logging.getLogger("jarvis.ipc")


class IpcFehler(Exception):
    """Der IPC-Server kann nicht sicher gestartet werden."""


def _eigene_uid() -> int:
    return os.getuid()


def _pruefe_laufzeitverzeichnis(basis: str) -> None:
    """``XDG_RUNTIME_DIR`` muss ein eigenes, für andere unzugängliches Verzeichnis sein (N-3)."""
    try:
        st = os.lstat(basis)
    except OSError:
        raise IpcFehler("XDG_RUNTIME_DIR ist nicht vorhanden") from None
    if not stat.S_ISDIR(st.st_mode):
        raise IpcFehler("XDG_RUNTIME_DIR ist kein Verzeichnis (oder ein Link)")
    if st.st_uid != _eigene_uid():
        raise IpcFehler("XDG_RUNTIME_DIR hat einen fremden Eigentümer")
    if st.st_mode & 0o077:
        raise IpcFehler("XDG_RUNTIME_DIR hat nicht die Rechte 0700")


def socket_pfad() -> Path:
    basis = os.environ.get("XDG_RUNTIME_DIR")
    if not basis:
        raise IpcFehler("XDG_RUNTIME_DIR ist nicht gesetzt")
    pfad = Path(basis) / "jarvis" / "anzeige.sock"
    if len(os.fsencode(pfad)) > _PFAD_MAX:
        raise IpcFehler(f"Socket-Pfad zu lang (> {_PFAD_MAX} Bytes)")
    _pruefe_laufzeitverzeichnis(basis)
    return pfad


def _kennung(pfad: Path) -> tuple[int, int]:
    st = os.lstat(pfad)
    return st.st_dev, st.st_ino


def _filtere(wert):
    """Entfernt Steuerzeichen (außer Zeilenumbruch und Tab) aus allen Zeichenketten einer Nachricht (M-1)."""
    if isinstance(wert, str):
        return _STEUER.sub("", wert)
    if isinstance(wert, dict):
        return {k: _filtere(v) for k, v in wert.items()}
    if isinstance(wert, list):
        return [_filtere(v) for v in wert]
    return wert


def _peer_uid(sock) -> int:
    daten = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    return struct.unpack("3i", daten)[1]


def _lesbar(typ: object) -> str:
    return typ if isinstance(typ, str) and _LESBAR.match(typ) else "<ungültig>"


def _jetzt() -> datetime:
    return datetime.now(UTC).astimezone()


class _Verbindung:
    def __init__(self, writer: asyncio.StreamWriter, puffer: int) -> None:
        self.writer = writer
        self.puffer: asyncio.Queue[bytes] = asyncio.Queue(maxsize=puffer)
        self.naechste_id = 0
        self.abgewiesen = 0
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
    ) -> None:
        self._zustand_quelle = zustand_quelle
        self._schwaerzer = schwaerzer
        self._bei_nachricht = bei_nachricht
        self._pfad = pfad
        self._max_zeile = max_zeile
        self._puffer = puffer
        self._jetzt = jetzt
        self._server: asyncio.Server | None = None
        self._verbindung: _Verbindung | None = None
        self._aufgaben: set[asyncio.Task] = set()
        self.pfad: Path | None = None
        self._sperre: int | None = None  # Dateideskriptor der flock-Sperre (eine Instanz je Laufzeitverzeichnis)
        self._kennung: tuple[int, int] | None = None  # (Gerät, Inode) des eigenen Sockets

    @property
    def verbunden(self) -> bool:
        return self._verbindung is not None

    # ── Lebenszyklus ────────────────────────────────────────────

    async def start(self) -> None:
        if self._server is not None:
            raise IpcFehler("IPC-Server läuft bereits")
        self.pfad = self._pfad or socket_pfad()
        self._bereite_verzeichnis(self.pfad.parent)
        self._sperre = self._hole_sperre(self.pfad.parent)
        try:
            sock = self._binde(self.pfad)
            try:
                self._kennung = _kennung(self.pfad)
                self._server = await asyncio.start_unix_server(self._bediene, sock=sock, limit=self._max_zeile)
            except BaseException:
                sock.close()
                raise
        except BaseException:
            self._raeume_auf()
            raise

    async def stop(self) -> None:
        if self._server is None:
            return
        self._server.close()
        if self._verbindung is not None:
            self._trenne(self._verbindung)
        for aufgabe in list(self._aufgaben):
            aufgabe.cancel()
        await asyncio.gather(*self._aufgaben, return_exceptions=True)
        await self._server.wait_closed()
        self._server = None
        self._raeume_auf()

    def _raeume_auf(self) -> None:
        """Löscht nur den eigenen Socket (N-1) und gibt die Sperre frei."""
        if self._kennung is not None and self.pfad is not None:
            with suppress(FileNotFoundError):
                if _kennung(self.pfad) == self._kennung:
                    os.unlink(self.pfad)
        self._kennung = None
        if self._sperre is not None:
            os.close(self._sperre)  # gibt auch die flock-Sperre frei
            self._sperre = None

    @staticmethod
    def _hole_sperre(verzeichnis: Path) -> int:
        fd = os.open(verzeichnis / _SPERRDATEI, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            raise IpcFehler("Eine andere Jarvis-Instanz läuft bereits (Sperre belegt)") from None
        return fd

    @staticmethod
    def _bereite_verzeichnis(verzeichnis: Path) -> None:
        with suppress(FileExistsError):
            os.mkdir(verzeichnis, 0o700)
        st = os.lstat(verzeichnis)
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
            raise IpcFehler("Socket-Verzeichnis ist kein eigenes Verzeichnis")
        os.chmod(verzeichnis, 0o700)

    @staticmethod
    def _pruefe_veraltet(pfad: Path) -> None:
        """Ersetzt wird nur ein Socket, an dem niemand lauscht (``ECONNREFUSED``); sonst Abbruch (N-1)."""
        probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            probe.settimeout(1.0)
            probe.connect(str(pfad))
        except OSError as exc:
            if exc.errno != errno.ECONNREFUSED:
                raise IpcFehler("Vorhandener Socket ist nicht eindeutig veraltet") from None
        else:
            raise IpcFehler("Am Socket-Pfad lauscht bereits eine andere Instanz")
        finally:
            probe.close()

    @staticmethod
    def _binde(pfad: Path) -> socket.socket:
        try:
            st = os.lstat(pfad)
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISSOCK(st.st_mode):
                raise IpcFehler("Am Socket-Pfad liegt eine andere Datei")
            AnzeigeServer._pruefe_veraltet(pfad)
            os.unlink(pfad)  # veralteter Socket eines früheren Laufs
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        alte_maske = os.umask(0o077)
        try:
            sock.bind(str(pfad))
        except OSError:
            sock.close()
            raise
        finally:
            os.umask(alte_maske)
        os.chmod(pfad, 0o600)
        return sock

    # ── Verbindung ──────────────────────────────────────────────

    async def _bediene(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        aufgabe = asyncio.current_task()
        self._aufgaben.add(aufgabe)
        try:
            if not self._peer_erlaubt(writer):
                writer.close()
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

    @staticmethod
    def _peer_erlaubt(writer: asyncio.StreamWriter) -> bool:
        try:
            uid = _peer_uid(writer.get_extra_info("socket"))
        except OSError:
            log.warning("IPC: Peer-Angaben nicht lesbar – Verbindung abgewiesen")
            return False
        if uid != os.getuid():
            log.warning("IPC: Verbindung mit fremder UID %d abgewiesen", uid)
            return False
        return True

    async def _lies(self, reader: asyncio.StreamReader, verbindung: _Verbindung) -> None:
        while verbindung.offen:
            try:
                roh = await reader.readuntil(b"\n")
            except asyncio.LimitOverrunError:
                log.warning("IPC: Zeile überschreitet die Länge von %d Bytes – Verbindung getrennt", self._max_zeile)
                return
            except (asyncio.IncompleteReadError, ConnectionError):
                return  # Gegenseite getrennt; eine unvollständige letzte Zeile wird verworfen
            if not self._verarbeite(roh, verbindung):
                return

    def _verarbeite(self, roh: bytes, verbindung: _Verbindung) -> bool:
        """Verarbeitet eine Zeile; ``False`` heißt Rahmenfehler – Verbindung trennen."""
        try:
            nachricht = json.loads(roh.decode("utf-8"))
        except (ValueError, RecursionError):
            log.warning("IPC: Rahmenfehler (kein JSON in UTF-8) – Verbindung getrennt")
            return False
        if not isinstance(nachricht, dict):
            log.warning("IPC: Rahmenfehler (kein JSON-Objekt) – Verbindung getrennt")
            return False
        if nachricht.get("v") != 1 or isinstance(nachricht.get("v"), bool):
            log.warning("IPC: unbekannte Protokollversion – Verbindung getrennt")
            return False
        grund = pruefe(nachricht, EINGEHEND)
        if grund is not None:
            verbindung.abgewiesen += 1
            if verbindung.abgewiesen > MAX_ABLEHNUNGEN:
                log.warning("IPC: zu viele abgewiesene Nachrichten (> %d) – Verbindung getrennt", MAX_ABLEHNUNGEN)
                return False
            log.warning("IPC: Nachricht abgewiesen (typ=%s): %s", _lesbar(nachricht.get("typ")), grund)
            return True
        if nachricht["typ"] == "anzeige_fehler":
            log.warning("IPC: anzeige_fehler der Anzeige (art=%s, bezug_id=%s)", _lesbar(nachricht["art"]),
                        nachricht.get("bezug_id"))
        if nachricht["typ"] == "hallo":
            self._sende_abbild(verbindung)
        elif self._bei_nachricht is not None:
            try:
                self._bei_nachricht(nachricht)
            except Exception as exc:
                log.error("IPC: Fehler beim Verarbeiten einer Nachricht (typ=%s): %s", nachricht["typ"],
                          type(exc).__name__)
        return True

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
        nachricht = self._schwaerzer.schwaerze_daten(_filtere(nachricht))
        grund = pruefe(nachricht, AUSGEHEND)
        if grund is not None:
            log.error("IPC: ausgehende Nachricht verworfen (typ=%s): %s", _lesbar(typ), grund)
            return False
        if verbindung.puffer.full():
            log.warning("IPC: Sendepuffer voll – Verbindung getrennt, die Anzeige holt sich das Abbild neu")
            self._trenne(verbindung)
            return False
        daten = json.dumps(nachricht, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(daten) > self._max_zeile:
            log.error("IPC: ausgehende Nachricht zu groß verworfen (typ=%s, %d Bytes > %d)", _lesbar(typ), len(daten),
                      self._max_zeile)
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
