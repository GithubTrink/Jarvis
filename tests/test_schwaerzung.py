"""Schwärzung des API-Schlüssels in Text, Daten und Protokoll."""

from __future__ import annotations

import io
import logging

import pytest

from jarvis.sec.schwaerzung import MARKE, ProtokollFilter, Schwaerzer

KEY = "sk-ant" + "-test-" + "X" * 40


@pytest.fixture
def schwaerzer():
    s = Schwaerzer()
    s.registriere(KEY)
    return s


def test_schluessel_mehrfach_im_text(schwaerzer):
    assert schwaerzer.schwaerze(f"vor {KEY} und {KEY};nach") == f"vor {MARKE} und {MARKE};nach"


def test_unregistrierter_anthropic_schluessel_wird_erkannt():
    fremd = "sk-ant" + "-api03-" + "abcDEF123456_-xyz"
    assert Schwaerzer().schwaerze(f"Schlüssel {fremd}!") == f"Schlüssel {MARKE}!"


def test_registrierter_beliebiger_wert_und_kurzer_wert():
    s = Schwaerzer()
    s.registriere("geheim-12345")
    s.registriere("kurz")
    assert s.schwaerze("geheim-12345 und kurz") == f"{MARKE} und kurz"


def test_text_ohne_schluessel_bleibt_identisch(schwaerzer):
    assert schwaerzer.schwaerze("Wie hoch ist die Zugspitze?") == "Wie hoch ist die Zugspitze?"


def test_daten_verschachtelt(schwaerzer):
    daten = {"a": [KEY, {"b": (KEY, 3)}], KEY: None}
    ergebnis = schwaerzer.schwaerze_daten(daten)
    assert KEY not in repr(ergebnis) and ergebnis["a"][1]["b"][1] == 3


def test_filter_schwaerzt_nachricht_und_argumente(schwaerzer):
    strom = io.StringIO()
    handler = logging.StreamHandler(strom)
    handler.addFilter(ProtokollFilter(schwaerzer))
    logger = logging.getLogger("test.schwaerzung")
    logger.addHandler(handler)
    logger.propagate = False
    try:
        logger.error("Schlüssel %s", KEY)
        logger.error("Text %s", KEY)
    finally:
        logger.removeHandler(handler)
    assert KEY not in strom.getvalue() and MARKE in strom.getvalue()
