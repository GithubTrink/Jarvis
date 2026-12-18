"""Tests Konfiguration härten (TASK-047, Funde F-01/F-02/F-03/F-07 aus Review TASK-016; ARCH-008, SWR-CORE-019)."""

from __future__ import annotations

import dataclasses
import time
from pathlib import Path

import pytest

from jarvis.config import KonfigFehler, lade


def schreibe(verz: Path, name: str, text: str) -> None:
    verz.mkdir(parents=True, exist_ok=True)
    (verz / name).write_text(text, encoding="utf-8")


def pruefe_abgelehnt(tmp_path, datei: str, inhalt: str, schluessel: str) -> None:
    """Nutzerdatei ungültig → Warnung mit Datei und Schlüssel, Ergebnis = Standardwerte (ARCH-008)."""
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, datei, inhalt)
    k = lade(tmp_path)
    assert k == dataclasses.replace(standard, warnungen=k.warnungen)
    assert any(w.startswith(f"{datei}: {schluessel}") for w in k.warnungen), k.warnungen


# --- F-01: Beträge und Prozente ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("datei", "inhalt", "schluessel"),
    [
        ("modelle.yaml", "ausweich: { aktiv: true, adapter: x, budget_usd: .nan }\n", "ausweich.budget_usd"),
        ("modelle.yaml", "ausweich: { aktiv: true, adapter: x, budget_usd: .inf }\n", "ausweich.budget_usd"),
        ("modelle.yaml", "ausweich: { aktiv: true, adapter: x, budget_usd: -1 }\n", "ausweich.budget_usd"),
        ("budget.yaml", "monatsbudget_usd: .nan\n", "monatsbudget_usd"),
        ("budget.yaml", "monatsbudget_usd: -5\n", "monatsbudget_usd"),
        ("budget.yaml", "tageswarnung_usd: .inf\n", "tageswarnung_usd"),
        ("budget.yaml", "tageswarnung_usd: -0.5\n", "tageswarnung_usd"),
        ("budget.yaml", "warnung_ab_prozent: .nan\n", "warnung_ab_prozent"),
        ("budget.yaml", "warnung_ab_prozent: -1\n", "warnung_ab_prozent"),
        ("budget.yaml", "warnung_ab_prozent: 1001\n", "warnung_ab_prozent"),
        ("budget.yaml", "sperre_ab_prozent: 5000\n", "sperre_ab_prozent"),
        ("budget.yaml", "sperre_ab_prozent: -100\n", "sperre_ab_prozent"),
        ("budget.yaml", "korrekturen: [{ monat: '2026-12', usd: .nan, grund: x }]\n", "korrekturen[0].usd"),
        ("preise.yaml", "modelle: { m: { eingabe: -1, ausgabe: 1, cache_schreiben: 1, cache_lesen: 1 } }\n",
         "modelle.m.eingabe"),
        ("preise.yaml", "modelle: { m: { eingabe: 1, ausgabe: .nan, cache_schreiben: 1, cache_lesen: 1 } }\n",
         "modelle.m.ausgabe"),
    ],
)
def test_task047_f01_ungueltige_betraege_und_prozente_werden_abgelehnt(tmp_path, datei, inhalt, schluessel):
    pruefe_abgelehnt(tmp_path, datei, inhalt, schluessel)


def test_task047_f01_gueltige_grenzwerte_bleiben_erlaubt(tmp_path):
    schreibe(tmp_path, "budget.yaml", "monatsbudget_usd: 0\nwarnung_ab_prozent: 1000\nsperre_ab_prozent: 0\n")
    k = lade(tmp_path)
    assert (k.budget.monatsbudget_usd, k.budget.warnung_ab_prozent, k.budget.sperre_ab_prozent) == (0, 1000, 0)
    assert k.warnungen == ()


# --- F-02: Stichtag ------------------------------------------------------------------------------


@pytest.mark.parametrize("wert", [31, 29, 0, -1])
def test_task047_f02_stichtag_ausserhalb_1_bis_28_wird_abgelehnt(tmp_path, wert):
    pruefe_abgelehnt(tmp_path, "budget.yaml", f"stichtag: {wert}\n", "stichtag")
    assert lade(tmp_path).budget.stichtag == 11


@pytest.mark.parametrize("wert", [1, 28])
def test_task047_f02_stichtag_grenzen_gelten(tmp_path, wert):
    schreibe(tmp_path, "budget.yaml", f"stichtag: {wert}\n")
    k = lade(tmp_path)
    assert k.budget.stichtag == wert and k.warnungen == ()


# --- F-03: Aliase --------------------------------------------------------------------------------

ALIAS_BOMBE = (
    "a: &a [x, x, x, x, x, x, x, x, x]\n"
    "b: &b [*a, *a, *a, *a, *a, *a, *a, *a, *a]\n"
    "c: &c [*b, *b, *b, *b, *b, *b, *b, *b, *b]\n"
    "d: &d [*c, *c, *c, *c, *c, *c, *c, *c, *c]\n"
    "e: &e [*d, *d, *d, *d, *d, *d, *d, *d, *d]\n"
    "f: &f [*e, *e, *e, *e, *e, *e, *e, *e, *e]\n"
    "g: &g [*f, *f, *f, *f, *f, *f, *f, *f, *f]\n"
    "h: &h [*g, *g, *g, *g, *g, *g, *g, *g, *g]\n"
    "i: &i [*h, *h, *h, *h, *h, *h, *h, *h, *h]\n"
    "j: &j [*i, *i, *i, *i, *i, *i, *i, *i, *i]\n"
)


