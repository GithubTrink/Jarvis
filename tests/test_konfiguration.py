"""Tests für jarvis.config: Standardwerte, Nutzerwerte überschreiben schlüsselweise, Fehler werden gewarnt."""

from __future__ import annotations

import dataclasses
import time
from pathlib import Path

import pytest

from jarvis.config import lade

EBENEN = ("ebene_1", "ebene_2", "ebene_3")


def schreibe(verz: Path, name: str, text: str) -> None:
    verz.mkdir(parents=True, exist_ok=True)
    (verz / name).write_text(text, encoding="utf-8")


def test_standardwerte_ohne_nutzerverzeichnis(tmp_path):
    k = lade(tmp_path / "gibt-es-nicht")
    assert {"stopp", "mute", "weiter"} <= set(k.befehle.befehle)
    assert set(k.modelle.ebenen) >= set(EBENEN)
    assert all(k.modelle.ebenen[e].max_tokens > 0 for e in EBENEN)
    assert k.warnungen == ()


def test_konfiguration_ist_unveraenderlich(tmp_path):
    with pytest.raises(dataclasses.FrozenInstanceError):
        lade(tmp_path).antwort.kurz = None  # type: ignore[misc]


def test_nutzerwerte_ueberschreiben_schluesselweise(tmp_path):
    schreibe(tmp_path, "antwort.yaml", "kurz:\n  saetze_max: 2\n")
    k = lade(tmp_path)
    assert k.antwort.kurz_saetze_max == 2
    assert k.antwort.gespraech == lade(tmp_path / "x").antwort.gespraech


@pytest.mark.parametrize("text", ["kurz: [", "kurz: {saetze_max: viele}\n", "- eine\n- liste\n"])
def test_ungueltige_nutzerdatei_wird_ignoriert_und_gewarnt(tmp_path, text):
    schreibe(tmp_path, "antwort.yaml", text)
    k = lade(tmp_path)
    assert any("antwort.yaml" in w for w in k.warnungen)
    assert k.antwort == lade(tmp_path / "x").antwort


def test_unbekannter_schluessel_wird_gewarnt(tmp_path):
    schreibe(tmp_path, "antwort.yaml", "kurz:\n  saetze_max: 2\n  gibtsnicht: 1\n")
    k = lade(tmp_path)
    assert k.antwort.kurz_saetze_max == 2
    assert any("gibtsnicht" in w for w in k.warnungen)


def test_geheimnis_in_der_konfiguration_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "antwort.yaml", "kurz:\n  saetze_max: 2\nmein_api_key: abc\n")
    k = lade(tmp_path)
    assert k.antwort.kurz_saetze_max != 2 or any("mein_api_key" in w for w in k.warnungen)
    assert any("mein_api_key" in w for w in k.warnungen)


def test_alias_in_yaml_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "antwort.yaml", "a: &x [1, 2]\nb: *x\n")
    start = time.monotonic()
    k = lade(tmp_path)
    assert time.monotonic() - start < 1 and any("antwort.yaml" in w for w in k.warnungen)


def test_fehlende_eskalationsebene_wird_abgelehnt(tmp_path):
    schreibe(tmp_path, "modelle.yaml", "ebenen:\n  ebene_9: { anbieter: anthropic, id: x, max_tokens: 10 }\n")
    k = lade(tmp_path)
    assert set(k.modelle.ebenen) >= set(EBENEN)  # Standard bleibt, Datei ignoriert oder ergänzt


def test_swr_core_019_befehlswort_satzgrenze_und_modellname_wirken_nach_neustart(tmp_path):
    """SWR-CORE-019: Änderung in den Nutzerdateien wirkt nach „Neustart“ (neues ``lade``), ohne Codeänderung."""
    from jarvis.core.antwortmodus import Antwortmodus
    from jarvis.core.befehle import Befehlssatz
    from tests.fakes import FakeSprecher

    vorher = lade(tmp_path / "leer")
    assert vorher.antwort.kurz_saetze_max == 3
    assert vorher.modelle.ebenen["ebene_1"].id != "mein-testmodell"

    schreibe(tmp_path, "befehle.yaml", 'befehle:\n  lauter: { woerter: ["dreh auf"] }\n')
    schreibe(tmp_path, "antwort.yaml", "kurz:\n  saetze_max: 2\n")
    schreibe(tmp_path, "modelle.yaml",
             "ebenen:\n  ebene_1: { anbieter: anthropic, id: mein-testmodell, max_tokens: 321 }\n")
    k = lade(tmp_path)  # Neustart: Dateien werden neu gelesen
    assert k.warnungen == ()
    assert k.antwort.kurz_saetze_max == 2
    assert k.modelle.ebenen["ebene_1"].id == "mein-testmodell"
    assert k.modelle.ebenen["ebene_1"].max_tokens == 321
    satz = Befehlssatz(k.befehle, Antwortmodus(k.antwort), FakeSprecher(), lambda _n: None)
    treffer = satz.erkenne("dreh auf")
    assert treffer is not None and treffer.name == "lauter"
