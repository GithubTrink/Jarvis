"""TASK-032: Hauptfenster, Statusleiste und Banner (QML) – SWR-UI-001, SWR-UI-002, SWR-UI-009.

Läuft nur auf virtueller Plattform (offscreen bzw. xvfb), nie auf dem echten Desktop (tests/anzeige_hilfen.py).
Mit JARVIS_EVIDENZ_DIR werden Bildschirmfotos abgelegt (reports/evidence/TASK-032/, Lauf unter msdp-xvfb.sh).
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

import pytest
import shiboken6

from tests.anzeige_hilfen import Uhr, abbild, kosten, nachricht

pytest.importorskip("PySide6")

from PySide6.QtCore import QCoreApplication, QObject, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402

from jarvis.anzeige import app as anzeige_app  # noqa: E402
from jarvis.anzeige.tokens import lade_tokens  # noqa: E402
from jarvis.anzeige.zustand import AnzeigeZustand  # noqa: E402

WURZEL = Path(__file__).resolve().parents[1]
QML = WURZEL / "src" / "jarvis" / "anzeige" / "qml"
EVIDENZ = os.environ.get("JARVIS_EVIDENZ_DIR")


@pytest.fixture(scope="module")
def qapp():
    return QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture
def ui(qapp):
    uhr = Uhr()
    z = AnzeigeZustand(jetzt=uhr)
    z.setze_verbunden(True)
    z.verarbeite(nachricht("zustand_voll", **abbild()))
    engine, fenster = anzeige_app.baue_fenster(z, tokens=lade_tokens(), screen=qapp.primaryScreen())
    fenster.show()
    pump()
    yield z, uhr, fenster
    fenster.hide()
    shiboken6.delete(engine)  # vor dem Zustandsobjekt freigeben (keine QML-Bindungen auf ein gelöschtes Objekt)


def pump(n=5):
    for _ in range(n):
        QCoreApplication.processEvents()


def text(fenster, name):
    obj = fenster.findChild(QObject, name)
    assert obj is not None, name
    return obj.property("text")


def foto(fenster, name):
    bild = fenster.grabWindow()
    assert not bild.isNull()
    assert bild.width() > 0
    if EVIDENZ:
        Path(EVIDENZ).mkdir(parents=True, exist_ok=True)
        assert bild.save(str(Path(EVIDENZ) / name))
    return bild


# ── SWR-UI-001 ──────────────────────────────────────────────────


def test_fenster_ist_rahmenlos_vollbild_auf_gewaehltem_screen(ui, qapp):
    _, _, fenster = ui
    assert fenster.flags() & Qt.WindowType.FramelessWindowHint
    assert fenster.screen() is qapp.primaryScreen()
    geo = qapp.primaryScreen().geometry()
    assert (fenster.width(), fenster.height()) == (geo.width(), geo.height())
    foto(fenster, "SWR-UI-001_hauptfenster.png")


def test_schliessversuch_wird_ignoriert(ui):
    _, _, fenster = ui
    fenster.close()
    pump()
    assert fenster.isVisible()


def test_keine_menue_oder_werkzeugleiste_im_qml():
    quelle = "\n".join(p.read_text(encoding="utf-8") for p in QML.glob("*.qml"))
    for verboten in ("MenuBar", "ToolBar", "ContextMenu", "Menu {"):
        assert verboten not in quelle


def test_qml_ohne_netz_und_dateizugriff():
    dateien = list(QML.glob("*.qml"))
    assert dateien
    for p in dateien:
        q = p.read_text(encoding="utf-8")
        for verboten in (
            "XMLHttpRequest", "WebSocket", "openUrlExternally", "FileDialog", "Qt.labs", "FolderListModel",
            "Qt.include", "Qt.createQmlObject", "Loader", "Image {", "AnimatedImage", "WebView", "onLinkActivated",
        ):
            assert verboten not in q, f"{p.name}: {verboten}"
        assert not re.search(r"https?://|file://", q), p.name
        assert "Text.RichText" not in q and "Text.AutoText" not in q and "Text.MarkdownText" not in q


def _bloecke(quelle: str, typ: str):
    """Rumpf jedes ``typ { ... }``-Elements (geklammert gezählt)."""
    for m in re.finditer(rf"(?<![\w.]){typ}\s*\{{", quelle):
        tiefe, i = 1, m.end()
        while tiefe and i < len(quelle):
            tiefe += {"{": 1, "}": -1}.get(quelle[i], 0)
            i += 1
        yield quelle[m.end() : i - 1]


def test_jedes_text_element_setzt_plaintext_und_kein_nachladen():
    """Positiv formuliert (SEC-F-02): jedes Text-Element ist PlainText; keine Nachlade-Elemente."""
    anzahl = 0
    for p in QML.glob("*.qml"):
        q = p.read_text(encoding="utf-8")
        for rumpf in _bloecke(q, "Text"):
            anzahl += 1
            assert re.search(r"textFormat:\s*Text\.PlainText\b", rumpf), f"{p.name}: Text ohne PlainText"
        for verboten in ("Image", "Loader", "FontLoader", "createComponent", "createQmlObject"):
            assert not re.search(rf"(?<![\w.]){verboten}\b", q), f"{p.name}: {verboten}"
    assert anzahl >= 6


# ── SWR-UI-002 ──────────────────────────────────────────────────


def test_zustandswechsel_in_statusleiste_unter_200_ms(ui):
    z, _, fenster = ui
    for zustand, thema, erwartet in [
        ("arbeiten", "Cronjob", "arbeitet: Cronjob"),
        ("sprechen", None, "spricht"),
        ("mute", None, "Mute – sag „Jarvis weiter“"),
        ("zuhoeren", None, "hört zu"),
    ]:
        t0 = time.perf_counter()
        z.verarbeite(nachricht("zustand", zustand=zustand, thema=thema, offline=False))
        pump(2)
        assert text(fenster, "zustandText") == erwartet
        assert time.perf_counter() - t0 < 0.2


def test_alle_sechs_angaben_sichtbar(ui):
    z, _, fenster = ui
    z.verarbeite(nachricht("zustand", zustand="arbeiten", thema="Cronjob einrichten", offline=True))
    z.verarbeite(nachricht("modus", modus="schritte", schritt=3, schritte_gesamt=5))
    z.verarbeite(nachricht("kosten", kosten=kosten(geschaetzt=True, heute_usd=0.42, monat_usd=18.1, rest_usd=81.9)))
    pump()
    namen = ("zustandText", "modusText", "heuteText", "monatText", "restText", "offlineText")
    assert [text(fenster, n) for n in namen] == [
        "arbeitet: Cronjob einrichten", "Schritt 3 von 5", "≈ 0,42 $", "≈ 18,10 $", "≈ 81,90 $", "offline",
    ]
    assert "GESCHÄTZT" in text(fenster, "restLabel")
    for name in namen:
        assert fenster.findChild(QObject, name).property("visible") is True
    foto(fenster, "SWR-UI-002_statusleiste_alle_angaben.png")


def test_offline_segment_nur_bei_offline(ui):
    _, _, fenster = ui
    assert fenster.findChild(QObject, "offlineText").property("visible") is False
    foto(fenster, "SWR-UI-002_statusleiste_normal.png")


def test_kern_nicht_verbunden_sichtbar(ui):
    z, _, fenster = ui
    z.setze_verbunden(False)
    pump()
    assert text(fenster, "zustandText") == "Kern nicht verbunden"
    assert text(fenster, "heuteText") == "–"
    foto(fenster, "SWR-UI-002_kern_nicht_verbunden.png")


# ── SWR-UI-009 ──────────────────────────────────────────────────


def _items(item):
    yield item
    for kind in item.childItems():
        yield from _items(kind)


def bannertexte(fenster):
    """Sichtbare Banner-Texte; Repeater-Delegates hängen nur im Item-Baum, nicht im QObject-Baum."""
    return [
        o.property("text") for o in _items(fenster.contentItem())
        if o.objectName() == "bannerText" and o.property("visible")
    ]


def test_banner_unter_200_ms_und_nach_60_s_weg(ui):
    z, uhr, fenster = ui
    z.verarbeite(nachricht("zustand", zustand="arbeiten", thema="Cronjob", offline=False))
    t0 = time.perf_counter()
    z.verarbeite(nachricht("meldung", stufe="warnung", text="80 % des Monatsguthabens verbraucht.", dauer_s=60))
    pump(2)
    assert bannertexte(fenster) == ["80 % des Monatsguthabens verbraucht."]
    assert time.perf_counter() - t0 < 0.2
    foto(fenster, "SWR-UI-009_banner_sichtbar.png")
    uhr.weiter(59.9)
    z.tick()
    pump()
    assert len(bannertexte(fenster)) == 1
    uhr.weiter(0.1)
    z.tick()
    pump()
    assert bannertexte(fenster) == []
    assert text(fenster, "zustandText") == "arbeitet: Cronjob"
    foto(fenster, "SWR-UI-009_banner_nach_60s_weg.png")


def test_banner_stufen_dargestellt(ui):
    z, _, fenster = ui
    z.verarbeite(nachricht("zustand", zustand="zuhoeren", thema=None, offline=True))
    z.verarbeite(nachricht("meldung", stufe="fehler", text="Echo-Unterdrückung fehlt.", dauer_s=None))
    z.verarbeite(nachricht("meldung", stufe="info", text="Lautstärke 70 %", dauer_s=5))
    pump()
    assert len(bannertexte(fenster)) == 3
    foto(fenster, "SWR-UI-009_banner_stapel.png")


# ── Tokens ──────────────────────────────────────────────────────


def test_tokens_farben_als_qcolor_mit_alpha():
    tok = lade_tokens()
    assert tok["farbe"]["bg"].name() == "#050b14"
    assert abs(tok["farbe"]["grid"].alphaF() - 0.035) < 0.01
    assert tok["groesse"]["statusbar_height"] == 120
    assert tok["schrift"]["groesse"]["status_value"] == 40


# ── Netzsperre der QML-Engine (ARCH-004, SEC-F-01) ──────────────


def test_qml_engine_stellt_keine_netzanfragen(qapp):
    import socket
    import threading

    from PySide6.QtQml import QQmlApplicationEngine

    treffer: list[bytes] = []
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(5)
    srv.settimeout(0.2)
    port = srv.getsockname()[1]
    stop = threading.Event()

    def annehmen():
        while not stop.is_set():
            try:
                c, _ = srv.accept()
            except OSError:
                continue
            treffer.append(c.recv(200))
            c.close()

    t = threading.Thread(target=annehmen, daemon=True)
    t.start()
    engine = QQmlApplicationEngine()
    anzeige_app.sperre_netz(engine)
    # Text ohne textFormat (AutoText) mit einem Bild auf den lokalen Listener: ohne Sperre käme eine Anfrage an.
    engine.rootContext().setContextProperty("inhalt", f'<img src="http://127.0.0.1:{port}/x.png">hallo')
    engine.loadData(
        b"import QtQuick\nimport QtQuick.Window\n"
        b"Window { visible: true; width: 200; height: 100; Text { text: inhalt } }"
    )
    assert engine.rootObjects()
    ende = time.monotonic() + 1.5
    while time.monotonic() < ende:
        QCoreApplication.processEvents()
        time.sleep(0.01)
    stop.set()
    t.join(2)
    srv.close()
    engine.rootObjects()[0].hide()
    shiboken6.delete(engine)
    assert treffer == []


def test_baue_fenster_setzt_netzsperre(qapp):
    z = AnzeigeZustand()
    engine, fenster = anzeige_app.baue_fenster(z, tokens=lade_tokens(), screen=qapp.primaryScreen())
    try:
        assert engine.networkAccessManagerFactory() is not None
    finally:
        shiboken6.delete(engine)
