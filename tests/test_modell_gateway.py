"""TASK-018 / SWR-CORE-014, SWR-CORE-020 (A-9): Port des Modell-Gateways, Ebenen, Schwärzung, statische SDK-Prüfung."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from jarvis.config import lade
from jarvis.config.schema import Ebene
from jarvis.model.fake import Antwort, FakeModell, FehlerAntwort
from jarvis.model.port import (
    Abbruchsignal,
    Abgebrochen,
    Fehler,
    Fertig,
    Modell,
    Nachricht,
    Prompt,
    TextTeil,
)
from jarvis.sec.geheimnisse import UmgebungsQuelle
from jarvis.sec.schwaerzung import MARKE, Schwaerzer

WURZEL = Path(__file__).resolve().parents[1]
ADAPTER = WURZEL / "src" / "jarvis" / "model" / "anthropic_adapter.py"
SDK = "anthropic"

# Testschlüssel zur Laufzeit zusammengesetzt (nie als Literal, sonst schlägt der Secret-Scan an).
PRAEFIX = "sk-ant" + "-"
KEY = PRAEFIX + "test-" + "Y" * 40

EBENEN = {
    "ebene_1": Ebene(anbieter="anthropic", id="modell-klein", max_tokens=1200),
    "ebene_2": Ebene(anbieter="anthropic", id="modell-mittel", max_tokens=3000),
}


def _prompt(text: str = "Wie spät ist es?") -> Prompt:
    return Prompt(fest="System: du bist Jarvis.", nachrichten=(Nachricht("user", text),))


# ── SWR-CORE-014: Anbieter-SDK nur im Adapter-Modul ─────────────────────────────────────


def _sdk_importe(pfad: Path) -> list[int]:
    baum = ast.parse(pfad.read_text(encoding="utf-8"))
    zeilen = []
    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.Import):
            if any(a.name.split(".")[0] == SDK for a in knoten.names):
                zeilen.append(knoten.lineno)
        elif (
            isinstance(knoten, ast.ImportFrom)
            and knoten.module
            and knoten.level == 0
            and knoten.module.split(".")[0] == SDK
        ):
            zeilen.append(knoten.lineno)
    text = pfad.read_text(encoding="utf-8")
    dynamisch = re.compile(r"(import_module|__import__)\(\s*['\"]" + SDK)
    zeilen += [i for i, z in enumerate(text.splitlines(), 1) if dynamisch.search(z)]
    return zeilen


def test_sdk_import_nur_im_adapter_modul():
    funde = {}
    for ordner in ("src", "tests"):
        for pfad in sorted((WURZEL / ordner).rglob("*.py")):
            if pfad == ADAPTER:
                continue
            zeilen = _sdk_importe(pfad)
            if zeilen:
                funde[str(pfad.relative_to(WURZEL))] = zeilen
    assert funde == {}, f"Import des Anbieter-SDK außerhalb des Adapters: {funde}"


def test_adapter_modul_importiert_das_sdk():
    assert _sdk_importe(ADAPTER), "Prüfung wäre wirkungslos, wenn der Adapter das SDK nicht importiert"


def test_statische_pruefung_erkennt_verstoss(tmp_path):
    datei = tmp_path / "verstoss.py"
    datei.write_text(f"import os\nfrom {SDK}.types import X\nimport {SDK}\n", encoding="utf-8")
    assert _sdk_importe(datei) == [2, 3]


# ── Gateway: Ebenen, Ereignisse, Abbruch ────────────────────────────────────────────────


def test_frage_waehlt_modell_id_und_max_tokens_der_ebene():
    fake = FakeModell([Antwort("Hallo")])
    ereignisse = list(Modell(fake, EBENEN, Schwaerzer()).frage(_prompt(), "ebene_2"))
    assert fake.anfragen[0].modell_id == "modell-mittel"
    assert fake.anfragen[0].max_tokens == 3000
    assert ereignisse[0] == TextTeil("Hallo")
    assert isinstance(ereignisse[-1], Fertig)


def test_frage_mit_ebenen_aus_modelle_yaml():
    konf = lade(nutzer_dir=None)
    fake = FakeModell([Antwort("ok")])
    list(Modell(fake, konf.modelle.ebenen, Schwaerzer()).frage(_prompt(), "ebene_1"))
    assert fake.anfragen[0].modell_id == konf.modelle.ebenen["ebene_1"].id
    assert fake.anfragen[0].max_tokens == konf.modelle.ebenen["ebene_1"].max_tokens


def test_unbekannte_ebene_wird_sofort_abgewiesen():
    fake = FakeModell([Antwort("x")])
    with pytest.raises(ValueError, match="ebene_3"):
        Modell(fake, EBENEN, Schwaerzer()).frage(_prompt(), "ebene_3")
    assert fake.aufrufe == 0


def test_abbruch_einer_laufenden_anfrage():
    fake = FakeModell([Antwort(["Eins. ", "Zwei. ", "Drei."])])
    abbruch = Abbruchsignal()
    erhalten = []
    for e in Modell(fake, EBENEN, Schwaerzer()).frage(_prompt(), "ebene_1", abbruch):
        erhalten.append(e)
        if isinstance(e, TextTeil):
            abbruch.abbrechen()
    assert erhalten[0] == TextTeil("Eins. ")
    assert isinstance(erhalten[-1], Abgebrochen)
    assert TextTeil("Zwei. ") not in erhalten


def test_abbruchsignal_ruft_rueckrufe_auf_auch_nachtraeglich():
    abbruch = Abbruchsignal()
    gerufen = []
    abbruch.bei_abbruch(lambda: gerufen.append(1))
    assert not abbruch.abgebrochen
    abbruch.abbrechen()
    abbruch.abbrechen()
    assert abbruch.abgebrochen
    assert gerufen == [1]
    abbruch.bei_abbruch(lambda: gerufen.append(2))
    assert gerufen == [1, 2]


def test_fehler_ungueltige_art_wird_abgewiesen():
    with pytest.raises(ValueError):
        Fehler("kaputt")


# ── SWR-CORE-020 / A-9: Testschlüssel erreicht das Fake-Modell nicht ─────────────────────


def test_testschluessel_nicht_in_prompts_an_das_fake_modell():
    umgebung = {"ANTHROPIC_API_KEY": KEY}
    schwaerzer = Schwaerzer()
    quelle = UmgebungsQuelle(schwaerzer, umgebung=umgebung)
    assert quelle.hole("ANTHROPIC_API_KEY") == KEY
    prompt = Prompt(
        fest=f"System mit {KEY} im festen Teil",
        variabel=f"Steuerblock {KEY}",
        nachrichten=(
            Nachricht("user", f"Mein Schlüssel ist {KEY}"),
            Nachricht("assistant", f"Notiert: {KEY}"),
            Nachricht("user", "und ein fremder " + PRAEFIX + "api03-" + "Ab_-" * 6),
        ),
    )
    fake = FakeModell([Antwort("ok")])
    list(Modell(fake, EBENEN, schwaerzer).frage(prompt, "ebene_1"))

    gesendet = repr(fake.anfragen)
    assert KEY not in gesendet
    assert PRAEFIX not in gesendet
    assert MARKE in fake.anfragen[0].prompt.fest
    assert MARKE in fake.anfragen[0].prompt.variabel
    assert all(MARKE in n.text for n in fake.anfragen[0].prompt.nachrichten)


def test_fehlermeldung_des_adapters_wird_geschwaerzt():
    schwaerzer = Schwaerzer()
    schwaerzer.registriere(KEY)
    fake = FakeModell([FehlerAntwort("auth", meldung=f"abgelehnt: {KEY}")])
    ereignisse = list(Modell(fake, EBENEN, schwaerzer).frage(_prompt(), "ebene_1"))
    assert ereignisse == [Fehler("auth", f"abgelehnt: {MARKE}")]


# ── TASK-064: Denken und Effort der Ebene gehen in die Anfrage ───────────────────────────


def test_task064_frage_uebernimmt_denken_und_effort_der_ebene():
    ebenen = {"ebene_1": Ebene(anbieter="anthropic", id="modell-klein", max_tokens=1200, denken="aus", effort="low")}
    fake = FakeModell([Antwort("ok")])
    list(Modell(fake, ebenen, Schwaerzer()).frage(_prompt(), "ebene_1"))
    assert fake.anfragen[0].denken == "aus"
    assert fake.anfragen[0].effort == "low"


def test_task064_standard_ebene_1_ohne_thinking_mit_effort_low():
    konf = lade(nutzer_dir=None)
    e1 = konf.modelle.ebenen["ebene_1"]
    assert (e1.denken, e1.effort) == ("aus", "low")
    for name in ("ebene_2", "ebene_3"):
        assert konf.modelle.ebenen[name].denken == "adaptiv"
