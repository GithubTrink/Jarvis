"""Tests für jarvis.config (TASK-016, SWR-CORE-019, ARCH-008, Auflage A-6)."""

from __future__ import annotations

import dataclasses
import os
from pathlib import Path

import pytest

from jarvis.config import KonfigFehler, lade

STANDARD_DATEIEN = ("jarvis", "befehle", "antwort", "modelle", "preise", "budget", "audio", "anzeige")
EBENEN = ("ebene_1", "ebene_2", "ebene_3")


def schreibe(verz: Path, name: str, text: str) -> Path:
    verz.mkdir(parents=True, exist_ok=True)
    datei = verz / name
    datei.write_text(text, encoding="utf-8")
    return datei


def ist_warnung(konfig, datei: str, schluessel: str | None = None) -> bool:
    return any(datei in w and (schluessel is None or schluessel in w) for w in konfig.warnungen)


# --- Standardwerte -------------------------------------------------------------------------------


def test_swr_core_019_standardwerte_ohne_nutzerverzeichnis(tmp_path):
    k = lade(tmp_path / "gibt-es-nicht")
    assert {"stopp", "mute", "weiter"} <= set(k.befehle.befehle)
    assert all(isinstance(b.woerter, tuple) and b.woerter for b in k.befehle.befehle.values())
    assert isinstance(k.antwort.kurz_saetze_max, int)
    assert set(k.modelle.ebenen) >= set(EBENEN)
    for name in EBENEN:
        e = k.modelle.ebenen[name]
        assert isinstance(e.anbieter, str) and e.anbieter
        assert isinstance(e.id, str) and e.id
        assert isinstance(e.max_tokens, int) and e.max_tokens > 0
    assert k.modelle.ausweich.aktiv is False
    assert k.modelle.ausweich.budget_usd is None
    assert k.budget.stichtag == 11
    assert k.budget.tageswarnung_usd == 10.0
    assert k.budget.monatsbudget_usd == 100
    assert k.budget.warnung_ab_prozent == 80
    assert k.budget.sperre_ab_prozent == 100
    assert len(k.budget.korrekturen) == 0
    assert k.warnungen == ()


def test_swr_core_019_ohne_argument_nutzt_xdg_config_home():
    verz = Path(os.environ["XDG_CONFIG_HOME"]) / "jarvis"
    schreibe(verz, "antwort.yaml", "kurz:\n  saetze_max: 2\n")
    assert lade().antwort.kurz_saetze_max == 2


@pytest.mark.parametrize("name", STANDARD_DATEIEN)
def test_swr_core_019_mitgelieferte_standarddatei_vorhanden(name):
    import jarvis.config

    default = Path(jarvis.config.__file__).parent / "default" / f"{name}.yaml"
    assert default.is_file()


def test_swr_core_019_alle_standarddateien_laden_ohne_warnung(tmp_path):
    assert lade(tmp_path).warnungen == ()


def test_swr_core_019_konfiguration_ist_unveraenderlich(tmp_path):
    k = lade(tmp_path)
    with pytest.raises(dataclasses.FrozenInstanceError):
        k.warnungen = ()  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        k.budget.stichtag = 5  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        k.modelle.ebenen["ebene_1"].id = "x"  # type: ignore[misc]


# --- Überschreiben / Neustart (Akzeptanzkriterium 1) ----------------------------------------------


def test_swr_core_019_aenderungen_wirken_nach_neustart(tmp_path):
    vorher = lade(tmp_path)
    alt_kurz = vorher.antwort.kurz_saetze_max
    alt_stopp = vorher.befehle.befehle["stopp"].woerter
    alt_modell = vorher.modelle.ebenen["ebene_1"].id
    alt_tokens = vorher.modelle.ebenen["ebene_1"].max_tokens

    schreibe(tmp_path, "befehle.yaml", "befehle:\n  stopp:\n    woerter: [anhalten]\n")
    schreibe(tmp_path, "antwort.yaml", "kurz:\n  saetze_max: 2\n")
    schreibe(tmp_path, "modelle.yaml", "ebenen:\n  ebene_1:\n    id: test-modell\n")

    nachher = lade(tmp_path)  # Neustart
    assert nachher.befehle.befehle["stopp"].woerter == ("anhalten",)
    assert nachher.antwort.kurz_saetze_max == 2
    assert nachher.modelle.ebenen["ebene_1"].id == "test-modell"
    assert nachher.modelle.ebenen["ebene_1"].max_tokens == alt_tokens  # tief zusammengeführt
    assert nachher.warnungen == ()
    # geladenes Objekt bleibt unverändert
    assert vorher.antwort.kurz_saetze_max == alt_kurz
    assert vorher.befehle.befehle["stopp"].woerter == alt_stopp
    assert vorher.modelle.ebenen["ebene_1"].id == alt_modell


