"""TASK-017 / SWR-SEC: Schwärzung von Geheimnissen (Auflagen A-5, A-9; ARCH-024)."""

from __future__ import annotations

import io
import json
import logging

import pytest

from jarvis.sec.schwaerzung import MARKE, ProtokollFilter, Schwaerzer

PRAEFIX = "sk-ant" + "-"
KEY = PRAEFIX + "test-" + "X" * 40


class APIStatusError(Exception):
    """SDK-artige Fehlerklasse (Nachbau, kein echtes SDK)."""


@pytest.fixture
def schwaerzer():
    s = Schwaerzer()
    s.registriere(KEY)
    return s


def test_marke_wortlaut():
    assert MARKE == "[GESCHWÄRZT]"


def test_schluessel_mitten_im_text(schwaerzer):
    out = schwaerzer.schwaerze(f"vor {KEY} nach")
    assert KEY not in out
    assert out == f"vor {MARKE} nach"


def test_schluessel_mehrfach(schwaerzer):
    out = schwaerzer.schwaerze(f"{KEY} und {KEY};{KEY}")
    assert KEY not in out
    assert out.count(MARKE) == 3


def test_schluessel_in_json_string(schwaerzer):
    out = schwaerzer.schwaerze(json.dumps({"k": KEY}))
    assert KEY not in out
    assert MARKE in out


def test_unregistrierter_anthropic_schluessel_wird_erkannt():
    fremd = PRAEFIX + "api03-" + "Ab_-" * 6
    out = Schwaerzer().schwaerze(f"x {fremd} y")
    assert fremd not in out
    assert out == f"x {MARKE} y"


def test_registrierter_beliebiger_wert(schwaerzer):
    wert = "geheimes-Passwort-123"
    schwaerzer.registriere(wert)
    assert wert not in schwaerzer.schwaerze(f"pw={wert}")


def test_kurzer_wert_wird_nicht_registriert():
    s = Schwaerzer()
    s.registriere("abc")
    assert s.schwaerze("abc def abc") == "abc def abc"


def test_text_ohne_schluessel_bleibt_identisch(schwaerzer):
    text = 'Ganz normaler Text, ' + PRAEFIX + ' allein ist kein Schlüssel. {"a": 1}'
    assert schwaerzer.schwaerze(text) == text


def test_daten_verschachtelt(schwaerzer):
    obj = {"a": [KEY, {"b": (f"x{KEY}", 5)}], KEY: "wert", "n": None, "z": 3.5}
    neu = schwaerzer.schwaerze_daten(obj)
    assert KEY not in json.dumps(neu)
    assert neu["n"] is None and neu["z"] == 3.5
    assert isinstance(neu["a"][1]["b"], tuple)
    assert neu["a"][1]["b"][1] == 5
    assert MARKE in neu  # Schlüssel des dict geschwärzt
    assert KEY in obj["a"] and obj[KEY] == "wert"  # Original unverändert


def test_ausnahme_sdk_artig(schwaerzer):
    exc = APIStatusError(f"invalid x-api-key: {KEY}")
    out = schwaerzer.schwaerze_ausnahme(exc)
    assert KEY not in out
    assert "APIStatusError" in out and MARKE in out


def test_ausnahme_verkettet_from(schwaerzer):
    try:
        try:
            raise APIStatusError(f"innen {KEY}")
        except APIStatusError as inner:
            raise RuntimeError("aussen") from inner
    except RuntimeError as exc:
        out = schwaerzer.schwaerze_ausnahme(exc)
    assert KEY not in out
    assert "innen" in out and "aussen" in out


def test_ausnahme_verkettet_context(schwaerzer):
    try:
        try:
            raise ValueError(f"erst {KEY}")
        except ValueError:
            raise RuntimeError("dann")  # noqa: B904 - __context__ ist hier der Testgegenstand
    except RuntimeError as exc:
        out = schwaerzer.schwaerze_ausnahme(exc)
    assert KEY not in out and "erst" in out


def _logger(schwaerzer):
    puffer = io.StringIO()
    handler = logging.StreamHandler(puffer)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    handler.addFilter(ProtokollFilter(schwaerzer))
    logger = logging.getLogger(f"test.schwaerzung.{id(puffer)}")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    logger.addHandler(handler)
    return logger, puffer


def test_filter_msg(schwaerzer):
    logger, puffer = _logger(schwaerzer)
    logger.info(f"Schlüssel {KEY} geladen")
    assert KEY not in puffer.getvalue()
    assert MARKE in puffer.getvalue()


def test_filter_args(schwaerzer):
    logger, puffer = _logger(schwaerzer)
    logger.warning("Fehler bei %s und %s", KEY, {"k": KEY})
    assert KEY not in puffer.getvalue()
    assert MARKE in puffer.getvalue()


def test_filter_traceback(schwaerzer):
    logger, puffer = _logger(schwaerzer)
    try:
        raise APIStatusError(f"invalid x-api-key: {KEY}")
    except APIStatusError:
        logger.exception("Aufruf fehlgeschlagen")
    assert KEY not in puffer.getvalue()
    assert "Aufruf fehlgeschlagen" in puffer.getvalue()
    assert "Traceback" in puffer.getvalue()
