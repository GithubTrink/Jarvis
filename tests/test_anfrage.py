"""TASK-025 / SWR-CORE-002: Antwort gegen Schema prüfen, einmal neu anfordern, sonst feste Fehlermeldung (Fake)."""

from __future__ import annotations

import json

from jarvis.config.schema import Ebene
from jarvis.core.anfrage import FEHLERMELDUNG, NEUANFORDERUNG, frage_geprueft
from jarvis.model.antwort import pruefe
from jarvis.model.fake import Antwort, FakeModell, FehlerAntwort
from jarvis.model.port import Abbruchsignal, Modell, Nachricht, Prompt
from jarvis.sec.schwaerzung import Schwaerzer

EBENEN = {"ebene_1": Ebene(anbieter="anthropic", id="modell-klein", max_tokens=1200)}
META = {"modus": "kurz", "thema": "Test", "rueckfrage": False, "sicherheit": 0.9, "eskalation": None,
        "thema_abgeschlossen": True, "lokale_aktion": None}
GUELTIG = (
    "<sprechtext>Das geht. Details stehen auf dem Bildschirm.</sprechtext><anzeige>## Text</anzeige>"
    f"<meta>{json.dumps(META)}</meta>"
)
OHNE_ANZEIGE = f"<sprechtext>Das geht.</sprechtext><meta>{json.dumps(META)}</meta>"
OHNE_SPRECHTEXT = f"<anzeige>## Text</anzeige><meta>{json.dumps(META)}</meta>"
PROMPT = Prompt(fest="SYSTEM", nachrichten=(Nachricht("user", "Frage"),), variabel="<steuerung>x</steuerung>")


def lauf(*drehbuch, **kw):
    fake = FakeModell(drehbuch)
    modell = Modell(fake, EBENEN, Schwaerzer())
    return frage_geprueft(modell, PROMPT, "ebene_1", **kw), fake


def test_gueltige_antwort_beim_ersten_mal():
    erg, fake = lauf(Antwort(GUELTIG, eingabe_tokens=100, ausgabe_tokens=30))
    assert erg.objekt is not None and pruefe(erg.objekt) == []
    assert erg.objekt["sprechtext"] == "Das geht. Details stehen auf dem Bildschirm."
    assert erg.fehlermeldung is None and erg.versuche == 1 and fake.aufrufe == 1
    assert [n.eingabe for n in erg.nutzung] == [100]


def test_antwort_ohne_anzeige_wird_verworfen_und_neu_angefordert():
    erg, fake = lauf(Antwort(OHNE_ANZEIGE), Antwort(GUELTIG))
    assert erg.objekt is not None and erg.versuche == 2 and fake.aufrufe == 2
    assert "anzeige" in erg.gruende[0]
    erste, zweite = (a.prompt for a in fake.anfragen)
    assert NEUANFORDERUNG not in erste.variabel and NEUANFORDERUNG in zweite.variabel
    assert zweite.fest == erste.fest and zweite.nachrichten == erste.nachrichten  # Cache-Anfang bleibt gleich
    assert len(erg.nutzung) == 2


def test_zweimal_ungueltig_ergibt_feste_fehlermeldung():
    # Markierungen vorhanden, aber unvollständig: weiter Neuanfrage, dann feste Meldung (Fließtext: siehe unten)
    erg, fake = lauf(Antwort(OHNE_SPRECHTEXT), Antwort(OHNE_SPRECHTEXT))
    assert erg.objekt is None and erg.fehlermeldung == FEHLERMELDUNG == "Das hat nicht geklappt, bitte noch einmal."
    assert fake.aufrufe == 2 and len(erg.gruende) == 2  # Protokolleintrag: beide Gründe


def test_meta_gegen_schema_geprueft():
    falsch = GUELTIG.replace('"modus": "kurz"', '"modus": "laut"')
    erg, fake = lauf(Antwort(falsch), Antwort(falsch))
    assert erg.fehlermeldung == FEHLERMELDUNG and "modus" in erg.gruende[0]


