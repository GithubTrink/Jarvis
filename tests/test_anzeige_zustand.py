"""TASK-032: Zustandsobjekt der Anzeige (ARCH-004/ARCH-026) – SWR-UI-002 (Statusleiste), SWR-UI-009 (Banner)."""

from __future__ import annotations

import pytest

from tests.anzeige_hilfen import Uhr, abbild, kosten, nachricht

pytest.importorskip("PySide6")

from jarvis.anzeige.zustand import AnzeigeZustand  # noqa: E402


@pytest.fixture
def uhr():
    return Uhr()


@pytest.fixture
def z(uhr):
    zustand = AnzeigeZustand(jetzt=uhr)
    zustand.setze_verbunden(True)
    zustand.verarbeite(nachricht("zustand_voll", **abbild()))
    return zustand


def test_ohne_verbindung_kern_nicht_verbunden(uhr):
    z = AnzeigeZustand(jetzt=uhr)
    assert z.zustandText == "Kern nicht verbunden"
    assert z.heuteText == z.monatText == z.restText == "–"
    assert [b["art"] for b in z.banner] == ["kern"]
    assert "Kern nicht verbunden" in z.banner[0]["text"]


def test_verbindung_hergestellt_entfernt_kern_banner(uhr):
    z = AnzeigeZustand(jetzt=uhr)
    z.setze_verbunden(True)
    assert z.banner == []
    z.setze_verbunden(False)
    assert [b["art"] for b in z.banner] == ["kern"]


@pytest.mark.parametrize(
    ("felder", "erwartet"),
    [
        ({"zustand": "zuhoeren"}, "hört zu"),
        ({"zustand": "zuhoeren", "offline": True}, "hört zu – nur Befehle"),
        ({"zustand": "arbeiten", "thema": "Cronjob einrichten"}, "arbeitet: Cronjob einrichten"),
        ({"zustand": "erkennen", "thema": None}, "arbeitet …"),
        ({"zustand": "sprechen", "thema": "Cronjob"}, "spricht"),
        ({"zustand": "mute"}, "Mute – sag „Jarvis weiter“"),
        ({"zustand": "startet"}, "startet …"),
    ],
)
def test_zustandstexte_mit_thema(z, felder, erwartet):
    felder = {"thema": None, "offline": False, **felder}
    z.verarbeite(nachricht("zustand", **felder))
    assert z.zustandText == erwartet


def test_zuhoeren_bei_gesperrtem_zugang_nur_befehle(z):
    z.verarbeite(nachricht("kosten", kosten=kosten(zugang="gesperrt", zugang_name=None)))
    assert z.zustandText == "hört zu – nur Befehle"


@pytest.mark.parametrize(
    ("felder", "erwartet"),
    [
        ({"modus": "kurz", "schritt": None, "schritte_gesamt": None}, "kurz"),
        ({"modus": "schritte", "schritt": 3, "schritte_gesamt": 5}, "Schritt 3 von 5"),
        ({"modus": "gespraech", "schritt": None, "schritte_gesamt": None}, "Gespräch"),
    ],
)
def test_modus_text(z, felder, erwartet):
    z.verarbeite(nachricht("modus", **felder))
    assert z.modusText == erwartet


def test_kosten_format_und_schaetzung(z):
    z.verarbeite(nachricht("kosten", kosten=kosten(heute_usd=0.4, monat_usd=1234.5, rest_usd=81.9, geschaetzt=True)))
    assert z.heuteText == "≈ 0,40 $"
    assert z.monatText == "≈ 1.234,50 $"
    assert z.restText == "≈ 81,90 $"
    assert z.geschaetzt is True
    assert z.heuteLabel == "HEUTE · GESCHÄTZT"
    assert z.monatLabel == "MONAT · GESCHÄTZT"
    assert z.restLabel == "REST VON 100 $ · GESCHÄTZT"


def test_kosten_nicht_geschaetzt(z):
    assert z.heuteText == "0,42 $"
    assert z.restText == "81,90 $"
    assert z.heuteLabel == "HEUTE"
    assert z.restLabel == "REST VON 100 $"
    assert z.geschaetzt is False


