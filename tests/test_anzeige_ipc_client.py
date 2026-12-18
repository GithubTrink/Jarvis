"""TASK-032: IPC-Client der Anzeige gegen den echten Kern-Server (ARCH-005, docs/ipc-api.md v1)."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile
import threading
import time
from pathlib import Path

import pytest

from tests.anzeige_hilfen import abbild, nachricht

pytest.importorskip("PySide6")

from PySide6.QtCore import QCoreApplication  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtNetwork import QLocalServer  # noqa: E402

from jarvis.anzeige.ipc_client import IpcClient  # noqa: E402
from jarvis.ipc.server import AnzeigeServer  # noqa: E402
from jarvis.sec.schwaerzung import Schwaerzer  # noqa: E402

FRIST = 5.0


@pytest.fixture(scope="module")
def app():
    return QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture
def kurz_run(monkeypatch):
    verzeichnis = tempfile.mkdtemp(prefix="jv", dir="/tmp")
    os.chmod(verzeichnis, 0o700)
    monkeypatch.setenv("XDG_RUNTIME_DIR", verzeichnis)
    yield Path(verzeichnis)
    shutil.rmtree(verzeichnis, ignore_errors=True)


class KernThread:
    """Der echte AnzeigeServer in einem eigenen Thread (eigene asyncio-Schleife)."""

    def __init__(self):
        self.eingang: list[dict] = []
        self.loop = asyncio.new_event_loop()
        self.server = AnzeigeServer(lambda: abbild(), Schwaerzer(), self.eingang.append)
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)

    def start(self):
        self.thread.start()
        asyncio.run_coroutine_threadsafe(self.server.start(), self.loop).result(FRIST)
        return self

    def sende(self, inhalt: dict):
        self.loop.call_soon_threadsafe(self.server.sende, inhalt)

    def stop(self):
        # Der Client lebt im Hauptthread: Ereignisse weiterlaufen lassen, bis der Server die Verbindung beendet hat.
        async def beenden():
            await self.server.stop()
            await asyncio.sleep(0.1)  # Transport-Schließen (EOF an den Client) noch ausführen lassen

        fertig = asyncio.run_coroutine_threadsafe(beenden(), self.loop)
        warte(fertig.done)
        fertig.result()
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(FRIST)


def warte(bedingung, frist=FRIST):
    ende = time.monotonic() + frist
    while not bedingung():
        assert time.monotonic() < ende, "Bedingung nicht erreicht"
        QCoreApplication.processEvents()
        time.sleep(0.005)


@pytest.fixture
def kern(kurz_run, app):
    k = KernThread().start()
    yield k
    k.stop()


def test_hallo_liefert_abbild_und_nachrichten_kommen_an(kern, app):
    empfangen: list[dict] = []
    c = IpcClient(wiederverbindung_ms=100)
    c.nachricht.connect(empfangen.append)
    c.start()
    try:
        warte(lambda: any(n["typ"] == "zustand_voll" for n in empfangen))
        assert c.verbunden is True
        assert kern.server.verbunden
        kern.sende({"typ": "zustand", "zustand": "sprechen", "thema": None, "offline": False})
        warte(lambda: any(n["typ"] == "zustand" for n in empfangen))
    finally:
        c.stop()


def test_wiederverbindung_nach_abbruch_der_verbindung(kurz_run, app):
    """Der Kern bricht die erste Verbindung ab; die Anzeige verbindet sich selbst neu (Takt 1 s, hier verkürzt)."""
    pfad = kurz_run / "jarvis" / "anzeige.sock"
    pfad.parent.mkdir(mode=0o700)
    srv = QLocalServer()
    srv.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    assert srv.listen(str(pfad))
    verbindungen_zum_server: list = []

    def neu():
        sock = srv.nextPendingConnection()
        verbindungen_zum_server.append(sock)
        if len(verbindungen_zum_server) == 1:
            sock.disconnectFromServer()

    srv.newConnection.connect(neu)
    verlauf: list[bool] = []
    c = IpcClient(pfad=pfad, wiederverbindung_ms=100)
    c.verbunden_geaendert.connect(verlauf.append)
    c.start()
    try:
        warte(lambda: len(verbindungen_zum_server) >= 2)
        warte(lambda: c.verbunden)
        assert verlauf[:3] == [True, False, True]
    finally:
        c.stop()
        srv.close()


def test_ohne_kern_bleibt_getrennt_und_versucht_weiter(kurz_run, app):
    c = IpcClient(wiederverbindung_ms=50)
    c.start()
    try:
        for _ in range(10):
            QCoreApplication.processEvents()
            time.sleep(0.02)
        assert c.verbunden is False
    finally:
        c.stop()


def _roher_server(pfad: Path, zeilen: list[bytes]):
    """Qt-Server, der nach dem Verbinden die gegebenen Rohzeilen sendet."""
    srv = QLocalServer()
    srv.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    assert srv.listen(str(pfad))

    def neu():
        sock = srv.nextPendingConnection()
        for z in zeilen:
            sock.write(z)
        sock.flush()

    srv.newConnection.connect(neu)
    return srv


def _zeile(obj: dict) -> bytes:
    return json.dumps(obj).encode() + b"\n"


def test_ungueltige_nachrichten_werden_verworfen(kurz_run, app):
    zeilen = [
        b"kein json\n",
        _zeile(nachricht("hallo", client="x", client_version="1")),  # falsche Richtung
        _zeile(nachricht("zustand", zustand="unbekannt", thema=None, offline=False)),
        _zeile(nachricht("zustand", zustand="mute", thema=None, offline=False)),
    ]
    pfad = kurz_run / "jarvis" / "anzeige.sock"
    pfad.parent.mkdir(mode=0o700)
    srv = _roher_server(pfad, zeilen)
    empfangen: list[dict] = []
    c = IpcClient(pfad=pfad, wiederverbindung_ms=100)
    c.nachricht.connect(empfangen.append)
    c.start()
    try:
        warte(lambda: any(n["typ"] == "zustand" for n in empfangen))
        assert [n["zustand"] for n in empfangen if n["typ"] == "zustand"] == ["mute"]
    finally:
        c.stop()
        srv.close()


def test_unbekannte_version_trennt(kurz_run, app):
    pfad = kurz_run / "jarvis" / "anzeige.sock"
    pfad.parent.mkdir(mode=0o700)
    srv = _roher_server(pfad, [_zeile({**nachricht("debug", an=True), "v": 2})])
    empfangen: list[dict] = []
    c = IpcClient(pfad=pfad, wiederverbindung_ms=100)
    c.nachricht.connect(empfangen.append)
    c.start()
    try:
        warte(lambda: c.verbunden)
        warte(lambda: not c.verbunden)
        assert empfangen == []
    finally:
        c.stop()
        srv.close()


def test_absturz_der_anzeige_beendet_den_kern_nicht(kurz_run, app):
    """SWR-UI-001: Die Anzeige ist ein eigener Prozess; wird er hart beendet, läuft der Kern weiter."""
    import signal
    import subprocess
    import sys

    wurzel = Path(__file__).resolve().parents[1]
    k = KernThread().start()
    umgebung = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_QUICK_BACKEND": "software",
                "PYTHONPATH": str(wurzel / "src")}
    prozess = subprocess.Popen([sys.executable, "-m", "jarvis.anzeige"], env=umgebung, cwd=wurzel,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ende = time.monotonic() + 20
        while not k.server.verbunden:
            assert time.monotonic() < ende, "Anzeigeprozess hat sich nicht verbunden"
            assert prozess.poll() is None, "Anzeigeprozess vorzeitig beendet"
            time.sleep(0.05)
        prozess.send_signal(signal.SIGKILL)
        prozess.wait(10)
        ende = time.monotonic() + FRIST
        while k.server.verbunden:
            assert time.monotonic() < ende
            time.sleep(0.05)
        assert k.thread.is_alive()
        # Der Kern nimmt eine neue Anzeige an.
        c = IpcClient(wiederverbindung_ms=100)
        c.start()
        try:
            warte(lambda: c.verbunden)
        finally:
            c.stop()
    finally:
        if prozess.poll() is None:
            prozess.kill()
        k.stop()


@pytest.mark.parametrize("konstante", ["NaN", "Infinity", "-Infinity"])
def test_nan_und_infinity_werden_verworfen(app, konstante, monkeypatch):
    """SEC-F-03: Python-json akzeptiert NaN/Infinity, JSON nicht – solche Zeilen sind ein Rahmenfehler."""
    # Schemaprüfung ausschalten: das Parsen allein muss die Konstanten ablehnen.
    monkeypatch.setattr("jarvis.anzeige.ipc_client.pruefe", lambda *_: None)
    client = IpcClient()
    empfangen = []
    client.nachricht.connect(empfangen.append)
    zeile = f'{{"v":1,"id":0,"zeit":"2026-12-18T10:00:00+01:00","typ":"kosten","heute_usd":{konstante}}}'.encode()
    assert client._verarbeite(zeile) is True  # Zeile verworfen, Verbindung bleibt
    assert empfangen == []


def test_fenster_geschlossen_geht_an_den_kern(kern, app):
    """TASK-033: Esc/× an einem Zusatzfenster geht als ``fenster_geschlossen`` an den Kern (schemagültig)."""
    empfangen: list[dict] = []
    c = IpcClient(wiederverbindung_ms=100)
    c.nachricht.connect(empfangen.append)
    c.start()
    try:
        warte(lambda: any(n["typ"] == "zustand_voll" for n in empfangen))
        c.sende_fenster_geschlossen("verlauf-1", "tastatur")
        warte(lambda: any(n["typ"] == "fenster_geschlossen" for n in kern.eingang))
        (n,) = [n for n in kern.eingang if n["typ"] == "fenster_geschlossen"]
        assert (n["fenster_id"], n["ursache"]) == ("verlauf-1", "tastatur")
    finally:
        c.stop()


def test_fenster_geschlossen_ohne_verbindung_wird_verworfen(app):
    c = IpcClient(wiederverbindung_ms=100)
    c.sende_fenster_geschlossen("verlauf-1", "maus")  # kein Fehler, nichts zu senden