def test_swr_core_019_nutzerwerte_werden_tief_zusammengefuehrt(tmp_path):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "antwort.yaml", "kurz:\n  saetze_max: 2\n")
    k = lade(tmp_path)
    assert k.antwort.kurz_saetze_max == 2
    assert k.befehle == standard.befehle
    assert k.modelle == standard.modelle
    assert k.budget == standard.budget


def test_swr_core_019_modelle_teilweise_ueberschrieben_behaelt_andere_ebenen(tmp_path):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "modelle.yaml", "ebenen:\n  ebene_3:\n    id: nur-ebene-3\n")
    k = lade(tmp_path)
    assert k.modelle.ebenen["ebene_3"].id == "nur-ebene-3"
    assert k.modelle.ebenen["ebene_3"].anbieter == standard.modelle.ebenen["ebene_3"].anbieter
    assert k.modelle.ebenen["ebene_1"] == standard.modelle.ebenen["ebene_1"]
    assert k.modelle.ebenen["ebene_2"] == standard.modelle.ebenen["ebene_2"]


# --- Ungültige Dateien ---------------------------------------------------------------------------


def test_swr_core_019_falscher_typ_datei_ignoriert_mit_warnung(tmp_path):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "antwort.yaml", 'kurz:\n  saetze_max: "drei"\n')
    k = lade(tmp_path)
    assert k.antwort.kurz_saetze_max == standard.antwort.kurz_saetze_max
    assert ist_warnung(k, "antwort.yaml", "kurz.saetze_max")


def test_swr_core_019_ungueltige_datei_beeintraechtigt_andere_nicht(tmp_path):
    schreibe(tmp_path, "antwort.yaml", 'kurz:\n  saetze_max: "drei"\n')
    schreibe(tmp_path, "budget.yaml", "stichtag: 5\n")
    k = lade(tmp_path)
    assert k.budget.stichtag == 5


def test_swr_core_019_kaputtes_yaml_wird_ignoriert(tmp_path):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "antwort.yaml", "kurz: [unvollstaendig\n  : : :\n")
    k = lade(tmp_path)
    assert k.antwort == standard.antwort
    assert ist_warnung(k, "antwort.yaml")


def test_swr_core_019_unbekannter_schluessel_ignoriert_mit_warnung(tmp_path):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "antwort.yaml", "kurz:\n  saetze_max: 2\n  gibt_es_nicht: 1\n")
    k = lade(tmp_path)
    assert k.antwort.kurz_saetze_max == 2
    assert k.antwort != standard.antwort
    assert ist_warnung(k, "antwort.yaml", "gibt_es_nicht")


@pytest.mark.parametrize("schluessel", ["api_key", "token", "passwort", "secret"])
def test_swr_core_019_geheimnis_schluessel_lehnt_datei_ab(tmp_path, schluessel):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "antwort.yaml", f"kurz:\n  saetze_max: 2\nverschachtelt:\n  {schluessel}: geheim123\n")
    k = lade(tmp_path)
    assert k.antwort.kurz_saetze_max == standard.antwort.kurz_saetze_max
    assert ist_warnung(k, "antwort.yaml", schluessel)
    assert all("geheim123" not in w for w in k.warnungen)


def test_swr_core_019_yaml_wird_nur_sicher_geladen(tmp_path):
    marke = tmp_path / "ausgefuehrt"
    schreibe(tmp_path, "antwort.yaml", f"kurz: !!python/object/apply:os.system ['touch {marke}']\n")
    k = lade(tmp_path)
    assert not marke.exists()
    assert ist_warnung(k, "antwort.yaml")


# --- Auflage A-6 (Akzeptanzkriterium 2) -----------------------------------------------------------


