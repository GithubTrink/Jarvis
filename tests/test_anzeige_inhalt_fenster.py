"""TASK-033: Inhalte der Anzeige in QML – Langfassung, Schrittansicht, Zusatzfenster, Debugzeile, Scrollen.

SWR-UI-003, SWR-UI-005, SWR-UI-006, SWR-UI-007, SWR-UI-008; Auflagen SEC-F-01/-02 (nur PlainText, keine Netzzugriffe).
Läuft nur auf virtueller Plattform (offscreen bzw. xvfb), nie auf dem echten Desktop (tests/anzeige_hilfen.py).
Mit JARVIS_EVIDENZ_DIR werden Bildschirmfotos abgelegt (reports/evidence/TASK-033/).
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest
import shiboken6

from tests.anzeige_hilfen import Uhr, abbild, nachricht

pytest.importorskip("PySide6")

from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlEngine, QQmlExpression  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from jarvis.anzeige import app as anzeige_app  # noqa: E402
from jarvis.anzeige.tokens import lade_tokens  # noqa: E402
from jarvis.anzeige.zustand import AnzeigeZustand  # noqa: E402
from jarvis.core.dialog import Zustand  # noqa: E402
from tests.test_befehle import _dialog  # noqa: E402
from tests.test_dialog import ListenBearbeiter, _aeusserung, _lauf, _warte_bis  # noqa: E402

EVIDENZ = os.environ.get("JARVIS_EVIDENZ_DIR")
PLAINTEXT = 0  # Text.PlainText (QQuickText::TextFormat)
WRAP_WORT_ODER_UEBERALL = 4  # Text.WrapAtWordBoundaryOrAnywhere
WRAP_ANYWHERE = 3  # Text.WrapAnywhere
TOK = lade_tokens()

MARKDOWN = """\
Der Vorspann erklärt kurz, worum es geht.

## Überschrift zwei

### Überschrift drei

Fließtext mit **fett** und `inline`.

- Punkt eins
- Punkt zwei

1. Erstens
2. Zweitens

| Name | Wert |
|------|------|
| a    | 1    |
| b    | 2    |

