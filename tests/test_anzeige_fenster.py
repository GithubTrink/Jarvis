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


def test_fenster_ist_klein_rahmenlos_und_oben_rechts_auf_gewaehltem_screen(ui, qapp):
    _, _, fenster = ui
    assert fenster.flags() & Qt.WindowType.FramelessWindowHint
    assert fenster.screen() is qapp.primaryScreen()
    geo = qapp.primaryScreen().geometry()
    assert fenster.width() < geo.width() and fenster.height() < geo.height()  # deckt den Desktop nicht ab
    assert fenster.x() + fenster.width() <= geo.x() + geo.width() and fenster.y() >= geo.y()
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
            "Qt.include", "Qt.createQmlObject", "Loader", "AnimatedImage", "WebView", "onLinkActivated",
        ):
            assert verboten not in q, f"{p.name}: {verboten}"
        assert not re.search(r"https?://|file://", q), p.name
        for quelle in re.findall(r"(?<![\w.])Image\s*\{[^}]*?source:\s*([^\n]+)", q):  # nur eigene Formelbilder
            assert "image://formel/" in quelle, quelle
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
        for verboten in ("Loader", "FontLoader", "createComponent", "createQmlObject"):
            assert not re.search(rf"(?<![\w.]){verboten}\b", q), f"{p.name}: {verboten}"
    assert anzahl >= 6


# ── SWR-UI-002 ──────────────────────────────────────────────────


@pytest.mark.zeit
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


@pytest.mark.zeit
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


def test_kreuz_oben_rechts_beendet_jarvis(ui):
    from PySide6.QtCore import QPoint, QPointF
    from PySide6.QtTest import QTest

    z, _, fenster = ui
    angefordert = []
    z.beendenAngefordert.connect(lambda: angefordert.append(True))
    kreuz = fenster.findChild(QObject, "beendenKreuz")
    assert kreuz is not None
    p = kreuz.mapToScene(QPointF(0, 0))
    assert p.x() > fenster.width() / 2 and p.y() < 60  # oben rechts
    QTest.mouseClick(fenster, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                     QPoint(int(p.x() + kreuz.width() / 2), int(p.y() + kreuz.height() / 2)))
    pump()
    assert angefordert == [True]


# ── SWR-UI-004 (TASK-172): Ring-Puls nur beim Sprechen, ≤ 3 Wechsel/s, weicher Übergang ──


def _kern(fenster):
    obj = fenster.findChild(QObject, "kernSymbol")
    assert obj is not None, "kernSymbol"
    return obj


def _messe_puls(z, fenster, zustand, dauer, evidenz=None):
    """Setzt den Zustand und tastet ``puls`` des Rings nach Wanduhr ab; liefert [(t, puls)]."""
    z.verarbeite(nachricht("zustand", zustand=zustand, thema=None, offline=False))
    pump(2)
    kern = _kern(fenster)
    proben = []
    t0 = time.monotonic()
    naechste_aufnahme = 0.0
    while (t := time.monotonic() - t0) < dauer:
        pump(1)
        proben.append((t, float(kern.property("puls"))))
        if evidenz is not None and t >= naechste_aufnahme:
            evidenz.append((t, float(kern.property("puls")), fenster.grabWindow()))
            naechste_aufnahme += 0.15
        time.sleep(0.01)
    return proben


def _wechsel(proben, eps=0.004):
    """Zahl der Richtungswechsel der Helligkeit (Hoch- auf Runterlauf und umgekehrt) in den Proben."""
    richtung, n = 0, 0
    for (_, a), (_, b) in zip(proben, proben[1:], strict=False):
        if abs(b - a) <= eps:
            continue
        r = 1 if b > a else -1
        if richtung and r != richtung:
            n += 1
        richtung = r
    return n


@pytest.mark.zeit  # misst nach Wanduhr (F-06): die volle Prüfung führt ihn getrennt aus
def test_ring_puls_nur_beim_sprechen_und_hoechstens_drei_wechsel_pro_sekunde(ui):
    z, uhr, fenster = ui
    # ausserhalb des Sprechens steht der Puls still (Kern.qml: Animation läuft nur bei art == speak)
    for zustand in ("zuhoeren", "arbeiten", "mute"):
        proben = _messe_puls(z, fenster, zustand, 0.6)
        assert {p for _, p in proben} == {0.0}, zustand
    # Sprechen: der Puls bewegt sich über die ganze Spanne
    bilder = []
    proben = _messe_puls(z, fenster, "sprechen", 3.6, evidenz=bilder if EVIDENZ else None)
    werte = [p for _, p in proben]
    assert max(werte) > 0.9 and min(werte) < 0.1 and all(0.0 <= p <= 1.0 for p in werte)
    # höchstens 3 Helligkeitswechsel je Sekunde, in jedem Ein-Sekunden-Fenster (WCAG 2.3.1)
    for start in range(0, int(proben[-1][0]) - 1):
        fenster_proben = [pr for pr in proben if start <= pr[0] < start + 1]
        assert _wechsel(fenster_proben) <= 3, start
    # weicher Übergang, keine Sprünge: Steigung unter 6/s (Sinus: 3,5/s, gemessen 4,2; ein Sprung > 20/s)
    # (Steigung über ≥ 50 ms, damit Zeitjitter der Abtastung kleine Abstände nicht aufbläht; ein Sprung wäre ≫ 10/s)
    steigung = max(abs(b - a) / (tb - ta)
                   for i, (ta, a) in enumerate(proben)
                   for tb, b in [next(((t, w) for t, w in proben[i + 1:] if t - ta >= 0.05), (ta, a))]
                   if tb > ta)
    assert steigung < 6.0, steigung
    # nach dem Sprechen endet der Puls: der Wert bleibt stehen
    ende = _messe_puls(z, fenster, "zuhoeren", 0.6)
    assert len({p for t, p in ende if t > 0.1}) == 1
    if EVIDENZ:
        ziel = Path(EVIDENZ)
        ziel.mkdir(parents=True, exist_ok=True)
        for alt in ziel.glob("SWR-UI-004_*"):  # nur ein Lauf im Ordner (F-07)
            alt.unlink()
        (ziel / "SWR-UI-004_puls.csv").write_text(
            "t_s;puls\n" + "\n".join(f"{t:.3f};{p:.4f}" for t, p in proben) + "\n", encoding="utf-8")
        for i, (t, p, bild) in enumerate(bilder[:24]):
            assert bild.save(str(ziel / f"SWR-UI-004_ring_{i:02d}_t{t:.2f}_puls{p:.2f}.png"))
        (ziel / "SWR-UI-004_messung.txt").write_text(
            f"Proben: {len(proben)}; Wechsel je Sekunde: "
            + ", ".join(str(_wechsel([pr for pr in proben if s <= pr[0] < s + 1]))
                        for s in range(0, int(proben[-1][0]) - 1))
            + f"; maximale Steigung: {steigung:.2f}/s; Spanne: {min(werte):.2f}..{max(werte):.2f}\n",
            encoding="utf-8")
