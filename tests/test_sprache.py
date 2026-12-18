"""Mehrsprachige Sprachausgabe: Spracherkennung des Textes und Stimmenwahl."""

from __future__ import annotations

import pytest

from jarvis.config import lade
from jarvis.voice.sprache import erkenne_sprache
from jarvis.voice.tts import MehrsprachigeSynthese, aus_konfiguration
from tests.fakes import FakeSenke, FakeSynthese


@pytest.mark.parametrize("text, sprache", [
    ("Ich fasse mich wieder kurz.", "de"),
    ("Das ist eine gute Frage, und ich helfe dir gern.", "de"),
    ("The weather is nice and you can go for a walk.", "en"),
    ("Hello, how are you today?", "en"),
    ("Bonjour, je suis là pour vous aider avec ça.", "fr"),
    ("C'est très bien, merci beaucoup.", "fr"),
    ("", "de"),
    ("42", "de"),
])
def test_erkenne_sprache(text, sprache):
    assert erkenne_sprache(text) == sprache


def _synthese(name: str) -> FakeSynthese:
    s = FakeSynthese(rate=1000)
    s.stimme = name
    return s


def test_stimme_je_sprache_wird_erst_bei_bedarf_geladen():
    geladen: list[str] = []

    def laden(sprache):
        geladen.append(sprache)
        return _synthese(f"stimme-{sprache}")

    m = MehrsprachigeSynthese(_synthese("standard"), laden, ["en", "fr"])
    assert m.fuer("Das ist ein Satz mit dem Wort das.").stimme == "standard" and geladen == []
    assert m.fuer("Hello, how are you today?").stimme == "stimme-en"
    assert m.fuer("Hello again, and thanks.").stimme == "stimme-en" and geladen == ["en"]  # nur einmal geladen
    assert m.fuer("Bonjour, je suis là pour vous.").stimme == "stimme-fr"


def test_fehlende_stimme_faellt_auf_die_standardstimme_zurueck():
    def laden(_sprache):
        raise FileNotFoundError("fehlt")

    m = MehrsprachigeSynthese(_synthese("standard"), laden, ["en"])
    assert m.fuer("Hello, how are you today?").stimme == "standard"
    assert m.fuer("Hello again, thanks.").stimme == "standard"  # kein zweiter Ladeversuch


def test_aus_konfiguration_nimmt_weitere_stimmen_aus_der_konfiguration():
    konf = lade()
    assert dict(konf.audio.stimmen) == {"en": "en_US-ryan-medium", "fr": "fr_FR-siwis-medium"}
    erzeugt: list[str] = []

    def fabrik(stimme, _verzeichnis):
        erzeugt.append(stimme)
        return _synthese(stimme)

    sprecher = aus_konfiguration(konf, synthese_fabrik=fabrik, senke=FakeSenke())
    assert erzeugt == ["de_DE-thorsten-medium"]  # die anderen erst beim ersten Gebrauch
    sprecher.sprich("Hello, how are you today?")
    assert erzeugt[-1] == "en_US-ryan-medium"
