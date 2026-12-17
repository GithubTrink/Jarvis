"""TASK-018: Fake-Adapter mit Drehbuch (Verzögerung, Antwort, Fehler, Tokens, Aufrufzähler)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from jarvis.core.uhr import SimulierteUhr
from jarvis.model.fake import Antwort, FakeModell, FehlerAntwort
from jarvis.model.port import (
    Abbruchsignal,
    Abgebrochen,
    Fehler,
    Fertig,
    ModellAnfrage,
    Nachricht,
    Nutzung,
    Prompt,
    TextTeil,
)


def _anfrage(text: str = "Hallo") -> ModellAnfrage:
    return ModellAnfrage("modell-x", 100, Prompt(fest="S", nachrichten=(Nachricht("user", text),)))


def test_antwort_in_stuecken_mit_tokens():
    fake = FakeModell([Antwort(["a", "b"], eingabe_tokens=7, ausgabe_tokens=3, cache_lesen=5, cache_schreiben=2)])
    ereignisse = list(fake.sende(_anfrage(), Abbruchsignal()))
    assert ereignisse == [
        TextTeil("a"),
        TextTeil("b"),
        Fertig(Nutzung(eingabe=7, ausgabe=3, cache_lesen=5, cache_schreiben=2), "end_turn"),
    ]


def test_text_als_ganzes_ist_ein_stueck():
    assert list(FakeModell([Antwort("ganz")]).sende(_anfrage(), Abbruchsignal()))[0] == TextTeil("ganz")


def test_aufrufzaehler_und_aufgezeichnete_anfragen():
    fake = FakeModell([Antwort("1"), Antwort("2")])
    list(fake.sende(_anfrage("erste"), Abbruchsignal()))
    list(fake.sende(_anfrage("zweite"), Abbruchsignal()))
    assert fake.aufrufe == 2
    assert [a.prompt.nachrichten[0].text for a in fake.anfragen] == ["erste", "zweite"]


def test_drehbuch_nachtraeglich_ergaenzen():
    fake = FakeModell()
    fake.fuege_hinzu(Antwort("spaeter"))
    assert list(fake.sende(_anfrage(), Abbruchsignal()))[0] == TextTeil("spaeter")


def test_drehbuch_erschoepft_meldet_fehler():
    fake = FakeModell()
    ereignisse = list(fake.sende(_anfrage(), Abbruchsignal()))
    assert len(ereignisse) == 1
    assert isinstance(ereignisse[0], Fehler)
    assert ereignisse[0].art == "ungueltig"
    assert fake.aufrufe == 1


@pytest.mark.parametrize("art", ["offline", "zeitlimit", "ueberlastet", "auth", "ungueltig"])
def test_skriptbare_fehlerarten(art):
    ereignisse = list(FakeModell([FehlerAntwort(art)]).sende(_anfrage(), Abbruchsignal()))
    assert ereignisse == [Fehler(art, "")]


def test_fehler_nach_teiltext():
    fake = FakeModell([FehlerAntwort("offline", text_vorher=["Teil"])])
    assert list(fake.sende(_anfrage(), Abbruchsignal())) == [TextTeil("Teil"), Fehler("offline", "")]


def test_verzoegerungen_ueber_die_uhr():
    uhr = SimulierteUhr(datetime(2026, 12, 17, 12, 0, tzinfo=UTC))
    fake = FakeModell([Antwort(["a", "b", "c"], verzoegerung_s=0.8, stueck_verzoegerung_s=0.1)], uhr=uhr)
    zeiten = []
    for e in fake.sende(_anfrage(), Abbruchsignal()):
        zeiten.append(((uhr.jetzt() - datetime(2026, 12, 17, 12, 0, tzinfo=UTC)).total_seconds(), type(e).__name__))
    assert zeiten[0] == (pytest.approx(0.8), "TextTeil")
    assert zeiten[2] == (pytest.approx(1.0), "TextTeil")


def test_echte_verzoegerung_ohne_uhr():
    fake = FakeModell([Antwort("x", verzoegerung_s=0.001)])
    assert list(fake.sende(_anfrage(), Abbruchsignal()))[0] == TextTeil("x")


def test_abbruch_waehrend_der_verzoegerung():
    abbruch = Abbruchsignal()
    abbruch.abbrechen()
    ereignisse = list(FakeModell([Antwort("nie", eingabe_tokens=4)]).sende(_anfrage(), abbruch))
    assert ereignisse == [Abgebrochen(Nutzung(eingabe=4))]