def test_a6_ausweich_aktiv_ohne_budget_bricht_ab(tmp_path):
    schreibe(tmp_path, "modelle.yaml", "ausweich:\n  aktiv: true\n")
    with pytest.raises(KonfigFehler) as info:
        lade(tmp_path)
    assert info.value.datei == "modelle.yaml"
    assert info.value.schluessel == "ausweich.budget_usd"
    assert "modelle.yaml" in str(info.value)
    assert "ausweich.budget_usd" in str(info.value)


def test_a6_ausweich_aktiv_mit_budget_laedt(tmp_path):
    schreibe(tmp_path, "modelle.yaml", "ausweich:\n  aktiv: true\n  budget_usd: 5\n")
    k = lade(tmp_path)
    assert k.modelle.ausweich.aktiv is True
    assert k.modelle.ausweich.budget_usd == 5.0


def test_a6_ausweich_inaktiv_braucht_kein_budget(tmp_path):
    schreibe(tmp_path, "modelle.yaml", "ausweich:\n  aktiv: false\n")
    k = lade(tmp_path)
    assert k.modelle.ausweich.aktiv is False
    assert k.modelle.ausweich.budget_usd is None


def test_a6_konfigfehler_ist_exception():
    assert issubclass(KonfigFehler, Exception)


# --- Weitere Fehlerfälle der Nutzerdateien (Abdeckung laden.py) ------------------------------------


def test_swr_core_019_liste_als_wurzel_wird_ignoriert(tmp_path):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "antwort.yaml", "- 1\n- 2\n")
    k = lade(tmp_path)
    assert k.antwort == standard.antwort
    assert ist_warnung(k, "antwort.yaml")


def test_swr_core_019_leere_nutzerdatei_aendert_nichts(tmp_path):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "antwort.yaml", "")
    k = lade(tmp_path)
    assert k == standard
    assert k.warnungen == ()


@pytest.mark.parametrize(
    ("datei", "inhalt", "schluessel"),
    [
        ("jarvis.yaml", 'debug: "ja"\n', "debug"),  # bool
        ("budget.yaml", "stichtag: true\n", "stichtag"),  # int mit bool
        ("antwort.yaml", "gespraech:\n  sprechdauer_max_s: lang\n", "gespraech.sprechdauer_max_s"),  # float, Text
        ("budget.yaml", "tageswarnung_usd: true\n", "tageswarnung_usd"),  # float mit bool
        ("jarvis.yaml", "sicherung:\n  ziel: 5\n", "sicherung.ziel"),  # str mit Zahl
        ("antwort.yaml", "kurz: [1]\n", "kurz"),  # Liste statt Zuordnung
        ("befehle.yaml", "befehle:\n  stopp:\n    woerter: stopp\n", "befehle.stopp.woerter"),  # Text statt Liste
        ("befehle.yaml", "befehle:\n  stopp:\n    woerter: {a: 1}\n", "befehle.stopp.woerter"),  # Zuordnung
        ("befehle.yaml", "befehle: [1]\n", "befehle"),  # Zuordnung erwartet (Mapping-Feld)
        ("befehle.yaml", "befehle:\n  neu: {}\n", "befehle.neu.woerter"),  # Pflichtfeld fehlt
    ],
)
def test_swr_core_019_falsche_typen_je_art_werden_gewarnt(tmp_path, datei, inhalt, schluessel):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, datei, inhalt)
    k = lade(tmp_path)
    assert k == dataclasses.replace(standard, warnungen=k.warnungen)
    assert ist_warnung(k, datei, schluessel)


@pytest.mark.parametrize("zeile", ["korrekturen: [{token: x}]", "mein_api_key: abc"])
def test_swr_core_019_geheimnis_in_liste_und_mit_endung_wird_abgelehnt(tmp_path, zeile):
    standard = lade(tmp_path / "leer")
    schreibe(tmp_path, "budget.yaml", f"stichtag: 5\n{zeile}\n")
    k = lade(tmp_path)
    assert k.budget == standard.budget
    assert ist_warnung(k, "budget.yaml")


def test_swr_core_019_max_tokens_gilt_nicht_als_geheimnis(tmp_path):
    schreibe(tmp_path, "modelle.yaml", "ebenen:\n  ebene_1:\n    max_tokens: 50\n")
    k = lade(tmp_path)
    assert k.modelle.ebenen["ebene_1"].max_tokens == 50
    assert k.warnungen == ()


