"""TASK-033: Inhalte der Anzeige im Zustandsobjekt – Langfassung, Schrittansicht, Zusatzfenster, Debug, Scrollen.

@verifies SWR-UI-003, SWR-UI-005, SWR-UI-006, SWR-UI-007, SWR-UI-008 (Zustandsseite; QML: test_anzeige_inhalt_fenster)
"""

from __future__ import annotations

import pytest

from tests.anzeige_hilfen import Uhr, abbild, nachricht

pytest.importorskip("PySide6")

from jarvis.anzeige.zustand import MAX_FENSTER, AnzeigeZustand  # noqa: E402


@pytest.fixture
def z():
    zustand = AnzeigeZustand(jetzt=Uhr())
    zustand.setze_verbunden(True)
    zustand.verarbeite(nachricht("zustand_voll", **abbild()))
    return zustand


def schritte(aktuell=3, n=5):
    return {
        "eintraege": [{"nr": i, "anzeige": f"Titel {i}\nDetail {i}", "erledigt": i < aktuell} for i in range(1, n + 1)],
        "aktuell": aktuell,
    }


# ── Langfassung (SWR-UI-003) ────────────────────────────────────


def test_langfassung_wird_zu_bloecken_und_ersetzt_den_inhalt(z):
    assert z.inhaltArt == "leer" and z.bloecke == []
    z.verarbeite(nachricht("langfassung", antwort_id="a-1", markdown="Vorspann\n\n## Titel\n\n- a\n- b"))
    assert z.inhaltArt == "langfassung"
    assert [b["art"] for b in z.bloecke] == ["absatz", "h", "liste"]
    z.verarbeite(nachricht("langfassung", antwort_id="a-2", markdown="Neu"))
    assert [b["text"] for b in z.bloecke] == ["Neu"]


def test_anzeige_leeren_entfernt_langfassung_und_schritte(z):
    z.verarbeite(nachricht("langfassung", antwort_id="a-1", markdown="x"))
    z.verarbeite(nachricht("anzeige_leeren"))
    assert z.inhaltArt == "leer" and z.bloecke == [] and z.schrittListe == []
    z.verarbeite(nachricht("schritte", schritte=schritte()))
    z.verarbeite(nachricht("anzeige_leeren"))
    assert z.inhaltArt == "leer" and z.schrittListe == []


def test_zustand_voll_uebernimmt_langfassung_schritte_und_debug(z):
    z.verarbeite(nachricht("zustand_voll", **abbild(langfassung="## A", debug=True)))
    assert z.inhaltArt == "langfassung" and z.bloecke[0]["text"] == "A" and z.debugSichtbar is True
    z.verarbeite(nachricht("zustand_voll", **abbild(schritte=schritte(2, 4))))
    assert z.inhaltArt == "schritte" and len(z.schrittListe) == 4 and z.debugSichtbar is False
    z.verarbeite(nachricht("zustand_voll", **abbild()))
    assert z.inhaltArt == "leer"


# ── Schrittansicht (SWR-UI-005) ─────────────────────────────────


def test_schritte_erledigt_aktuell_offen(z):
    z.verarbeite(nachricht("schritte", schritte=schritte(aktuell=3, n=5)))
    assert z.inhaltArt == "schritte"
    assert [s["status"] for s in z.schrittListe] == ["erledigt", "erledigt", "aktuell", "offen", "offen"]
    assert [s["nr"] for s in z.schrittListe] == [1, 2, 3, 4, 5]
    assert z.schrittListe[2] == {"nr": 3, "titel": "Titel 3", "detail": "Detail 3", "status": "aktuell",
                                 "beschreibung": "Schritt 3 von 5, aktuell: Titel 3"}
    assert z.schrittListe[0]["beschreibung"] == "Schritt 1 von 5, erledigt: Titel 1"


def test_schritt_ohne_detail_und_titel_wird_gekuerzt(z):
    z.verarbeite(nachricht("schritte", schritte={"eintraege": [{"nr": 1, "anzeige": "nur Titel", "erledigt": False}],
                                                 "aktuell": 1}))
    assert z.schrittListe[0]["titel"] == "nur Titel" and z.schrittListe[0]["detail"] == ""


def test_schritte_ersetzen_langfassung_und_umgekehrt(z):
    z.verarbeite(nachricht("langfassung", antwort_id="a", markdown="x"))
    z.verarbeite(nachricht("schritte", schritte=schritte()))
    assert z.inhaltArt == "schritte"
    z.verarbeite(nachricht("langfassung", antwort_id="b", markdown="y"))
    assert z.inhaltArt == "langfassung"


# ── Zusatzfenster (SWR-UI-006) ──────────────────────────────────


def oeffne(z, fid="verlauf-1", art="verlauf", titel="heute", md="Zusammenfassung\n\n- 10:00 Du: Hallo"):
    z.verarbeite(nachricht("fenster_oeffnen", fenster_id=fid, art=art, titel=titel, markdown=md))


def test_fenster_oeffnen_mit_aufbereitetem_inhalt(z):
    oeffne(z)
    (f,) = z.fenster
    assert (f["id"], f["art"], f["titel"], f["kopf"]) == ("verlauf-1", "verlauf", "heute", "VERLAUF")
    assert [b["art"] for b in f["bloecke"]] == ["absatz", "liste"]
    oeffne(z, "hilfe", "hilfe", "Hilfe", "# Befehle")
    assert [f["id"] for f in z.fenster] == ["verlauf-1", "hilfe"] and z.fenster[1]["kopf"] == "HILFE"