@pytest.mark.parametrize(("stufe", "farbe"), [("normal", "text"), ("warnung", "warn"), ("gesperrt", "error")])
def test_restfarbe_nach_warnstufe(z, stufe, farbe):
    z.verarbeite(nachricht("kosten", kosten=kosten(warnstufe=stufe)))
    assert z.restFarbe == farbe


def test_modell_segment_nur_bei_ausweich_oder_gesperrt(z):
    assert z.modellText == ""
    z.verarbeite(nachricht("kosten", kosten=kosten(zugang="ausweich", zugang_name="OpenRouter")))
    assert z.modellText == "OpenRouter (Ausweich)"
    assert z.modellFarbe == "warn"
    z.verarbeite(nachricht("kosten", kosten=kosten(zugang="gesperrt", zugang_name=None)))
    assert z.modellText == "gesperrt"
    assert z.modellFarbe == "error"


def test_offline_segment_und_banner(z):
    assert z.offline is False
    z.verarbeite(nachricht("zustand", zustand="zuhoeren", thema=None, offline=True))
    assert z.offline is True
    assert [b["art"] for b in z.banner] == ["offline"]
    z.verarbeite(nachricht("zustand", zustand="zuhoeren", thema=None, offline=False))
    assert z.offline is False
    assert z.banner == []


def test_symbolfarbe_nach_zustand(z):
    for zustand, farbe in [("zuhoeren", "accent"), ("arbeiten", "warn"), ("sprechen", "speak"), ("mute", "error")]:
        z.verarbeite(nachricht("zustand", zustand=zustand, thema=None, offline=False))
        assert z.symbolFarbe == farbe


def test_zustandswechsel_signalisiert_aenderung(z):
    gezaehlt = []
    z.geaendert.connect(lambda: gezaehlt.append(1))
    z.verarbeite(nachricht("zustand", zustand="sprechen", thema=None, offline=False))
    assert gezaehlt


def test_banner_60_s_dann_weg_statusleiste_bleibt(z, uhr):
    z.verarbeite(nachricht("zustand", zustand="arbeiten", thema="Thema", offline=False))
    z.verarbeite(nachricht("meldung", stufe="warnung", text="80 % des Monatsguthabens verbraucht.", dauer_s=60))
    assert [b["text"] for b in z.banner] == ["80 % des Monatsguthabens verbraucht."]
    assert z.banner[0]["stufe"] == "warnung"
    uhr.weiter(59.9)
    z.tick()
    assert len(z.banner) == 1
    uhr.weiter(0.1)
    z.tick()
    assert z.banner == []
    assert z.zustandText == "arbeitet: Thema"


def test_banner_ohne_dauer_bleibt(z, uhr):
    z.verarbeite(nachricht("meldung", stufe="fehler", text="Echo-Unterdrückung fehlt.", dauer_s=None))
    uhr.weiter(3600)
    z.tick()
    assert len(z.banner) == 1


def test_banner_reihenfolge_kern_offline_sonstige(uhr):
    z = AnzeigeZustand(jetzt=uhr)
    z.setze_verbunden(True)
    z.verarbeite(nachricht("meldung", stufe="info", text="Lautstärke 70 %", dauer_s=5))
    z.verarbeite(nachricht("zustand", zustand="zuhoeren", thema=None, offline=True))
    z.setze_verbunden(False)
    assert [b["art"] for b in z.banner] == ["kern", "offline", "meldung"]


def test_banner_anzahl_begrenzt(z):
    for i in range(20):
        z.verarbeite(nachricht("meldung", stufe="info", text=f"m{i}", dauer_s=None))
    assert len(z.banner) <= 5
    assert z.banner[-1]["text"] == "m19"


def test_zustand_voll_setzt_alles(uhr):
    z = AnzeigeZustand(jetzt=uhr)
    z.setze_verbunden(True)
    z.verarbeite(
        nachricht(
            "zustand_voll",
            **abbild(zustand="arbeiten", thema="X", modus="schritte", kosten=kosten(geschaetzt=True), offline=True),
        )
    )
    assert z.zustandText == "arbeitet: X"
    assert z.modusText == "Schritt"
    assert z.offline is True
    assert z.heuteText == "≈ 0,42 $"


def test_unbekannter_typ_wird_ignoriert(z):
    vorher = z.zustandText
    z.verarbeite(nachricht("pegel", wert=0.5))
    assert z.zustandText == vorher