@pytest.mark.parametrize(
    "inhalt",
    ["korrekturen: &a [*a]\n", "stichtag: 5\n" + ALIAS_BOMBE, "stichtag: &t 5\nmonatsbudget_usd: *t\n"],
    ids=["rekursiv", "bombe", "einfacher_alias"],
)
def test_task047_f03_alias_datei_wird_binnen_1s_ignoriert(tmp_path, inhalt):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "budget.yaml", inhalt)
    start = time.monotonic()
    k = lade(tmp_path)
    assert time.monotonic() - start < 1.0
    assert k.budget == standard.budget
    assert any(w.startswith("budget.yaml:") and "ignoriert" in w for w in k.warnungen)


# --- F-07: Geheimnis-Muster, leere Listen, Querverweise ------------------------------------------


@pytest.mark.parametrize("zeile", ["private_key: x", "anthropic_key: x", "openai_key: x", "ssh_private_key: x"])
def test_task047_f07_geheimnis_muster_erweitert(tmp_path, zeile):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "budget.yaml", f"stichtag: 5\n{zeile}\n")
    k = lade(tmp_path)
    assert k.budget == standard.budget
    assert any(w.startswith("budget.yaml:") and "Geheimnisse" in w for w in k.warnungen)


def test_task047_f07_leere_woerter_werden_abgelehnt(tmp_path):
    pruefe_abgelehnt(tmp_path, "befehle.yaml", "befehle:\n  stopp: { woerter: [] }\n", "befehle.stopp.woerter")


@pytest.mark.parametrize(
    ("inhalt", "schluessel"),
    [
        ("eskalation: { modell_wunsch_max: ebene_9 }\n", "eskalation.modell_wunsch_max"),
        ("hintergrund: { aufraeumen: ebene_9 }\n", "hintergrund.aufraeumen"),
        ("hintergrund: { verdichtung: ebene_9 }\n", "hintergrund.verdichtung"),
        ("hintergrund: { tageszusammenfassung: ebene_9 }\n", "hintergrund.tageszusammenfassung"),
    ],
)
def test_task047_f07_verweis_auf_unbekannte_ebene_wird_abgelehnt(tmp_path, inhalt, schluessel):
    pruefe_abgelehnt(tmp_path, "modelle.yaml", inhalt, schluessel)


def test_task047_f07_verweis_auf_eigene_neue_ebene_ist_gueltig(tmp_path):
    schreibe(tmp_path, "modelle.yaml",
             "ebenen:\n  ebene_4: { anbieter: anthropic, id: x, max_tokens: 10 }\n"
             "hintergrund: { aufraeumen: ebene_4 }\n")
    k = lade(tmp_path)
    assert k.modelle.hintergrund.aufraeumen == "ebene_4" and k.warnungen == ()


def test_task047_f07_pyyaml_hat_obergrenze():
    text = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    assert '"PyYAML>=6,<7"' in text


# --- TASK-026 N-1: Eskalationseinstellungen müssen zum Orchestrator passen ---------------------------


@pytest.mark.parametrize(
    ("inhalt", "schluessel"),
    [
        ("eskalation: { modell_wunsch_max: Ebene_2 }\n", "eskalation.modell_wunsch_max"),
        ("ebenen:\n  ebene_4: { anbieter: anthropic, id: x, max_tokens: 10 }\n"
         "eskalation: { modell_wunsch_max: ebene_4 }\n", "eskalation.modell_wunsch_max"),
        ("eskalation: { max_stufen_je_anfrage: -1 }\n", "eskalation.max_stufen_je_anfrage"),
    ],
)
def test_task026_n1_ungueltige_eskalationseinstellung_wird_abgelehnt(tmp_path, inhalt, schluessel):
    pruefe_abgelehnt(tmp_path, "modelle.yaml", inhalt, schluessel)


def test_task026_n1_null_stufen_und_ebene_3_als_obergrenze_sind_gueltig(tmp_path):
    schreibe(tmp_path, "modelle.yaml", "eskalation: { max_stufen_je_anfrage: 0, modell_wunsch_max: ebene_3 }\n")
    k = lade(tmp_path)
    assert (k.modelle.eskalation.max_stufen_je_anfrage, k.modelle.eskalation.modell_wunsch_max) == (0, "ebene_3")
    assert k.warnungen == ()


def test_task026_n1_standarddatei_ohne_ebene_3_bricht_ab(tmp_path, monkeypatch):
    import shutil

    from jarvis.config import laden

    std = tmp_path / "std"
    shutil.copytree(laden.standard_verzeichnis(), std)
    text = (std / "modelle.yaml").read_text(encoding="utf-8")
    zeilen = [z for z in text.splitlines() if not z.lstrip().startswith("ebene_3:")]
    (std / "modelle.yaml").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    monkeypatch.setattr(laden, "standard_verzeichnis", lambda: std)
    with pytest.raises(KonfigFehler) as info:
        lade(nutzer_dir=tmp_path / "leer")
    assert info.value.datei == "modelle.yaml" and info.value.schluessel == "ebenen"
