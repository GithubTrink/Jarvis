"""TASK-131: Obsidian-Prüfer (``jarvis.gk.vaultpruefer``, ``python -m jarvis.gk --pruefe-vault``) – nur lesend."""

from __future__ import annotations

import pytest

from jarvis.core.gedaechtnis import Gedaechtnis
from jarvis.core.gedaechtnis_schreiber import Schreiber
from jarvis.core.prompt import Beitrag
from jarvis.core.themen import Themenverzeichnis, schreibe_hub
from jarvis.gk import __main__ as einstieg
from jarvis.gk.vaultpruefer import pruefe_vault
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

GEHEIM = "GEHEIMER-INHALT-4711"


def _vault(tmp_path):
    vault = tmp_path / "brain"
    (vault / "memory" / "themen").mkdir(parents=True)
    return vault


def _kopf(extra="", tags="tags: []\n", erstellt="2026-12-17"):
    return f"---\ntyp: thema\ntitel: \"X\"\n{tags}status: aktiv\nerstellt: {erstellt}\n{extra}schema: 1\n---\n"


def _schreibe(vault, rel, text):
    ziel = vault / rel
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(text, encoding="utf-8")


def _regeln(vault):
    return {(b.datei, b.regel) for b in pruefe_vault(vault)}


def test_guter_vault_hat_keine_befunde(tmp_path):
    vault = _vault(tmp_path)
    _schreibe(vault, "memory/themen/a.md", _kopf('oberthema: "[[b]]"\n', "tags:\n  - technik/linux\n  - cron\n")
              + "# A\n\n## Fakten\n- Ein Fakt. ^f-abc123\n\nSiehe [[b|Bee]] und [[b#Fakten]] und [Web](https://x.de).\n")
    _schreibe(vault, "memory/themen/b.md", _kopf() + "# B\n\nTags: #technik/linux #cron\n^t-1-abc\n")
    assert pruefe_vault(vault) == []


@pytest.mark.parametrize("datei,text,regel", [
    ("memory/themen/a.md", _kopf(erstellt="17.12.2026"), "kopf-datum"),
    ("memory/themen/a.md", _kopf("aktualisiert: 2026-13-45\n"), "kopf-datum"),
    ("memory/themen/a.md", _kopf("oberthema: [[b]]\n"), "kopf-verweis-ohne-anfuehrung"),
    ("memory/themen/a.md", _kopf("meta: {a: 1}\n"), "kopf-typ"),
    ("memory/themen/a.md", _kopf("meta:\n  innen: 1\n"), "kopf-typ"),
    ("memory/themen/a.md", _kopf(tags="tags:\n  - Böse Tag\n"), "tag-normalform"),
    ("memory/themen/a.md", _kopf() + "Tags: #Gross #ok-tag\n", "tag-normalform"),
    ("memory/themen/a.md", _kopf() + "Text [[nirgends]] hier\n", "wikilink-ziel-fehlt"),
    ("memory/themen/a.md", _kopf() + "Text [Pfad](memory/themen/b.md) hier\n", "markdown-verweis"),
    ("memory/themen/a.md", _kopf() + "Fakt ^bad_anker\n", "blockanker"),
])
def test_befund_je_regel(tmp_path, datei, text, regel):
    vault = _vault(tmp_path)
    _schreibe(vault, datei, text)
    _schreibe(vault, "memory/themen/b.md", _kopf())
    assert (datei, regel) in _regeln(vault)


def test_dateiname_nicht_eindeutig_und_canvas(tmp_path):
    vault = _vault(tmp_path)
    _schreibe(vault, "memory/themen/doppelt.md", _kopf())
    _schreibe(vault, "memory/_archiv/doppelt.md", _kopf())
    _schreibe(vault, "memory/themen/a.md", _kopf() + "[[doppelt]]\n")
    _schreibe(vault, "memory/skizze.canvas", "{}")
    regeln = _regeln(vault)
    assert ("memory/themen/doppelt.md", "dateiname-mehrdeutig") in regeln
    assert ("memory/_archiv/doppelt.md", "dateiname-mehrdeutig") in regeln
    assert ("memory/skizze.canvas", "canvas") in regeln


def test_gk_und_obsidian_werden_nicht_geprueft_und_nichts_veraendert(tmp_path):
    vault = _vault(tmp_path)
    _schreibe(vault, ".obsidian/x.md", "[[nirgends]]\n")
    _schreibe(vault, ".gk/y.md", "[[nirgends]]\n")
    _schreibe(vault, "memory/themen/a.md", _kopf())
    vorher = sorted((p.as_posix(), p.read_bytes()) for p in vault.rglob("*") if p.is_file())
    assert pruefe_vault(vault) == []
    assert sorted((p.as_posix(), p.read_bytes()) for p in vault.rglob("*") if p.is_file()) == vorher


def test_cli_exitcodes_und_ausgabe_ohne_inhalte(tmp_path, monkeypatch, capsys):
    vault = _vault(tmp_path)
    _schreibe(vault, "memory/themen/a.md", _kopf() + f"{GEHEIM} [[nirgends]]\n")
    monkeypatch.setenv("JARVIS_HOME", str(tmp_path))
    monkeypatch.setattr(einstieg, "lade", lambda: pytest.fail("keine Konfiguration nötig"))
    monkeypatch.setattr(einstieg, "anthropic_namen", lambda: ["ANTHROPIC_API_KEY"])
    assert einstieg.main(["--pruefe-vault"], vorbereiten=lambda: None) == 1
    ausgabe = capsys.readouterr().out
    assert "memory/themen/a.md" in ausgabe and "wikilink-ziel-fehlt" in ausgabe
    assert GEHEIM not in ausgabe and "nirgends" not in ausgabe
    _schreibe(vault, "memory/themen/a.md", _kopf())
    assert einstieg.main(["--pruefe-vault"], vorbereiten=lambda: None) == 0


