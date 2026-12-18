"""TASK-025 / SWR-CORE-003 … -006: Antwortmodi kurz, Schritt für Schritt, Gespräch; Wechsel und Zurufe (ARCH-013)."""

from __future__ import annotations

import dataclasses

import pytest

from jarvis.config import lade
from jarvis.core.antwortmodus import (
    MODI,
    ZURUFE,
    Antwortmodus,
    kuerze,
    saetze,
    sprechdauer_s,
    teile,
)
from jarvis.ipc.schema import pruefe as pruefe_ipc
from jarvis.model.antwort import pruefe


@pytest.fixture
def konf():
    return lade().antwort


def antwort(sprechtext: str, modus: str = "kurz", *, schritte=None, abgeschlossen: bool = True) -> dict:
    meta = {"modus": modus, "thema": "Test", "rueckfrage": False, "sicherheit": 0.9, "eskalation": None,
            "thema_abgeschlossen": abgeschlossen, "lokale_aktion": None}
    if schritte is not None:
        meta["schritte"] = schritte
    objekt = {"sprechtext": sprechtext, "anzeige": "", "meta": meta}
    assert pruefe(objekt) == []  # Fake-Antworten folgen dem Schema (ARCH-003)
    return objekt


# --- Satzgrenzen ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "anzahl"),
    [
        ("Eins. Zwei! Drei? Vier.", 4),
        ("Das geht z. B. mit cron. Fertig.", 2),
        ("Das geht z.B. mit cron. Fertig.", 2),
        ("Am 3. Dezember geht es los. Gut.", 2),
        ("Dr. Müller kommt bzw. ruft an. Danach usw. ist Schluss.", 2),
        ("Version 1.5 ist da. Juhu.", 2),
        ("Er sagte: „Komm her.“ Dann ging er.", 2),
        ("Ohne Punkt am Ende", 1),
        ("Was? Wirklich?! Ja…  Gut.", 4),
        ("", 0),
    ],
)
def test_satzgrenzen_deutsch(text, anzahl):
    assert len(saetze(text)) == anzahl


def test_saetze_ergeben_zusammen_den_text():
    text = "Eins ist gut. Zwei z. B. auch!  Drei?"
    assert " ".join(saetze(text)) == "Eins ist gut. Zwei z. B. auch! Drei?"


# --- SWR-CORE-003: Modus „kurz“ ---------------------------------------------------------------------------------


def test_kuerze_auf_drei_saetze():
    text, gekuerzt = kuerze("A eins. B zwei. C drei. D vier. E fünf.", 3)
    assert text == "A eins. B zwei. C drei." and gekuerzt


def test_kuerze_laesst_kurze_texte_unveraendert():
    assert kuerze("A eins. B zwei. C drei.", 3) == ("A eins. B zwei. C drei.", False)


def test_modus_kurz_kuerzt_sprechtext_mit_mehr_als_drei_saetzen(konf):
    m = Antwortmodus(konf)
    aus = m.verarbeite(antwort("Eins. Zwei. Drei. Vier. Fünf."))
    assert aus.beitraege == ("Eins. Zwei. Drei.",)
    assert aus.gekuerzt  # Protokollvermerk
    assert aus.ansage is None and m.modus == "kurz"


def test_modus_kurz_satzgrenze_aus_konfiguration(konf):
    konf2 = dataclasses.replace(konf, kurz=dataclasses.replace(konf.kurz, saetze_max=2))
    aus = Antwortmodus(konf2).verarbeite(antwort("Eins. Zwei. Drei."))
    assert aus.beitraege == ("Eins. Zwei.",)


# --- SWR-CORE-004: Schritt für Schritt ----------------------------------------------------------------------------

FUENF = [{"nr": i, "sprechtext": f"Schritt {i}: tu {i}.", "anzeige": f"- {i}"} for i in range(1, 6)]


def test_fuenf_schritte_in_fuenf_beitraegen(konf):
    m = Antwortmodus(konf)
    aus = m.verarbeite(antwort("Wir richten cron ein. Schritt 1: tu 1.", "schritte", schritte=FUENF))
    gesprochen = list(aus.beitraege)
    assert len(gesprochen) == 1  # nur Einleitung + Schritt 1
    assert m.schritt == 1 and m.schritte_gesamt == 5
    for _ in range(4):
        gesprochen.append(m.weiter())
    assert gesprochen[1:] == [f"Schritt {i}: tu {i}." for i in range(2, 6)]
    assert len(gesprochen) == 5
    assert m.weiter() is None  # nach dem letzten Schritt kommt nichts mehr
    assert m.schritt == 5


