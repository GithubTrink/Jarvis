"""Anzeigeprozess: QML-Hauptfenster, IPC-Client, Zustandsobjekt (ARCH-004, ARCH-026).

@implements SWR-UI-001 (rahmenloses Vollbildfenster auf dem gewählten Monitor; Absturz beendet den Kern nicht,
weil die Anzeige ein eigener Prozess und nur Client des Kern-Sockets ist)
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PySide6.QtQml import QQmlApplicationEngine, QQmlNetworkAccessManagerFactory
from PySide6.QtQuick import QQuickWindow

from jarvis.anzeige.ipc_client import IpcClient
from jarvis.anzeige.monitor import waehle_screen
from jarvis.anzeige.tokens import lade_tokens
from jarvis.anzeige.zustand import AnzeigeZustand
from jarvis.config.laden import KonfigFehler
from jarvis.config.laden import lade as lade_konfiguration

log = logging.getLogger(__name__)
QML_HAUPT = Path(__file__).resolve().parent / "qml" / "Main.qml"


class _GesperrterManager(QNetworkAccessManager):
    """Verwirft jede Netzanfrage der QML-Engine (ARCH-004: kein Netzzugriff der Oberfläche)."""

    def createRequest(self, op, anfrage, daten=None):
        log.warning("QML-Netzanfrage blockiert (Schema %s)", anfrage.url().scheme())
        return super().createRequest(op, QNetworkRequest(QUrl("about:blank")), daten)


class _SperrFabrik(QQmlNetworkAccessManagerFactory):
    def create(self, parent):
        return _GesperrterManager(parent)


def sperre_netz(engine: QQmlApplicationEngine) -> None:
    """Setzt die Netzsperre an der Engine (vor dem Laden von QML); die Fabrik lebt so lange wie die Engine."""
    fabrik = _SperrFabrik()
    engine.setNetworkAccessManagerFactory(fabrik)
    engine._netzsperre = fabrik  # Referenz halten, sonst wird die Fabrik vom Python-GC freigegeben


def baue_fenster(zustand: AnzeigeZustand, tokens: dict, screen) -> tuple[QQmlApplicationEngine, QQuickWindow]:
    """Lädt das QML-Hauptfenster (nur aus dem Paket) und legt es auf ``screen``; zeigt es nicht an."""
    engine = QQmlApplicationEngine()
    sperre_netz(engine)
    engine.rootContext().setContextProperty("zustand", zustand)
    engine.rootContext().setContextProperty("Tok", tokens)
    engine.load(QUrl.fromLocalFile(str(QML_HAUPT)))
    if not engine.rootObjects():
        raise RuntimeError("QML-Hauptfenster konnte nicht geladen werden")
    fenster = engine.rootObjects()[0]
    fenster.setScreen(screen)
    fenster.setGeometry(screen.geometry())
    return engine, fenster


def konfigurierter_monitor() -> str | None:
    """``anzeige.monitor`` aus der Konfiguration; bei Fehler ``None`` (primärer Monitor) mit Protokolleintrag."""
    try:
        return lade_konfiguration().anzeige.monitor
    except KonfigFehler as exc:
        log.warning("Konfiguration ungültig (%s) – primärer Monitor wird verwendet", exc)
        return None


def main(argv: list[str] | None = None, monitor: str | None = None) -> int:
    logging.basicConfig(level=logging.INFO)
    if monitor is None:
        monitor = konfigurierter_monitor()
    app = QGuiApplication(argv if argv is not None else sys.argv)
    screen = waehle_screen(app.screens(), app.primaryScreen(), monitor)
    zustand = AnzeigeZustand()
    client = IpcClient()
    client.verbunden_geaendert.connect(zustand.setze_verbunden)
    client.nachricht.connect(zustand.verarbeite)
    zustand.fensterGeschlossen.connect(client.sende_fenster_geschlossen)
    takt = QTimer()
    takt.setInterval(100)
    takt.timeout.connect(zustand.tick)
    engine, fenster = baue_fenster(zustand, lade_tokens(), screen)
    fenster.showFullScreen()
    takt.start()
    client.start()
    code = app.exec()
    client.stop()
    del engine
    return code