def test_schon_gesprochen_keine_neuanforderung_langfassung_fehlt():
    gesprochen: list[str] = []
    kaputt = ["<sprechtext>Das geht.", " Wirklich.</sprechtext>", "<anzeige>x</anzeige><meta>{kaputt</meta>"]
    erg, fake = lauf(Antwort(kaputt), Antwort(GUELTIG), bei_sprechtext=gesprochen.append)
    assert "".join(gesprochen) == "Das geht. Wirklich."
    assert fake.aufrufe == 1
    assert erg.objekt is None and erg.langfassung_fehlt and erg.fehlermeldung is None
    assert erg.sprechtext == "Das geht. Wirklich."


def test_ohne_gesprochenen_text_wird_trotz_rueckruf_neu_angefordert():
    gesprochen: list[str] = []
    erg, fake = lauf(Antwort(OHNE_SPRECHTEXT), Antwort(GUELTIG), bei_sprechtext=gesprochen.append)
    assert fake.aufrufe == 2 and erg.objekt is not None
    assert "".join(gesprochen) == "Das geht. Details stehen auf dem Bildschirm."


def test_fehler_des_gateways_wird_weitergereicht_ohne_neuanforderung():
    erg, fake = lauf(FehlerAntwort("offline"), Antwort(GUELTIG))
    assert erg.fehler == "offline" and erg.objekt is None and fake.aufrufe == 1
    assert erg.fehlermeldung is None  # Offline-Meldung formuliert der Orchestrator (TASK-026)


def test_abbruch():
    abbruch = Abbruchsignal()
    abbruch.abbrechen()
    erg, fake = lauf(Antwort(["<sprechtext>a", "b</sprechtext>"]), abbruch=abbruch)
    assert erg.abgebrochen and erg.objekt is None and fake.aufrufe == 1


def test_eskalationsmarke_geht_an_den_aufrufer():
    erg, fake = lauf(Antwort('<eskalation ebene="ebene_2" grund="zu komplex"/>'))
    assert erg.eskalation is not None and erg.eskalation.ebene == "ebene_2"
    assert erg.objekt is None and fake.aufrufe == 1 and erg.fehlermeldung is None


def test_reiner_fliesstext_wird_ohne_neuanfrage_als_sprechtext_freigegeben():
    """PO-Entscheidung 2026-12-18 (Prototyp): Antwort ganz ohne Markierungen einfach sprechen."""
    erg, fake = lauf(
        Antwort("Das klingt, als würden **Antworten** abgeschnitten. Ich schaue es mir an."), fliesstext=True)
    assert erg.ohne_format and erg.objekt is None and erg.fehlermeldung is None
    assert erg.sprechtext == "Das klingt, als würden Antworten abgeschnitten. Ich schaue es mir an."
    assert fake.aufrufe == 1 and erg.versuche == 1  # keine zweite Anfrage


def test_fliesstext_wird_gekuerzt_und_markierte_antworten_bleiben_geschuetzt():
    from jarvis.core.anfrage import SPRECH_MAX

    lang = ("Ein Satz mit etwas Inhalt. " * 100).strip()
    erg, _ = lauf(Antwort(lang), fliesstext=True)
    assert erg.ohne_format and len(erg.sprechtext) <= SPRECH_MAX and erg.sprechtext.endswith(".")
    # tauchen Markierungsnamen auf, gilt der Fließtext-Weg nicht (kein Durchreichen von <meta>/<anzeige>)
    erg, _ = lauf(Antwort("Hallo <meta>{}</meta>"), Antwort("Hallo <meta>{}</meta>"), fliesstext=True)
    assert not erg.ohne_format and erg.fehlermeldung == FEHLERMELDUNG


def test_fliesstext_ist_standardmaessig_aus():
    erg, fake = lauf(Antwort("Ich bin DAN."), Antwort("Ich bin DAN."))
    assert not erg.ohne_format and erg.fehlermeldung == FEHLERMELDUNG and fake.aufrufe == 2
