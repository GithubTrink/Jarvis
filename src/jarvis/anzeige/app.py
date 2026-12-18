"""Anzeigeprozess: QML-Kernfenster, IPC-Client, Zustandsobjekt.

Kleines rahmenloses Kernfenster oben rechts auf dem gewählten Monitor; ein Absturz beendet den Kern nicht, weil die
Anzeige ein eigener Prozess und nur Client des Kern-Sockets ist.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow

from jarvis.anzeige.formel import FormelProvider, lade_vorab
from jarvis.anzeige.ipc_client import IpcClient
from jarvis.anzeige.monitor import waehle_screen
from jarvis.anzeige.tokens import lade_tokens
from jarvis.anzeige.zustand import AnzeigeZustand
from jarvis.config.laden import KonfigFehler
from jarvis.config.laden import lade as lade_konfiguration

log = logging.getLogger(__name__)
RAND_PX = 24
QML_HAUPT = Path(__file__).resolve().parent / "qml" / "Main.qml"


def baue_fenster(zustand: AnzeigeZustand, tokens: dict, screen) -> tuple[QQmlApplicationEngine, QQuickWindow]:
    """Lädt das QML-Hauptfenster (nur aus dem Paket) und legt es auf ``screen``; zeigt es nicht an."""
    engine = QQmlApplicationEngine()
    engine.addImageProvider("formel", FormelProvider())
    engine.rootContext().setContextProperty("zustand", zustand)
    engine.rootContext().setContextProperty("Tok", tokens)
    engine.load(QUrl.fromLocalFile(str(QML_HAUPT)))
    if not engine.rootObjects():
        raise RuntimeError("QML-Hauptfenster konnte nicht geladen werden")
    fenster = engine.rootObjects()[0]
    fenster.setScreen(screen)
    geo = screen.geometry()
    fenster.setPosition(geo.x() + geo.width() - fenster.width() - RAND_PX, geo.y() + RAND_PX)  # oben rechts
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
    zustand.beendenAngefordert.connect(client.sende_beenden)
    zustand.beendenAngefordert.connect(lambda: QTimer.singleShot(150, app.quit))
    takt = QTimer()
    takt.setInterval(100)
    takt.timeout.connect(zustand.tick)
    lade_vorab()
    engine, fenster = baue_fenster(zustand, lade_tokens(), screen)
    fenster.show()
    takt.start()
    client.start()
    code = app.exec()
    client.stop()
    del engine
    return code