def test_swr_core_019_nicht_lesbare_nutzerdatei_wird_ignoriert(tmp_path):
    standard = lade(tmp_path / "leer")
    (tmp_path / "antwort.yaml").mkdir()  # Verzeichnis statt Datei
    k = lade(tmp_path)
    assert k.antwort == standard.antwort


def test_swr_core_019_nutzerverzeichnis_ohne_xdg_config_home(tmp_path, monkeypatch):
    from jarvis.config.laden import nutzer_verzeichnis

    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert nutzer_verzeichnis() == tmp_path / ".config" / "jarvis"


# --- Kaputtes Standardverzeichnis → KonfigFehler ----------------------------------------------------


def _kopie_standard(tmp_path: Path) -> Path:
    import shutil

    import jarvis.config

    ziel = tmp_path / "standard"
    shutil.copytree(Path(jarvis.config.__file__).parent / "default", ziel)
    return ziel


@pytest.mark.parametrize("aenderung", ["fehlt", "kaputtes_yaml", "liste_als_wurzel", "ungueltiger_wert"])
def test_swr_core_019_kaputte_standarddatei_bricht_ab(tmp_path, monkeypatch, aenderung):
    import jarvis.config.laden as laden_modul

    standard = _kopie_standard(tmp_path)
    ziel = standard / "antwort.yaml"
    if aenderung == "fehlt":
        ziel.unlink()
    elif aenderung == "kaputtes_yaml":
        ziel.write_text("kurz: [offen\n", encoding="utf-8")
    elif aenderung == "liste_als_wurzel":
        ziel.write_text("- 1\n", encoding="utf-8")
    else:
        ziel.write_text('kurz:\n  saetze_max: "x"\ngespraech:\n  sprechdauer_max_s: 5\n', encoding="utf-8")
    monkeypatch.setattr(laden_modul, "standard_verzeichnis", lambda: standard)
    with pytest.raises(KonfigFehler) as info:
        lade(tmp_path / "nutzer")
    assert info.value.datei == "antwort.yaml"


# --- TASK-064: Werte für denken/effort -----------------------------------------------------------


UNGUELTIGE_EBENE = ["  ebene_1: { denken: vielleicht }\n", "  ebene_1: { effort: turbo }\n",
                    "  ebene_1: { denken: aus, effort: xhigh }\n", "  ebene_1: { denken: aus, effort: max }\n"]


@pytest.mark.parametrize("zeile", UNGUELTIGE_EBENE)
def test_task064_ungueltige_nutzerdatei_warnt_und_nutzt_standard(tmp_path, zeile):
    # ARCH-008: ungültige Nutzerdatei → ignoriert, Warnung, Standardwerte; Jarvis startet trotzdem (Kritiker F-01).
    schreibe(tmp_path, "modelle.yaml", "ebenen:\n" + zeile)
    k = lade(tmp_path)
    assert (k.modelle.ebenen["ebene_1"].denken, k.modelle.ebenen["ebene_1"].effort) == ("aus", "low")
    assert any(w.startswith("modelle.yaml: ebenen.ebene_1.") for w in k.warnungen)


@pytest.mark.parametrize("zeile", UNGUELTIGE_EBENE)
def test_task064_ungueltige_standarddatei_bricht_ab(tmp_path, monkeypatch, zeile):
    import shutil

    from jarvis.config import laden

    std = tmp_path / "std"
    shutil.copytree(laden.standard_verzeichnis(), std)
    text = (std / "modelle.yaml").read_text(encoding="utf-8")
    (std / "modelle.yaml").write_text(text.replace("ebenen:\n", "ebenen:\n" + zeile.replace("ebene_1", "ebene_9")
                                                   .replace("{ ", "{ anbieter: anthropic, id: x, max_tokens: 1, "), 1),
                                      encoding="utf-8")
    monkeypatch.setattr(laden, "standard_verzeichnis", lambda: std)
    with pytest.raises(KonfigFehler) as info:
        lade(nutzer_dir=tmp_path / "leer")
    assert info.value.datei == "modelle.yaml"
    assert info.value.schluessel.startswith("ebenen.ebene_9.")


def test_task064_denken_aus_mit_effort_high_ist_erlaubt(tmp_path):
    schreibe(tmp_path, "modelle.yaml", "ebenen:\n  ebene_1: { denken: aus, effort: high }\n")
    assert lade(tmp_path).modelle.ebenen["ebene_1"].effort == "high"