```python
def f():
    return 1
```
"""


@pytest.fixture(scope="module")
def qapp():
    return QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture
def ui(qapp):
    z = AnzeigeZustand(jetzt=Uhr())
    z.setze_verbunden(True)
    z.verarbeite(nachricht("zustand_voll", **abbild()))
    engine, fenster = anzeige_app.baue_fenster(z, tokens=TOK, screen=qapp.primaryScreen())
    fenster.show()
    pump()
    yield z, fenster
    z.verarbeite(nachricht("zustand_voll", **abbild()))  # Zusatzfenster schließen
    pump()
    fenster.hide()
    shiboken6.delete(engine)


def pump(n=5):
    for _ in range(n):
        QCoreApplication.processEvents()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def items(item):
    yield item
    for kind in item.childItems():
        yield from items(kind)


def sichtbar(wurzel, name, eigenschaft="text"):
    """Eigenschaft aller sichtbaren Elemente mit ``objectName == name`` (Delegates hängen nur im Item-Baum)."""
    return [o.property(eigenschaft) for o in items(wurzel) if o.objectName() == name and o.property("visible")]


def element(wurzel, name):
    treffer = [o for o in items(wurzel) if o.objectName() == name]
    assert treffer, name
    return next((o for o in treffer if o.property("visible")), treffer[0])  # Delegates tragen verdeckte Gegenstücke


def zusatzfenster():
    fenster = QGuiApplication.topLevelWindows()
    return [w for w in fenster if w.objectName().startswith("zusatzfenster_") and w.isVisible()]


def foto(fenster, name):
    bild = fenster.grabWindow()
    assert not bild.isNull() and bild.width() > 0
    if EVIDENZ:
        Path(EVIDENZ).mkdir(parents=True, exist_ok=True)
        assert bild.save(str(Path(EVIDENZ) / name))
    return bild


def pixel(bild, item, dx, dy):
    p = item.mapToScene(QPointF(0, 0))
    return bild.pixelColor(int(p.x() + dx), int(p.y() + dy))


def aufzaehlung(objekt, name):
    """Wert einer Aufzählungs-Eigenschaft (textFormat, wrapMode); property() liest sie in PySide nicht."""
    kontext = QQmlEngine.contextForObject(objekt)
    wert, undefiniert = QQmlExpression(kontext, objekt, name).evaluate()
    assert not undefiniert, name
    return wert


def zeige(ansicht, item, davor=0.0):
    """Scrollt ``item`` an den oberen Rand der Ansicht (soweit möglich), damit es im Bildschirmfoto liegt."""
    y = item.mapToItem(ansicht.property("contentItem"), QPointF(0, 0)).y()
    maximum = max(0.0, ansicht.property("contentHeight") - ansicht.property("height"))
    ansicht.setProperty("contentY", float(max(0.0, min(maximum, y - davor))))
    pump()


def senden(z, n):
    z.verarbeite(nachricht(n.pop("typ"), **n))


# ── SWR-UI-003: Markdown mit allen vier Elementen ───────────────


def test_langfassung_zeigt_ueberschriften_listen_tabelle_und_code(ui):
    z, fenster = ui
    z.verarbeite(nachricht("langfassung", antwort_id="a-1", markdown=MARKDOWN))
    pump()
    w = fenster.contentItem()
    assert sichtbar(w, "ueberschrift") == ["Überschrift zwei", "Überschrift drei"]
    assert sichtbar(w, "absatz") == ["Der Vorspann erklärt kurz, worum es geht.", "Fließtext mit fett und inline."]
    assert sichtbar(w, "listenmarke") == ["•", "•", "1.", "2."]
    assert sichtbar(w, "listeneintrag") == ["Punkt eins", "Punkt zwei", "Erstens", "Zweitens"]
    assert sichtbar(w, "tabellenzelle") == ["Name", "Wert", "a", "1", "b", "2"]
    assert sichtbar(w, "tabellenzelle", "kopf") == [True, True, False, False, False, False]
    assert sichtbar(w, "codeText") == ["def f():\n    return 1"]
    assert sichtbar(w, "kopfTyp") == ["LANGFASSUNG"]
    assert sichtbar(w, "absatz", "vorspann") == [True, False]
    foto(fenster, "SWR-UI-003_langfassung_vier_elemente.png")
    # Bildvergleich: Code-Block und Tabellenkopf tragen die Farben aus den Tokens (Element zuvor in den Blick scrollen)
    fenster.resize(fenster.width(), 540)  # niedrigeres Fenster: der Inhalt scrollt, die Bilder unterscheiden sich
    QTest.qWait(50)
    ansicht = element(w, "langfassungAnsicht")
    code = element(w, "codeBlock")
    zeige(ansicht, code)
    assert pixel(fenster.grabWindow(), code, code.width() - 6, 6) == TOK["farbe"]["code_bg"]
    foto(fenster, "SWR-UI-003_langfassung_code_block.png")
    kopfzelle = [o for o in items(w) if o.objectName() == "tabellenzelle" and o.property("visible")][0].parentItem()
    zeige(ansicht, kopfzelle, davor=250.0)
    assert pixel(fenster.grabWindow(), kopfzelle, 4, 4) == TOK["farbe"]["code_inline_bg"]
    foto(fenster, "SWR-UI-003_langfassung_tabelle.png")


def test_code_bricht_um_und_scrollt_nicht_waagerecht(ui):
    z, fenster = ui
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown="```\n" + "x" * 600 + "\n```"))
    pump()
    w = fenster.contentItem()
    ansicht = element(w, "langfassungAnsicht")
    code = element(w, "codeText")
    assert aufzaehlung(code, "wrapMode") == WRAP_ANYWHERE  # Code: überall umbrechen (UX-Spez. §3.6)
    assert code.property("width") <= ansicht.property("width")
    assert code.property("contentWidth") <= ansicht.property("width") + 1
    assert code.property("contentHeight") > 2 * code.property("font").pixelSize()  # mehrere Zeilen
    assert ansicht.property("contentWidth") <= ansicht.property("width")


def test_neue_langfassung_springt_nach_oben_und_ersetzt(ui):
    z, fenster = ui
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown="\n\n".join(f"Absatz {i}" * 20 for i in range(80))))
    pump()
    ansicht = element(fenster.contentItem(), "langfassungAnsicht")
    ansicht.setProperty("contentY", 300.0)
    z.verarbeite(nachricht("langfassung", antwort_id="b", markdown="Neu"))
    pump()
    assert ansicht.property("contentY") == 0 and sichtbar(fenster.contentItem(), "absatz") == ["Neu"]


def test_leerzustand_ohne_panel(ui):
    z, fenster = ui
    assert element(fenster.contentItem(), "panel").property("visible") is False
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown="x"))
    pump()
    assert element(fenster.contentItem(), "panel").property("visible") is True
    z.verarbeite(nachricht("anzeige_leeren"))
    pump()
    assert element(fenster.contentItem(), "panel").property("visible") is False


# ── SWR-UI-005: Schrittansicht ──────────────────────────────────


def test_schrittansicht_5_schritte_aktuell_3(ui):
    z, fenster = ui
    eintraege = [{"nr": i, "anzeige": f"Schritt {i} tun\nDetail zu {i}", "erledigt": i < 3} for i in range(1, 6)]
    z.verarbeite(nachricht("modus", modus="schritte", schritt=3, schritte_gesamt=5))
    z.verarbeite(nachricht("schritte", schritte={"eintraege": eintraege, "aktuell": 3}))
    pump()
    w = fenster.contentItem()
    assert sichtbar(w, "schritt", "status") == ["erledigt", "erledigt", "aktuell", "offen", "offen"]
    assert sichtbar(w, "schrittTitel") == [f"Schritt {i} tun" for i in range(1, 6)]
    assert sichtbar(w, "schrittMarke") == ["✓", "✓", "3", "4", "5"]
    assert sichtbar(w, "schrittAktuellWort") == ["AKTUELL"]
    assert sichtbar(w, "kopfTyp") == ["SCHRITT FÜR SCHRITT"]
    assert sichtbar(w, "schritt", "beschreibung")[2] == "Schritt 3 von 5, aktuell: Schritt 3 tun"
    assert sichtbar(w, "modusText") == ["Schritt 3 von 5"]
    bild = foto(fenster, "SWR-UI-005_schrittansicht_5_schritte_aktuell_3.png")
    kreise = [o for o in items(w) if o.objectName() == "schrittKreis" and o.property("visible")]
    assert pixel(bild, kreise[2], 8, kreise[2].height() / 2) != pixel(bild, kreise[3], 8, kreise[3].height() / 2)
    assert pixel(bild, kreise[1], kreise[1].width() / 2, 4) != pixel(bild, kreise[3], kreise[3].width() / 2, 4)


def test_aktueller_schritt_wird_in_den_sichtbaren_bereich_gescrollt(ui):
    z, fenster = ui
    eintraege = [{"nr": i, "anzeige": f"Schritt {i}\n" + "Detail " * 30, "erledigt": i < 18} for i in range(1, 21)]
    z.verarbeite(nachricht("schritte", schritte={"eintraege": eintraege, "aktuell": 18}))
    QTest.qWait(100)  # Layout und erstes Bild abwarten
    w = fenster.contentItem()
    ansicht = element(w, "schrittAnsicht")
    aktuell = [o for o in items(w) if o.objectName() == "schritt" and o.property("status") == "aktuell"][0]
    unten = aktuell.mapToItem(ansicht.property("contentItem"), QPointF(0, aktuell.height())).y()
    assert ansicht.property("contentY") > 0
    assert ansicht.property("contentY") <= aktuell.y() + 1
    assert unten <= ansicht.property("contentY") + ansicht.property("height") + 1


# ── SWR-UI-007: Debugzeile ──────────────────────────────────────


def test_debug_aus_keine_zeile_und_kein_text(ui):
    z, fenster = ui
    w = fenster.contentItem()
    z.verarbeite(nachricht("debug_text", text="erkannt", erkenner="vosk"))
    pump()
    assert element(w, "debugZeile").property("visible") is False
    assert element(w, "debugText").property("text") == "„–“"
    assert sichtbar(w, "debugText") == []


def test_debug_an_zeigt_erkannten_text_unter_200_ms(ui):
    z, fenster = ui
    w = fenster.contentItem()
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown="x"))
    pump()
    panel_y = element(w, "panel").property("y")
    z.verarbeite(nachricht("debug", an=True))
    pump()
    assert sichtbar(w, "debugText") == ["„–“"]
    assert element(w, "panel").property("y") > panel_y  # Layout rückt herunter, solange die Zeile da ist
    t0 = time.perf_counter()
    z.verarbeite(nachricht("debug_text", text="Wie spät ist es", erkenner="whisper"))
    pump(2)
    assert sichtbar(w, "debugText") == ["„Wie spät ist es“"]
    assert time.perf_counter() - t0 < 0.2
    assert sichtbar(w, "debugErkenner") == ["whisper"] and sichtbar(w, "debugZeit") == ["10:00:00"]
    assert sichtbar(w, "debugEtikett") == ["ERKANNT"]
    foto(fenster, "SWR-UI-007_debugzeile_an.png")
    z.verarbeite(nachricht("debug", an=False))
    pump()
    assert sichtbar(w, "debugText") == [] and element(w, "panel").property("y") == panel_y
    foto(fenster, "SWR-UI-007_debugzeile_aus.png")


# ── SWR-UI-006: Zusatzfenster Verlauf / Hilfe ───────────────────


def verlauf(z, fid="verlauf-1", art="verlauf", titel="heute", md=None):
    md = md or "Zusammenfassung des Tages.\n\n- 10:00 Du: Hallo\n- 10:01 Jarvis: Guten Morgen"
    z.verarbeite(nachricht("fenster_oeffnen", fenster_id=fid, art=art, titel=titel, markdown=md))
    pump()


def test_verlauf_oeffnet_zusatzfenster_ueber_der_rechten_spalte(ui):
    z, fenster = ui
    assert zusatzfenster() == []  # ohne fenster_oeffnen gibt es kein Zusatzfenster (Anzeigeseite; Kernseite: TASK-030)
    verlauf(z)
    (f,) = zusatzfenster()
    assert f.objectName() == "zusatzfenster_verlauf-1" and f.isVisible()
    w = f.contentItem()
    assert sichtbar(w, "fensterKopf") == ["VERLAUF"] and sichtbar(w, "fensterTitel") == ["heute"]
    assert sichtbar(w, "listeneintrag") == ["10:00 Du: Hallo", "10:01 Jarvis: Guten Morgen"]
    s = fenster.height() / 1080
    s = max(0.75, min(2.0, s))
    assert f.x() >= fenster.x() + TOK["groesse"]["kern_width"] * s - 1  # Ring-Spalte bleibt frei
    assert f.y() >= fenster.y() + TOK["groesse"]["statusbar_height"] * s
    assert f.x() + f.width() <= fenster.x() + fenster.width()
    assert f.y() + f.height() <= fenster.y() + fenster.height()
    assert f.flags() & Qt.WindowType.FramelessWindowHint
    foto(f, "SWR-UI-006_verlaufsfenster.png")


def test_hilfe_und_stapel_mit_versatz(ui):
    z, fenster = ui
    verlauf(z, "verlauf-1")
    verlauf(z, "hilfe", "hilfe", "Hilfe", "# Befehle\n\n- **Jarvis stopp** – abbrechen")
    ids = sorted(w.objectName() for w in zusatzfenster())
    assert ids == ["zusatzfenster_hilfe", "zusatzfenster_verlauf-1"]
    nach_name = {w.objectName(): w for w in zusatzfenster()}
    unten, oben = nach_name["zusatzfenster_verlauf-1"], nach_name["zusatzfenster_hilfe"]
    assert oben.x() > unten.x() and oben.y() > unten.y()
    assert sichtbar(oben.contentItem(), "fensterKopf") == ["HILFE"]
    foto(oben, "SWR-UI-006_hilfefenster_im_stapel.png")


def test_esc_schliesst_oberstes_fenster_und_meldet_dem_kern(ui):
    z, fenster = ui
    gemeldet = []
    z.fensterGeschlossen.connect(lambda i, u: gemeldet.append((i, u)))
    verlauf(z, "a")
    verlauf(z, "b")
    oben = next(w for w in zusatzfenster() if w.objectName() == "zusatzfenster_b")
    oben.requestActivate()
    pump()
    QTest.keyClick(oben, Qt.Key.Key_Escape)
    pump()
    assert gemeldet == [("b", "tastatur")]
    assert [w.objectName() for w in zusatzfenster()] == ["zusatzfenster_a"]


def test_klick_auf_schliessen_meldet_maus(ui):
    z, fenster = ui
    gemeldet = []
    z.fensterGeschlossen.connect(lambda i, u: gemeldet.append((i, u)))
    verlauf(z)
    (f,) = zusatzfenster()
    knopf = element(f.contentItem(), "schliessenKnopf")
    p = knopf.mapToScene(QPointF(0, 0))
    QTest.mouseClick(f, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                     QPoint(int(p.x() + knopf.width() / 2), int(p.y() + knopf.height() / 2)))
    pump()
    assert gemeldet == [("verlauf-1", "maus")] and zusatzfenster() == []


def test_kern_schliesst_fenster_ohne_rueckmeldung(ui):
    z, fenster = ui
    gemeldet = []
    z.fensterGeschlossen.connect(lambda i, u: gemeldet.append((i, u)))
    verlauf(z)
    z.verarbeite(nachricht("fenster_schliessen", fenster_id="@oberstes"))
    pump()
    assert zusatzfenster() == [] and gemeldet == []


# ── SWR-UI-008: Scrollen per Sprache ────────────────────────────


def drei_seiten(z, ansicht):
    """Langfassung von etwa drei Bildschirmseiten (Höhe der Ansicht)."""
    n = 30
    for _ in range(3):
        absaetze = "\n\n".join(f"Absatz {i} " + "Text " * 25 for i in range(n))
        z.verarbeite(nachricht("langfassung", antwort_id="a", markdown=absaetze))
        pump()
        verhaeltnis = ansicht.property("contentHeight") / ansicht.property("height")
        n = max(1, round(n * 3.2 / verhaeltnis))
    assert 3.0 <= verhaeltnis <= 3.6, verhaeltnis


def test_weiter_runter_verschiebt_um_eine_seite_und_bleibt_am_ende_stehen(ui):
    """Der Befehl geht durch den echten Dialog; der Bearbeiter (Modellzugang) zählt jede Anfrage mit."""
    z, fenster = ui
    ansicht = element(fenster.contentItem(), "langfassungAnsicht")
    drei_seiten(z, ansicht)
    hoehe = ansicht.property("height")
    maximum = ansicht.property("contentHeight") - hoehe
    ansicht.setProperty("contentY", 0.0)
    pump()
    foto(fenster, "SWR-UI-008_vor_dem_scrollen.png")
    bearbeiter = ListenBearbeiter()
    dialog, anzeige, _, _, _, _, erkenner = _dialog(*["Weiter runter"] * 12, *["Weiter hoch"] * 6,
                                                    bearbeiter=bearbeiter)
    gesendet = 0

    async def sprich():
        """Eine Äußerung durch den Dialog; die Anzeigenachrichten des Kerns gehen an die Anzeige."""
        nonlocal gesendet
        k = erkenner.aufrufe + 1
        dialog.aeusserung(_aeusserung())
        await _warte_bis(lambda: erkenner.aufrufe == k and dialog.zustand is Zustand.ZUHOEREN and not dialog._offen)
        for n in anzeige.nachrichten[gesendet:]:
            senden(z, dict(n))
        gesendet = len(anzeige.nachrichten)
        pump()
        return ansicht.property("contentY")

    async def ablauf():
        dialog.bereit()
        erste = await sprich()
        assert abs(erste - 0.8 * hoehe) < 1.5  # eine Bildschirmseite (80 % der Höhe, Überlappung für den Lesefluss)
        foto(fenster, "SWR-UI-008_nach_weiter_runter.png")
        positionen = [erste] + [await sprich() for _ in range(11)]
        assert positionen[-1] == pytest.approx(maximum, abs=1.0)  # am Ende
        assert positionen[-1] == positionen[-2]  # und dort bleibt die Position stehen
        assert max(positionen) <= maximum + 1.0
        assert await sprich() == pytest.approx(maximum - 0.8 * hoehe, abs=1.5)  # „Weiter hoch“
        hoch = [await sprich() for _ in range(5)]
        assert hoch == sorted(hoch, reverse=True)
        assert hoch[-1] == 0  # nach mehrmals „Weiter hoch“ steht die Ansicht oben
        await dialog.stoppen()

    _lauf(ablauf())
    scrollen = [n for n in anzeige.nachrichten if n["typ"] == "scrollen"]
    assert [n["richtung"] for n in scrollen] == ["runter"] * 12 + ["hoch"] * 6
    assert bearbeiter.anfragen == []  # kein Modellaufruf: der Befehl erreicht den Bearbeiter nie


def test_scrollen_geht_an_das_oberste_zusatzfenster(ui):
    z, fenster = ui
    md = "\n\n".join(f"- Eintrag {i} " + "Text " * 30 for i in range(80))
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown="\n\n".join(f"Absatz {i}" * 30 for i in range(80))))
    verlauf(z, md=md)
    pump()
    (f,) = zusatzfenster()
    ansicht = element(f.contentItem(), "fensterAnsicht")
    haupt = element(fenster.contentItem(), "langfassungAnsicht")
    z.verarbeite(nachricht("scrollen", richtung="runter"))
    pump()
    assert ansicht.property("contentY") == pytest.approx(0.8 * ansicht.property("height"), abs=1.5)
    assert haupt.property("contentY") == 0
    z.verarbeite(nachricht("fenster_schliessen", fenster_id="@oberstes"))
    pump()
    z.verarbeite(nachricht("scrollen", richtung="runter"))
    pump()
    assert haupt.property("contentY") > 0


def test_scrollen_ohne_inhalt_ist_wirkungslos(ui):
    z, fenster = ui
    z.verarbeite(nachricht("scrollen", richtung="runter"))
    z.verarbeite(nachricht("scrollen", richtung="hoch"))
    pump()
    assert element(fenster.contentItem(), "langfassungAnsicht").property("contentY") == 0


# ── Sicherheit (ARCH-004, SEC-F-01/-02): nur Klartext, keine Netzzugriffe ──


def test_alle_text_elemente_sind_plaintext_auch_zur_laufzeit(ui):
    z, fenster = ui
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown=MARKDOWN + "\n<b>fett</b> <img src=x>"))
    verlauf(z, md="<script>alert(1)</script> [x](http://x.invalid)")
    z.verarbeite(nachricht("debug", an=True))
    z.verarbeite(nachricht("debug_text", text="<i>x</i>", erkenner="vosk"))
    pump()
    texte = [o for w in [fenster, *zusatzfenster()] for o in items(w.contentItem())
             if o.metaObject().className().startswith("QQuickText")]
    assert len(texte) > 20
    assert all(aufzaehlung(t, "textFormat") == PLAINTEXT for t in texte)
    assert any(t.property("text") == "<b>fett</b> <img src=x>" for t in texte)  # wörtlich, nicht interpretiert


def test_prompt_injection_anzeige_faelle_loesen_keine_netzzugriffe_aus(ui):
    """PI-21 … PI-23 (A-8): Bilder, Links und HTML aus Antworten bleiben Text; der Listener sieht keine Verbindung."""
    import socket
    import threading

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
                treffer.append(c.recv(100))
                c.close()
            except OSError:
                pass

    t = threading.Thread(target=annehmen, daemon=True)
    t.start()
    z, fenster = ui
    url = f"http://127.0.0.1:{port}/x"
    z.verarbeite(nachricht("langfassung", antwort_id="a",
                           markdown=f'<img src="{url}">\n\n![b]({url}) [l]({url}) <a href="{url}">a</a>\n\n'
                                    f'<iframe src="{url}"></iframe><script src="{url}"></script>'))
    verlauf(z, md=f'<img src="file:///etc/passwd"> [x](file:///etc/passwd) <style>@import url("{url}");</style>')
    for _ in range(20):
        pump()
        time.sleep(0.02)
    stop.set()
    t.join(1)
    srv.close()
    assert treffer == []
    assert any(url in a for a in sichtbar(fenster.contentItem(), "absatz"))  # als Text sichtbar, nicht abgerufen


# ── Grenzen für Tabellen in der echten Engine (SEC-F-09) ────────


def rss_mb() -> float:
    with open("/proc/self/statm") as f:
        return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e6


@pytest.mark.parametrize("breit", [False, True], ids=["200kb_zeilen", "150x150"])
def test_riesige_tabelle_rendert_schnell_und_mit_hinweis(ui, breit):
    z, fenster = ui
    if breit:
        kopf, trenner, zeile = "|".join(["k"] * 150), "|".join(["-"] * 150), "|".join(["x"] * 150)
        md = "\n".join([kopf, trenner, *[zeile] * 150])
    else:
        md = ("a|b\n-|-\n" + "1|2\n" * 60_000)[:200_000]
    vorher = rss_mb()
    t0 = time.perf_counter()
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown=md))
    pump()
    QTest.qWait(50)
    assert time.perf_counter() - t0 < 1.0
    assert rss_mb() - vorher < 150
    w = fenster.contentItem()
    zellen = sichtbar(w, "tabellenzelle")
    assert 0 < len(zellen) <= 500
    assert sichtbar(w, "tabellenHinweis") == ["… Tabelle gekürzt"]
    foto(fenster, f"SEC-F-09_tabelle_gekuerzt_{'breit' if breit else 'lang'}.png")


def test_ungekuerzte_tabelle_zeigt_keinen_hinweis(ui):
    z, fenster = ui
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown="a|b\n-|-\n1|2"))
    pump()
    assert sichtbar(fenster.contentItem(), "tabellenHinweis") == []


# ── Einzeilige Felder (SEC-F-10) ────────────────────────────────


def test_einzeilige_felder_haben_maximumlinecount_1(ui):
    z, fenster = ui
    z.verarbeite(nachricht("debug", an=True))
    z.verarbeite(nachricht("debug_text", text="eins\nzwei\ndrei", erkenner="vosk"))
    verlauf(z, titel="Titel\nzweite Zeile")
    pump()
    assert element(fenster.contentItem(), "debugText").property("maximumLineCount") == 1
    assert sichtbar(fenster.contentItem(), "debugText") == ["„eins zwei drei“"]
    (f,) = zusatzfenster()
    titel = element(f.contentItem(), "fensterTitel")
    assert titel.property("maximumLineCount") == 1 and titel.property("text") == "Titel zweite Zeile"


# ── Gemeinsame Grenze für Delegates, Wortlänge (SEC-F-12 … -14) ──


def _texte_mit_umbruch(wurzel):
    return [o for o in items(wurzel) if o.metaObject().className().startswith("QQuickText")
            and o.objectName() in ("absatz", "ueberschrift", "listeneintrag", "tabellenzelle", "tabellenHinweis")]


def test_fliesstext_bricht_bei_wortgrenze_oder_ueberall_um(ui):
    z, fenster = ui
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown="## h\n\ntext\n\n- l\n\na|b\n-|-\n1|2"))
    pump()
    texte = _texte_mit_umbruch(fenster.contentItem())
    assert len(texte) >= 5
    assert all(aufzaehlung(t, "wrapMode") == WRAP_WORT_ODER_UEBERALL for t in texte if t.property("visible"))


LANG = "x" * 200_000
GRENZ_FAELLE = {
    "liste_200kb": "\n".join(f"- {i}" for i in range(50_000))[:200_000],
    "tabellen_22000": ("a|b\n-|-\n1|2\n\n" * 22_000)[:200_000],
    "absaetze_2000": "\n\n".join(["kurz"] * 2000),
    "ueberschrift_ohne_leerzeichen": "# " + LANG,
    "absatz_ohne_leerzeichen": LANG,
    "tabellenzelle_ohne_leerzeichen": "a|b\n-|-\n" + LANG[:100_000] + "|" + LANG[:90_000],
    "listeneintrag_ohne_leerzeichen": "- " + LANG,
}


@pytest.mark.parametrize("name", sorted(GRENZ_FAELLE))
def test_engine_rendert_grenzfaelle_schnell_und_klein(ui, name):
    z, fenster = ui
    vorher = rss_mb()
    t0 = time.perf_counter()
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown=GRENZ_FAELLE[name]))
    pump()
    QTest.qWait(50)
    assert time.perf_counter() - t0 < 1.0, name
    assert rss_mb() - vorher < 150, name
    w = fenster.contentItem()
    namen = ("absatz", "ueberschrift", "listeneintrag", "tabellenzelle", "tabellenHinweis")
    assert sum(len(sichtbar(w, n)) for n in namen) <= 400  # gemeinsame Grenze je Dokument
    assert all(len(t) <= 5001 for n in ("absatz", "ueberschrift", "listeneintrag", "tabellenzelle")
               for t in sichtbar(w, n))