def test_schritte_im_sprechtext_werden_nicht_vorweg_gesprochen(konf):
    """Kritiker TASK-025 F-03: Schreibt das Modell alle Schritte in den Sprechtext, spricht der Kern trotzdem nur
    Einleitung und Schritt 1; „weiter“ liefert Schritt 2 (Fake-Modell spielt nicht mit)."""
    m = Antwortmodus(konf)
    alles = "Wir richten cron ein. " + " ".join(s["sprechtext"] for s in FUENF)
    aus = m.verarbeite(antwort(alles, "schritte", schritte=FUENF))
    assert aus.beitraege == ("Wir richten cron ein. Schritt 1: tu 1.",)
    assert m.weiter() == "Schritt 2: tu 2."


def test_sprechtext_beginnt_mit_schritt_eins_ohne_doppelung(konf):
    m = Antwortmodus(konf)
    echt = [{"nr": 1, "sprechtext": "Öffne das Terminal.", "anzeige": "- 1"},
            {"nr": 2, "sprechtext": "Tippe crontab ein.", "anzeige": "- 2"}]
    aus = m.verarbeite(antwort("Öffne das Terminal. Tippe crontab ein.", "schritte", schritte=echt))
    assert aus.beitraege == ("Öffne das Terminal.",)


def test_einzelner_schritt_wird_gekuerzt(konf):
    lang = [{"nr": 1, "sprechtext": "Eins. Zwei. Drei. Vier. Fünf.", "anzeige": "- 1"},
            {"nr": 2, "sprechtext": "Rot ist gut. Blau ist gut. Grün ist gut. Gelb ist gut.", "anzeige": "- 2"}]
    m = Antwortmodus(konf)
    aus = m.verarbeite(antwort("Los. Eins.", "schritte", schritte=lang))
    assert aus.beitraege == ("Los. Eins. Zwei. Drei.",)
    assert m.weiter() == "Rot ist gut. Blau ist gut. Grün ist gut."


def test_task060_gekuerzter_schritt_wird_im_protokoll_vermerkt(konf):
    lang = [{"nr": 1, "sprechtext": "Eins. Zwei. Drei. Vier.", "anzeige": "- 1"},
            {"nr": 2, "sprechtext": "Rot. Blau.", "anzeige": "- 2"}]
    kurz = [{"nr": 1, "sprechtext": "Eins.", "anzeige": "- 1"}, {"nr": 2, "sprechtext": "Rot.", "anzeige": "- 2"}]
    assert Antwortmodus(konf).verarbeite(antwort("Los. Eins.", "schritte", schritte=lang)).gekuerzt
    assert not Antwortmodus(konf).verarbeite(antwort("Los. Eins.", "schritte", schritte=kurz)).gekuerzt
    spaeter = [kurz[0], {"nr": 2, "sprechtext": "Rot. Blau. Grün. Gelb.", "anzeige": "- 2"}]
    assert Antwortmodus(konf).verarbeite(antwort("Los. Eins.", "schritte", schritte=spaeter)).gekuerzt


def test_ohne_befehl_kein_weiterer_schritt(konf):
    m = Antwortmodus(konf)
    aus = m.verarbeite(antwort("Einleitung. Schritt 1: tu 1.", "schritte", schritte=FUENF))
    assert len(aus.beitraege) == 1
    # Es gibt keinen Zeitgeber und keine Warteschlange: ohne weiter() bleibt es bei Schritt 1.
    assert m.schritt == 1
    assert m.meldung()["schritt"] == 1


def test_zwischenfrage_im_schrittmodus_bleibt_beim_schritt(konf):
    m = Antwortmodus(konf)
    m.verarbeite(antwort("Einleitung. Schritt 1: tu 1.", "schritte", schritte=FUENF))
    m.weiter()
    aus = m.verarbeite(antwort("Ja, das geht auch mit sudo. Eins. Zwei. Drei."))
    assert aus.ansage is None and aus.beitraege == ("Ja, das geht auch mit sudo. Eins. Zwei.",)
    assert m.modus == "schritte" and m.schritt == 2
    assert m.weiter() == "Schritt 3: tu 3."


