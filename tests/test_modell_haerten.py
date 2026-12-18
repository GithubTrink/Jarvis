"""TASK-055: Modell-Gateway härten (Parser-Grenzen, Schema im Paket, Überlastung im Strom, Abmeldung)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from jarvis.model import anthropic_adapter as modul
from jarvis.model import antwort as antwort_modul
from jarvis.model.anthropic_adapter import AdapterFehler, AnthropicAdapter
from jarvis.model.antwort import Antwort, Sprechtext, Ungueltig
from jarvis.model.port import Abbruchsignal, Abgebrochen, Fehler, TextTeil
from tests.test_modell_anthropic_adapter import STANDARD, FalscherClient, FalscherStrom, _anfrage
from tests.test_modell_antwort import META, _parse, _sprech, _strom

WURZEL = Path(__file__).resolve().parents[1]


def _mit_meta(meta_text: str) -> str:
    return f"<sprechtext>Ja.</sprechtext><anzeige></anzeige><meta>{meta_text}</meta>"


# ── M-1, N-1: meta ───────────────────────────────────────────────────────────────────────


def test_meta_mit_20000_verschachtelten_klammern_ist_ungueltig():
    _, ergebnis = _parse([_mit_meta("[" * 20_000)])
    assert isinstance(ergebnis, Ungueltig)
    assert "meta" in ergebnis.grund
    assert ergebnis.sprechtext == "Ja."


def test_tief_verschachteltes_meta_unter_der_laengengrenze_ist_ungueltig_ohne_ausnahme():
    _, ergebnis = _parse([_mit_meta("[" * 5_000 + "]" * 5_000)])
    assert isinstance(ergebnis, Ungueltig)
    assert "meta" in ergebnis.grund


def _schritte_meta(auffuellen: int = 0) -> str:
    schritt = {"nr": 1, "sprechtext": "s" * 600, "anzeige": "a" * 4000}
    meta = {**META, "modus": "schritte", "schritte": [{**schritt, "nr": i + 1} for i in range(50)]}
    return json.dumps(meta) + " " * auffuellen


def test_meta_im_modus_schritte_mit_maximalen_schritten_ist_gueltig():
    text = _schritte_meta()
    assert len(text) > 230_000
    _, ergebnis = _parse([_mit_meta(text)])
    assert isinstance(ergebnis, Antwort), getattr(ergebnis, "grund", "")


def test_meta_genau_an_der_laengengrenze_gueltig_knapp_darueber_ungueltig():
    grenze = antwort_modul.MAX_META
    basis = len(_schritte_meta())
    _, genau = _parse([_mit_meta(_schritte_meta(grenze - basis))])
    assert isinstance(genau, Antwort)
    _, darueber = _parse([_mit_meta(_schritte_meta(grenze - basis + 1))])
    assert isinstance(darueber, Ungueltig)
    assert "meta" in darueber.grund


@pytest.mark.parametrize("konstante", ["NaN", "Infinity", "-Infinity"])
def test_sicherheit_nan_und_infinity_werden_abgewiesen(konstante):
    meta_text = json.dumps(META).replace('"sicherheit": 0.9', f'"sicherheit": {konstante}')
    assert konstante in meta_text
    _, ergebnis = _parse([_mit_meta(meta_text)])
    assert isinstance(ergebnis, Ungueltig)
    assert "meta" in ergebnis.grund


# ── F-01: Schema im Paket ────────────────────────────────────────────────────────────────


def test_schema_kopie_im_paket_gleich_docs():
    kopie = WURZEL / "src/jarvis/model/modell-antwort.schema.json"
    docs = WURZEL / "docs/schemas/modell-antwort.schema.json"
    assert json.loads(kopie.read_text(encoding="utf-8")) == json.loads(docs.read_text(encoding="utf-8"))
    assert antwort_modul.schema() == json.loads(docs.read_text(encoding="utf-8"))


def test_schema_wird_auch_ohne_projektordner_neben_dem_paket_geladen(tmp_path):
    ziel = tmp_path / "site" / "jarvis"
    shutil.copytree(WURZEL / "src" / "jarvis", ziel, ignore=shutil.ignore_patterns("__pycache__"))
    code = "from jarvis.model.antwort import schema; assert schema()['$id'] == 'jarvis/modell-antwort/v1'"
    lauf = subprocess.run(
        [sys.executable, "-c", code],
        cwd=tmp_path,
        env={"PYTHONPATH": str(tmp_path / "site"), "PATH": "/usr/bin"},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert lauf.returncode == 0, lauf.stderr


def test_pyproject_liefert_schema_als_package_data():
    text = (WURZEL / "pyproject.toml").read_text(encoding="utf-8")
    assert '"jarvis.model" = ["*.schema.json"]' in text


# ── F-02: Überlastung im Strom ───────────────────────────────────────────────────────────


def _status_fehler(body) -> Exception:
    cls = modul.anthropic.APIStatusError
    exc = cls.__new__(cls)
    Exception.__init__(exc, "overloaded sk-geheim")
    exc.body = body
    return exc


def test_overloaded_error_im_strom_ist_ueberlastet():
    fehler = _status_fehler({"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}})
    strom = FalscherStrom(STANDARD, fehler_nach=(3, fehler))
    ereignisse = list(AnthropicAdapter(FalscherClient(strom)).sende(_anfrage(), Abbruchsignal()))
    assert ereignisse == [TextTeil("<sprechtext>Hallo"), Fehler("ueberlastet", "APIStatusError")]


@pytest.mark.parametrize(
    "body", [None, "text", [], {"error": "x"}, {"error": {"type": 5}}, {"error": {"type": "api_error"}}]
)
def test_fremder_oder_kaputter_fehlerkoerper_bleibt_ungueltig(body):
    strom = FalscherStrom(STANDARD, fehler_nach=(1, _status_fehler(body)))
    ereignisse = list(AnthropicAdapter(FalscherClient(strom)).sende(_anfrage(), Abbruchsignal()))
    assert ereignisse[-1] == Fehler("ungueltig", "APIStatusError")


# ── N-2: 4000 Zeichen beim Streamen ──────────────────────────────────────────────────────


def test_sprechtext_ueber_4000_zeichen_wird_beim_streamen_abgeschnitten():
    rest = "</sprechtext><anzeige></anzeige><meta>" + json.dumps(META) + "</meta>"
    stuecke = ["<sprechtext>", *["a" * 1000] * 6, rest]
    ereignisse, ergebnis = _parse(stuecke)
    assert len(_sprech(ereignisse)) == 4000
    assert isinstance(ergebnis, Antwort)
    assert len(ergebnis.objekt["sprechtext"]) == 4000


def test_abschneiden_gilt_auch_innerhalb_eines_stuecks():
    ereignisse, ergebnis = _parse([_strom(sprech="b" * 4500)])
    assert [len(e.text) for e in ereignisse if isinstance(e, Sprechtext)] == [4000]
    assert isinstance(ergebnis, Antwort)


# ── N-3: Verwerfen linear ────────────────────────────────────────────────────────────────


def test_viele_kleiner_als_zeichen_ausserhalb_der_abschnitte_sind_schnell():
    start = time.monotonic()
    _, ergebnis = _parse(["<" * 200_000])
    assert time.monotonic() - start < 2.0
    assert isinstance(ergebnis, Ungueltig)
    assert ergebnis.verworfen == "<" * 200_000


# ── N-4: Rückrufe abmelden ───────────────────────────────────────────────────────────────


def test_abmelden_entfernt_rueckruf():
    abbruch = Abbruchsignal()
    gerufen = []
    rueckruf = lambda: gerufen.append(1)  # noqa: E731
    abbruch.bei_abbruch(rueckruf)
    abbruch.abmelden(rueckruf)
    abbruch.abmelden(rueckruf)  # doppeltes Abmelden ist harmlos
    abbruch.abbrechen()
    assert gerufen == []


def test_adapter_meldet_den_rueckruf_nach_dem_strom_ab():
    abbruch = Abbruchsignal()
    strom = FalscherStrom(STANDARD)
    list(AnthropicAdapter(FalscherClient(strom)).sende(_anfrage(), abbruch))
    geschlossen = strom.geschlossen
    abbruch.abbrechen()
    assert strom.geschlossen == geschlossen


# ── N-6: fremde Ausnahmen geschwärzt ─────────────────────────────────────────────────────


def test_fremde_ausnahme_wird_ohne_text_und_ursache_weitergegeben():
    strom = FalscherStrom(STANDARD, fehler_nach=(1, RuntimeError("Programmfehler sk-geheim")))
    with pytest.raises(AdapterFehler) as info:
        list(AnthropicAdapter(FalscherClient(strom)).sende(_anfrage(), Abbruchsignal()))
    assert "sk-geheim" not in str(info.value)
    assert "RuntimeError" in str(info.value)
    assert info.value.__cause__ is None
    assert info.value.__suppress_context__


def test_fremde_ausnahme_beim_aufruf_wird_ebenfalls_geschwaerzt():
    client = FalscherClient(fehler=ValueError("Anfrage mit sk-geheim"))
    with pytest.raises(AdapterFehler) as info:
        list(AnthropicAdapter(client).sende(_anfrage(), Abbruchsignal()))
    assert "sk-geheim" not in str(info.value)
    assert info.value.__cause__ is None


# ── F-04: Abbruch zwischen zwei Strom-Ereignissen ────────────────────────────────────────


def test_abbruch_zwischen_zwei_strom_ereignissen_liefert_kein_weiteres_ereignis():
    abbruch = Abbruchsignal()
    strom = FalscherStrom(STANDARD)
    erhalten = []
    for e in AnthropicAdapter(FalscherClient(strom)).sende(_anfrage(), abbruch):
        erhalten.append(e)
        if e == TextTeil("<sprechtext>Hallo"):
            abbruch.abbrechen()
    assert TextTeil(".</sprechtext>") not in erhalten
    assert isinstance(erhalten[-1], Abgebrochen)
    assert strom.geschlossen >= 1