def test_gleiche_id_ersetzt_und_stapelt_oben(z):
    oeffne(z, "a")
    oeffne(z, "b")
    oeffne(z, "a", titel="neu")
    assert [f["id"] for f in z.fenster] == ["b", "a"] and z.fenster[1]["titel"] == "neu"


def test_fenster_schliessen_per_id_und_oberstes(z):
    oeffne(z, "a")
    oeffne(z, "b")
    oeffne(z, "c")
    z.verarbeite(nachricht("fenster_schliessen", fenster_id="b"))
    assert [f["id"] for f in z.fenster] == ["a", "c"]
    z.verarbeite(nachricht("fenster_schliessen", fenster_id="@oberstes"))
    assert [f["id"] for f in z.fenster] == ["a"]
    z.verarbeite(nachricht("fenster_schliessen", fenster_id="gibts-nicht"))
    z.verarbeite(nachricht("fenster_schliessen", fenster_id="@oberstes"))
    z.verarbeite(nachricht("fenster_schliessen", fenster_id="@oberstes"))  # leerer Stapel: kein Fehler
    assert z.fenster == []


def test_fensterzahl_ist_begrenzt(z):
    for i in range(MAX_FENSTER + 3):
        oeffne(z, f"f{i}")
    assert len(z.fenster) == MAX_FENSTER and z.fenster[-1]["id"] == f"f{MAX_FENSTER + 2}"


def test_schliesse_fenster_von_der_oberflaeche_meldet_ursache(z):
    oeffne(z, "a")
    oeffne(z, "b")
    gemeldet = []
    z.fensterGeschlossen.connect(lambda i, u: gemeldet.append((i, u)))
    z.schliesseFenster("b", "tastatur")
    z.schliesseFenster("gibts-nicht", "maus")
    assert gemeldet == [("b", "tastatur")] and [f["id"] for f in z.fenster] == ["a"]


def test_zustand_voll_setzt_fensterliste_auf_die_genannten_ids(z):
    oeffne(z, "a", md="Inhalt A")
    z.verarbeite(nachricht("zustand_voll", **abbild(fenster=[{"fenster_id": "a", "art": "verlauf"},
                                                              {"fenster_id": "h", "art": "hilfe"}])))
    assert [f["id"] for f in z.fenster] == ["a", "h"]
    assert z.fenster[0]["bloecke"][0]["text"] == "Inhalt A"  # bekannter Inhalt bleibt
    assert z.fenster[1]["titel"] == "Hilfe" and z.fenster[1]["bloecke"] == []
    z.verarbeite(nachricht("zustand_voll", **abbild()))
    assert z.fenster == []


# ── Debug (SWR-UI-007) ──────────────────────────────────────────


def test_debug_aus_zeigt_keinen_erkannten_text(z):
    assert z.debugSichtbar is False
    z.verarbeite(nachricht("debug_text", text="geheim gesagt", erkenner="vosk"))
    assert z.debugSichtbar is False and z.debugText == "„–“"


def test_debug_an_zeigt_text_erkenner_und_uhrzeit(z):
    z.verarbeite(nachricht("debug", an=True))
    assert z.debugSichtbar is True and z.debugText == "„–“"
    z.verarbeite(nachricht("debug_text", text="Wie spät ist es", erkenner="whisper"))
    assert z.debugText == "„Wie spät ist es“" and z.debugErkenner == "whisper" and z.debugZeit == "10:00:00"
    z.verarbeite(nachricht("debug_text", text="zweiter", erkenner="vosk"))
    assert z.debugText == "„zweiter“" and z.debugErkenner == "vosk"


def test_debug_aus_loescht_den_text_wieder(z):
    z.verarbeite(nachricht("debug", an=True))
    z.verarbeite(nachricht("debug_text", text="x", erkenner="vosk"))
    z.verarbeite(nachricht("debug", an=False))
    assert z.debugSichtbar is False and z.debugText == "„–“" and z.debugErkenner == ""
    z.verarbeite(nachricht("debug", an=True))
    assert z.debugText == "„–“"


# ── Scrollen (SWR-UI-008) ───────────────────────────────────────


def test_scrollen_wird_als_signal_weitergegeben(z):
    gemeldet = []
    z.scrollen.connect(gemeldet.append)
    z.verarbeite(nachricht("scrollen", richtung="runter"))
    z.verarbeite(nachricht("scrollen", richtung="hoch"))
    assert gemeldet == ["runter", "hoch"]


def test_tokens_liefern_zeilenhoehe():
    from jarvis.anzeige.tokens import lade_tokens

    assert lade_tokens()["schrift"]["zeilenhoehe"]["body"] == 1.5


# ── Einzeilige Felder (SEC-F-10) ────────────────────────────────


def test_debug_text_ist_einzeilig(z):
    z.verarbeite(nachricht("debug", an=True))
    z.verarbeite(nachricht("debug_text", text="a\nb\r\nc\u2028d\u2029e", erkenner="vosk"))
    assert z.debugText == "„a b  c d e“"


def test_fenstertitel_ist_einzeilig(z):
    titel = "heute\ngestern\u2028x\r"
    z.verarbeite(nachricht("fenster_oeffnen", fenster_id="v", art="verlauf", titel=titel, markdown="a"))
    assert z.fenster[0]["titel"] == "heute gestern x"