def test_fertig_beendet_schrittmodus_mit_ansage(konf):
    m = Antwortmodus(konf)
    m.verarbeite(antwort("Einleitung. Schritt 1: tu 1.", "schritte", schritte=FUENF))
    assert m.fertig() == konf.ansagen.kurz
    assert m.modus == "kurz" and m.schritt is None and m.weiter() is None
    assert m.fertig() is None


def test_weiter_ausserhalb_des_schrittmodus_ist_wirkungslos(konf):
    assert Antwortmodus(konf).weiter() is None


def test_vorgabe_schritte_ohne_schrittliste_spricht_kurz(konf):
    m = Antwortmodus(konf)
    m.zuruf("schritt_fuer_schritt")
    aus = m.verarbeite(antwort("Eins. Zwei. Drei. Vier."))
    assert aus.beitraege == ("Eins. Zwei. Drei.",) and m.modus == "schritte" and m.schritte_gesamt is None


# --- SWR-CORE-005: Gespräch ---------------------------------------------------------------------------------------


def test_sprechdauer_aus_woertern_und_rate():
    assert sprechdauer_s("eins zwei drei", 180) == pytest.approx(1.0)


def test_lange_sprechtexte_werden_an_satzgrenzen_geteilt(konf):
    satz = "Das ist ein Satz mit genau zehn Wörtern für den Test."
    text = " ".join([satz] * 20)  # 200 Wörter
    rate = konf.gespraech.woerter_je_minute
    teile_ = teile(text, konf.gespraech.sprechdauer_max_s, rate)
    assert len(teile_) > 1
    for t in teile_:
        assert sprechdauer_s(t, rate) <= konf.gespraech.sprechdauer_max_s
        assert t.endswith(".")  # Satzgrenze
    assert " ".join(teile_) == text


def test_einzelner_ueberlanger_satz_bleibt_ganz():
    lang = " ".join(["Wort"] * 200) + "."
    assert teile(lang + " Kurz.", 30, 150) == [lang, "Kurz."]


def test_gespraech_teilt_und_kehrt_nach_themenende_zu_kurz_zurueck(konf):
    m = Antwortmodus(konf)
    text = " ".join(["Das ist ein Satz mit genau zehn Wörtern für den Test."] * 20)
    aus = m.verarbeite(antwort(text, "gespraech", abgeschlossen=False))
    assert len(aus.beitraege) > 1 and m.modus == "gespraech"
    assert aus.ansage == konf.ansagen.gespraech and aus.ansage_danach is None
    aus = m.verarbeite(antwort("Gern. Dann sind wir fertig.", "gespraech", abgeschlossen=True))
    assert aus.ansage is None and aus.ansage_danach == konf.ansagen.kurz
    assert m.modus == "kurz"


# --- SWR-CORE-006: Moduswechsel, Zurufe, Statusleiste --------------------------------------------------------


@pytest.mark.parametrize("modus", ["schritte", "gespraech"])
def test_jeder_moduswechsel_des_modells_erzeugt_ansage(konf, modus):
    m = Antwortmodus(konf)
    schritte = FUENF if modus == "schritte" else None
    aus = m.verarbeite(antwort("Los geht es. Schritt 1: tu 1.", modus, schritte=schritte, abgeschlossen=False))
    assert aus.ansage == getattr(konf.ansagen, modus)
    assert m.modus == modus


def test_kein_wechsel_keine_ansage(konf):
    aus = Antwortmodus(konf).verarbeite(antwort("Hallo."))
    assert aus.ansage is None and aus.ansage_danach is None


def test_ansagen_kommen_aus_der_konfiguration(konf):
    assert {konf.ansagen.kurz, konf.ansagen.schritte, konf.ansagen.gespraech} and all(
        isinstance(getattr(konf.ansagen, m), str) and getattr(konf.ansagen, m) for m in MODI
    )


@pytest.mark.parametrize(("befehl", "ziel"), [("kuerzer", "kurz"), ("ausfuehrlicher", "gespraech"),
                                             ("schritt_fuer_schritt", "schritte")])