def test_eigenschaftstest_nach_zwanzig_operationen_aller_arten_keine_befunde(tmp_path):
    uhr = SimulierteUhr(START)
    s = Schreiber(tmp_path, uhr, Schwaerzer(), modell="fake")
    a, b = "memory_cronjob-einrichten", "memory_backup"
    ops = [
        {"op": "thema_anlegen", "ref": "t", "titel": "Cronjob einrichten", "tags": ["technik/linux", "cron"],
         "kurz": "Nächtliche Sicherung."},
        {"op": "thema_anlegen", "titel": "Backup", "tags": ["technik"], "kurz": "Wohin gesichert wird."},
        {"op": "thema_anlegen", "titel": "Unterpunkt", "oberthema": "t", "tags": [], "kurz": "Untergeordnet."},
    ]
    for i in range(6):
        ops += [{"op": "fakt_hinzufuegen", "thema": a, "text": f"Fakt Nummer {i}.", "quelle": "a"},
                {"op": "kurz_setzen", "thema": b, "kurz": f"Kurz {i}."}]
    ops += [{"op": "verweis_setzen", "thema": a, "auf": b}, {"op": "verweis_setzen", "thema": b, "auf": a},
            {"op": "widerspruch_melden", "thema": a, "text": "Das passt nicht.", "quelle": "a"},
            {"op": "bereich_vorschlagen", "bereich": "garten", "begruendung": "Oft genannt.", "beispiele": ["Rasen"]},
            {"op": "profil_ergaenzen", "text": "Stefan mag Tee.", "quelle": "a"},
            {"op": "fakt_hinzufuegen", "thema": a, "text": "Fakt mit [[Verweis]].", "quelle": "a"}]  # wird abgelehnt
    assert len(ops) >= 20
    for op in ops:
        with s.lauf() as lauf:
            lauf.fuehre_aus([op], {"a"})
    with s.lauf() as lauf:
        schreibe_hub(lauf, Themenverzeichnis(tmp_path).alle(), "2026-12-17")
    g = Gedaechtnis(tmp_path, uhr, lambda t: "Es ging um den Cronjob.\nMERKEN: Der Hund heißt Bello.")
    g.aufraeumen([Beitrag("user", "a"), Beitrag("assistant", "b")])
    assert pruefe_vault(tmp_path / "brain") == []


def test_eigenschaftstest_nach_den_fuenf_strukturellen_operationen_keine_befunde(tmp_path):
    """TASK-161 (F-05): Veraltet, Verschieben, Teilen, Zusammenführen und Archivieren (auch Archivieren mit späterem
    Teilen unter gleichem Namen) hinterlassen einen Vault ohne Befund."""
    from tests.test_operationen_teil2 import (
        TEXTE,
        A,
        B,
        _fakt,
        _thema,
        _verschiebe,
        _zusammen,
        anker,
        veraltet,
    )
    s = Schreiber(tmp_path, SimulierteUhr(START), Schwaerzer(), modell="fake")
    teilen = {"op": "thema_teilen", "thema": A, "unterthemen": [
        {"titel": "Zeitplan", "kurz": "Wann es läuft.", "fakten": [anker(TEXTE[2])]}, {"titel": "Ablage", "kurz": "k",
                                                                                      "fakten": []}]}
    nochmal = {"op": "thema_teilen", "thema": A, "unterthemen": [{"titel": "Zeitplan", "kurz": "k", "fakten": []}]}
    reihe = [
        [_thema("Cronjob einrichten", tags=["technik/linux"]), _thema("Backup", tags=["technik"]),
         _thema("Logs", tags=["technik"]), *(_fakt(A, t) for t in TEXTE), _fakt(B, "Täglich um vier.")],
        [veraltet()],
        [_verschiebe(TEXTE[1])],
        [teilen],
        [{"op": "thema_archivieren", "thema": f"{A}_zeitplan", "grund": "alt"}],
        [nochmal],  # gleicher Name wie das archivierte Unterthema: wird abgelehnt, der Vault bleibt eindeutig
        [_zusammen("memory_logs", B)],
        [{"op": "thema_archivieren", "thema": f"{A}_ablage", "grund": "alt"}],
        [{"op": "thema_archivieren", "thema": A, "grund": "alt"}],
        [{"op": "fakt_veraltet", "thema": B, "fakt": anker("Täglich um vier."), "grund": "x"}],
    ]
    for ops in reihe:
        with s.lauf() as lauf:
            lauf.fuehre_aus(ops, {"a"})
        assert pruefe_vault(tmp_path / "brain") == [], ops[0]["op"]
    with s.lauf() as lauf:
        schreibe_hub(lauf, Themenverzeichnis(tmp_path).alle(), "2026-12-17")
    assert pruefe_vault(tmp_path / "brain") == []
    archiv = tmp_path / "brain" / "memory" / "_archiv"
    erwartet = {A, f"{A}_zeitplan", f"{A}_ablage", "memory_logs"}
    assert {p.stem for p in archiv.glob("*.md")} == erwartet  # die Operationen liefen wirklich