def test_zurufe_setzen_modus_fuer_naechste_antwort(konf, befehl, ziel):
    m = Antwortmodus(konf)
    if ziel == "kurz":
        m.zuruf("ausfuehrlicher")
    ansage = m.zuruf(befehl)
    assert ansage == getattr(konf.ansagen, ziel)
    assert m.modus == ziel and m.vorgabe == ziel
    # Das Modell wählt etwas anderes – die Vorgabe gilt für diese Antwort.
    anders = "kurz" if ziel != "kurz" else "gespraech"
    schritte = FUENF if ziel == "schritte" else None
    modell = antwort("Eins. Zwei. Drei. Vier.", anders if not schritte else "schritte", schritte=schritte,
                     abgeschlossen=False)
    aus = m.verarbeite(modell)
    assert aus.ansage is None  # schon beim Zuruf angesagt
    assert m.modus == ziel
    assert m.vorgabe is None  # nur für die nächste Antwort
    if ziel == "kurz":
        assert aus.beitraege == ("Eins. Zwei. Drei.",)


def test_zuruf_ohne_wechsel_ohne_ansage(konf):
    assert Antwortmodus(konf).zuruf("kuerzer") is None


def test_unbekannter_zuruf(konf):
    with pytest.raises(ValueError):
        Antwortmodus(konf).zuruf("lauter")


def test_zuruf_kuerzer_beendet_schrittmodus(konf):
    m = Antwortmodus(konf)
    m.verarbeite(antwort("Einleitung. Schritt 1: tu 1.", "schritte", schritte=FUENF))
    assert m.zuruf("kuerzer") == konf.ansagen.kurz
    assert m.schritt is None and m.weiter() is None


def test_drei_zurufe_stehen_in_der_befehlsliste():
    befehle = lade().befehle.befehle
    assert set(ZURUFE) <= set(befehle)
    assert "schritt für schritt" in befehle["schritt_fuer_schritt"].woerter


def test_statusleiste_zeigt_modus_ipc_nachricht(konf):
    m = Antwortmodus(konf)
    assert m.meldung() == {"typ": "modus", "modus": "kurz", "schritt": None, "schritte_gesamt": None}
    m.verarbeite(antwort("Einleitung. Schritt 1: tu 1.", "schritte", schritte=FUENF))
    meldung = {"v": 1, "id": 1, "zeit": "2026-12-17T10:00:00Z", **m.meldung()}
    assert pruefe_ipc(meldung, frozenset({"modus"})) is None
    assert meldung["modus"] == "schritte" and meldung["schritt"] == 1 and meldung["schritte_gesamt"] == 5


def test_konfiguration_antwort_hat_rate_und_ansagen():
    k = lade().antwort
    assert k.gespraech.sprechdauer_max_s == 30
    assert k.gespraech.woerter_je_minute > 0


# --- TASK-064: Langfassungs-Hinweis lokal angehängt (SPIKE-063 U3, TASK-060 F-06) -----------------


def _mit_anzeige(sprechtext: str, anzeige: str) -> dict:
    o = antwort(sprechtext)
    o["anzeige"] = anzeige
    return o


def test_task064_kurz_mit_langfassung_haengt_hinweis_an(konf):
    aus = Antwortmodus(konf).verarbeite(_mit_anzeige("Eins. Zwei.", "## Mehr\nDetails"))
    assert aus.beitraege == ("Eins. Zwei.", konf.ansagen.langfassung)


def test_task064_gekuerzt_mit_langfassung_endet_mit_hinweis(konf):
    aus = Antwortmodus(konf).verarbeite(_mit_anzeige("Eins. Zwei. Drei. Vier. Fünf.", "Details"))
    assert aus.gekuerzt
    assert aus.beitraege == ("Eins. Zwei. Drei.", konf.ansagen.langfassung)


def test_task064_ohne_langfassung_kein_hinweis(konf):
    aus = Antwortmodus(konf).verarbeite(antwort("Eins. Zwei."))
    assert aus.beitraege == ("Eins. Zwei.",)


def test_task064_hinweis_kommt_aus_der_konfiguration(konf):
    assert konf.ansagen.langfassung.strip()
