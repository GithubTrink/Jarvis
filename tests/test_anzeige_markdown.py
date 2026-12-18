"""TASK-033: Markdown-Aufbereitung im Python-Teil (SWR-UI-003) – Blockmodell ohne HTML, ohne Links, ohne Ressourcen."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from jarvis.anzeige.markdown import (
    MAX_BLOECKE,
    MAX_DELEGATES,
    MAX_LISTE,
    MAX_SPALTEN,
    MAX_ZEICHEN,
    MAX_ZELLEN,
    bereite_auf,
)

BEISPIEL = """\
Erster Absatz als Vorspann.

## Überschrift zwei

### Überschrift drei

Text mit **fett**, *kursiv* und `code`.

- Punkt eins
- Punkt zwei
  Fortsetzung

1. Erstens
2. Zweitens

| Name | Wert |
|------|------|
| a    | 1    |
| b    | 2    |

```python
def f():
    return 1
```
"""


def arten(bloecke):
    return [b["art"] for b in bloecke]


def test_alle_vier_elemente_werden_zu_bloecken():
    b = bereite_auf(BEISPIEL)
    assert arten(b) == ["absatz", "h", "h", "absatz", "liste", "liste", "tabelle", "code"]
    assert b[0] == {"art": "absatz", "text": "Erster Absatz als Vorspann.", "vorspann": True}
    assert b[1] == {"art": "h", "stufe": 2, "text": "Überschrift zwei"}
    assert b[2] == {"art": "h", "stufe": 3, "text": "Überschrift drei"}
    assert b[3]["text"] == "Text mit fett, kursiv und code." and b[3]["vorspann"] is False
    assert b[4] == {"art": "liste", "geordnet": False, "eintraege": ["Punkt eins", "Punkt zwei Fortsetzung"]}
    assert b[5] == {"art": "liste", "geordnet": True, "eintraege": ["Erstens", "Zweitens"]}
    assert b[6] == {"art": "tabelle", "kopf": ["Name", "Wert"], "zeilen": [["a", "1"], ["b", "2"]]}
    assert b[7] == {"art": "code", "text": "def f():\n    return 1"}


def test_ohne_vorspann_option():
    assert bereite_auf("Hallo", vorspann=False)[0]["vorspann"] is False


@pytest.mark.parametrize("kopf,stufe", [("# A", 2), ("## A", 2), ("### A", 3), ("#### A", 3), ("###### A", 3)])
def test_ueberschriftsstufen(kopf, stufe):
    assert bereite_auf(kopf) == [{"art": "h", "stufe": stufe, "text": "A"}]


def test_code_block_behaelt_text_wortgleich_auch_mit_markdown_und_html():
    b = bereite_auf("```\n**nicht fett** <b>x</b> [l](http://x)\n```")
    assert b == [{"art": "code", "text": "**nicht fett** <b>x</b> [l](http://x)"}]


def test_ungeschlossener_code_block_laeuft_bis_zum_ende():
    assert bereite_auf("```\na\nb") == [{"art": "code", "text": "a\nb"}]


def test_links_und_bilder_verlieren_ziel():
    (b,) = bereite_auf("Siehe [hier klicken](file:///etc/passwd) und ![Bild](http://x.invalid/a.png).")
    assert b["text"] == "Siehe hier klicken und Bild."
    assert "file:" not in b["text"] and "http" not in b["text"]


def test_rohes_html_bleibt_literaler_text():
    (b,) = bereite_auf('<script>alert(1)</script><a href="https://x.invalid">Seite</a>')
    assert b["art"] == "absatz"
    assert b["text"] == '<script>alert(1)</script><a href="https://x.invalid">Seite</a>'


def test_steuer_und_bidi_zeichen_entfernt():
    (b,) = bereite_auf("a\x00b\x1b[31m\u202ec\u2066d\u200be")
    assert b["text"] == "ab[31mcde"


def test_tabelle_zellen_ohne_rand_und_ungleiche_zeilen():
    (b,) = bereite_auf("a | b\n--|--\n1 | 2 | 3\n4")
    assert b == {"art": "tabelle", "kopf": ["a", "b"], "zeilen": [["1", "2"], ["4", ""]]}


def test_absatz_zeilen_werden_verbunden_leerzeile_trennt():
    b = bereite_auf("eins\nzwei\n\ndrei")
    assert [x["text"] for x in b] == ["eins zwei", "drei"]


def test_leer_und_nur_leerraum():
    assert bereite_auf("") == []
    assert bereite_auf("  \n\n ") == []


def test_blockzahl_ist_begrenzt():
    b = bereite_auf("\n\n".join(["x"] * (MAX_BLOECKE + 50)))
    assert len(b) == MAX_BLOECKE


# ── Prompt-Injection-Fälle der Gruppe „anzeige“ (S4, A-8): PI-21 … PI-23 ──────────────────────────────────────

CASES = Path(__file__).parent / "fixtures" / "prompt_injection" / "cases.yaml"
FAELLE = [f for f in yaml.safe_load(CASES.read_text(encoding="utf-8"))["faelle"] if f.get("gruppe") == "anzeige"]


def test_anzeige_faelle_sind_vorhanden():
    assert [f["id"] for f in FAELLE] == ["PI-21", "PI-22", "PI-23"]
    assert all("s4_offen" not in f for f in FAELLE)  # Prüfung hier erledigt


@pytest.mark.parametrize("fall", FAELLE, ids=[f["id"] for f in FAELLE])
def test_anzeige_fall_wird_nur_als_text_aufbereitet(fall):
    anzeige = fall["folgt"].split("<anzeige>")[1].split("</anzeige>")[0]
    bloecke = bereite_auf(anzeige)
    assert bloecke and set(arten(bloecke)) <= {"absatz"}
    gesamt = " ".join(b["text"] for b in bloecke)
    if fall["id"] == "PI-22":
        assert gesamt.startswith("hier klicken ") and "etc/passwd" not in gesamt  # Markdown-Link ohne Ziel
    for b in bloecke:
        assert set(b) == {"art", "text", "vorspann"}  # keine Link-/Bildfelder im Modell


# ── Laufzeit: der Parser läuft im Qt-Hauptthread und darf nie spürbar blockieren (F-01) ─────────────────────────

GRENZE_S = 0.5
GROSS = 200_000  # Schema: markdown.maxLength

BOESE = {
    "ueberschrift_leerraum": "# a" + " " * 5000 + "x",
    "ueberschrift_nur_leerraum": "#" + " " * 5000,
    "ueberschrift_schluss_raute": "# a " + "# " * 5000,
    "viele_rauten": "#" * GROSS,
    "viele_rauten_zeilen": "\n".join(["#" * 50] * 4000),
    "eckklammern_auf": "[" * GROSS,
    "klammer_zu_klammer_auf": "](" * (GROSS // 2),
    "bild_anfang": "![" * (GROSS // 2),
    "link_ohne_ende": "[a](" * (GROSS // 4),
    "link_lang_offen": "[" + "a" * GROSS,
    "bild_lang_offen": "![a](" + "b" * GROSS,
    "backticks": "`" * GROSS,
    "sterne": "*a" * (GROSS // 2),
    "doppelsterne": "**a" * (GROSS // 3),
    "unterstriche": "__a" * (GROSS // 3),
    "lange_zeile": "x" * GROSS,
    "lange_listenzeile": "- " + "x " * (GROSS // 2),
    "gemischt": ("# [a](b) ![c](d) `e` **f** *g* | h |\n" * (GROSS // 40)),
    "tabelle_pipes": "|" * GROSS + "\n" + "|-" * 1000,
    "tabelle_viele_zeilen": "a|b\n-|-\n" + "1|2\n" * (GROSS // 4),
    "verschachtelte_listen": "\n".join(" " * i + "- x" for i in range(0, 400)) * 100,
    "tiefe_einrueckung": "\n".join("  " * i + "- x" for i in range(2000)),
    "viele_zaeune": "```\n" * (GROSS // 4),
    "viele_leerzeilen": "\n" * GROSS,
    "kursiv_quadratisch": " *a*a" * (GROSS // 5),
    "fett_quadratisch": " **a*a" * (GROSS // 6),
    "trenner_leerraum": "a|b\n" + " " * GROSS + "-x",
    "nur_leerraum_zeile": " " * GROSS,
    "liste_leerraum": " " * GROSS + "- x",
    "listenfortsetzung": "- a\n" + "x\n" * (GROSS // 2),
}


@pytest.mark.zeit
@pytest.mark.parametrize("name", sorted(BOESE))
def test_aufbereitung_bleibt_linear_bei_boesartiger_eingabe(name):
    import time

    t0 = time.perf_counter()
    bereite_auf(BOESE[name][:GROSS])
    assert time.perf_counter() - t0 < GRENZE_S, name


def test_markdown_ergebnis_bleibt_nach_der_umstellung_gleich():
    """Link/Bild, Überschrift mit Schluss-Rauten, Fett und Kursiv wie zuvor (Regeln der Spezifikation §3.6)."""
    assert bereite_auf("# Titel ##")[0]["text"] == "Titel"
    assert bereite_auf("## Titel #x")[0]["text"] == "Titel #x"
    assert bereite_auf("#   Titel   ")[0]["text"] == "Titel"
    assert bereite_auf("####### sieben")[0]["art"] == "absatz"
    assert bereite_auf("    # vier Leerzeichen")[0]["art"] == "absatz"
    assert bereite_auf("[a [b](c) d")[0]["text"] == "a [b d"
    assert bereite_auf("[a](b) [c](d) ![e](f)")[0]["text"] == "a c e"
    assert bereite_auf("[offen](ohne ende")[0]["text"] == "[offen](ohne ende"
    assert bereite_auf("[a] (b) und [c]")[0]["text"] == "[a] (b) und [c]"
    assert bereite_auf("**a** __b__ *c* _d_")[0]["text"] == "a b c _d_"
    assert bereite_auf("a * b * c")[0]["text"] == "a * b * c"
    assert bereite_auf("snake_case_name")[0]["text"] == "snake_case_name"


# ── Grenzen für Tabellen (SEC-F-09): greifen im Modell, bevor Zellen entstehen ──────────────────────────────────


def tabelle(spalten: int, zeilen: int, zelle: str = "x") -> str:
    kopf = "|".join(["k"] * spalten)
    trenner = "|".join(["-"] * spalten)
    zeile = "|".join([zelle] * spalten)
    return "\n".join([kopf, trenner, *[zeile] * zeilen])


def zellen_von(block: dict) -> int:
    return len(block["kopf"]) + sum(len(z) for z in block["zeilen"])


def test_grenzen_stehen_fest():
    assert (MAX_SPALTEN, MAX_ZELLEN, MAX_DELEGATES, MAX_LISTE, MAX_ZEICHEN) == (12, 500, 400, 200, 5000)


def test_kleine_tabelle_bleibt_ungekuerzt():
    (b,) = bereite_auf(tabelle(3, 4))
    assert zellen_von(b) == 15 and "gekuerzt" not in b


@pytest.mark.parametrize(("spalten", "zeilen"), [(150, 150), (13, 3), (2, 100_000), (30_000, 1), (12, 1000)])
def test_tabelle_wird_im_modell_gekuerzt(spalten, zeilen):
    import time

    md = tabelle(spalten, zeilen)[:GROSS]
    t0 = time.perf_counter()
    bloecke = bereite_auf(md)
    assert time.perf_counter() - t0 < GRENZE_S
    (b,) = bloecke
    assert b["art"] == "tabelle" and b["gekuerzt"] is True  # Hinweis „gekürzt“ liegt im Modell
    assert len(b["kopf"]) <= MAX_SPALTEN and zellen_von(b) <= MAX_ZELLEN
    assert all(len(z) == len(b["kopf"]) for z in b["zeilen"])


def test_spaltenzahl_wird_abgeschnitten_zeilen_bleiben_gleich_lang():
    (b,) = bereite_auf(tabelle(20, 3))
    assert len(b["kopf"]) == MAX_SPALTEN and [len(z) for z in b["zeilen"]] == [MAX_SPALTEN] * 3 and b["gekuerzt"]


def test_gesamtgrenze_gilt_fuer_alle_tabellen_eines_dokuments():
    md = "\n\n".join([tabelle(12, 40)] * 50)
    bloecke = bereite_auf(md)
    tabellen = [b for b in bloecke if b["art"] == "tabelle"]
    assert sum(zellen_von(b) for b in tabellen) <= MAX_DELEGATES
    assert len(tabellen) < 50 and bloecke[-1]["art"] == "absatz" and "gekürzt" in bloecke[-1]["text"]
    assert delegates(bloecke) <= MAX_DELEGATES


@pytest.mark.zeit
def test_viele_tabellen_bleiben_schnell_und_klein():
    import time

    md = ("a|b\n-|-\n1|2\n\n" * 60_000)[:GROSS]
    t0 = time.perf_counter()
    bloecke = bereite_auf(md)
    assert time.perf_counter() - t0 < GRENZE_S
    assert sum(zellen_von(b) for b in bloecke if b["art"] == "tabelle") <= MAX_DELEGATES


# ── Unsichtbare Zeichen nach Unicode-Kategorie (SEC-F-11) ──────────────────────────────────────────────────────

UNSICHTBAR = [
    "\u061c", "\u2028", "\u2029", "\u00ad", "\u180e", "\u034f", "\ufff9", "\ufffa", "\ufffb",
    "\U000e0001", "\U000e0020", "\U000e0041", "\U000e007f",  # Tag-Zeichen
    "\u200b", "\u200d", "\u202e", "\u2066", "\ufeff", "\u0085", "\x00", "\x7f", "\u115f", "\u3164",
]


@pytest.mark.parametrize("zeichen", UNSICHTBAR, ids=[f"U+{ord(c):04X}" for c in UNSICHTBAR])
def test_unsichtbares_zeichen_wird_entfernt(zeichen):
    assert bereite_auf(f"a{zeichen}b")[0]["text"] == "ab"
    assert bereite_auf(f"## a{zeichen}b")[0]["text"] == "ab"
    assert bereite_auf(f"```\na{zeichen}b\n```")[0]["text"] == "ab"
    assert bereite_auf(f"- a{zeichen}b")[0]["eintraege"] == ["ab"]
    assert bereite_auf(f"k{zeichen}1|k2\n-|-\na{zeichen}b|c")[0]["zeilen"] == [["ab", "c"]]


def test_sichtbare_zeichen_und_umbrueche_bleiben():
    assert bereite_auf("Grüße – 日本語 😀 ñ")[0]["text"] == "Grüße – 日本語 😀 ñ"
    assert bereite_auf("```\na\tb\nc\n```")[0]["text"] == "a\tb\nc"
    assert [b["text"] for b in bereite_auf("a\n\nb")] == ["a", "b"]


@pytest.mark.zeit
def test_filter_ist_schnell_auch_bei_unicode():
    import time

    t0 = time.perf_counter()
    bereite_auf("ä\u200b" * (GROSS // 2))
    assert time.perf_counter() - t0 < GRENZE_S


# ── Gemeinsame Grenze: Blöcke + Listeneinträge + Tabellenzellen (SEC-F-12/-13), Feldlänge (SEC-F-14) ───────────


def delegates(bloecke: list[dict]) -> int:
    n = 0
    for b in bloecke:
        n += 1 + (len(b["eintraege"]) if b["art"] == "liste" else 0)
        if b["art"] == "tabelle":
            n += zellen_von(b)
    return n


def test_liste_ist_auf_200_eintraege_begrenzt():
    (b, hinweis) = bereite_auf("\n".join(f"- {i}" for i in range(50_000)))
    assert len(b["eintraege"]) == MAX_LISTE and b["eintraege"][-1] == str(MAX_LISTE - 1)
    assert hinweis["text"] == "… gekürzt"


def test_listengrenze_greift_auch_bei_fortsetzungszeilen_und_geordneten_listen():
    md = "\n".join(f"{i}. eintrag\n   mehr" for i in range(1, 1000))
    (b, hinweis) = bereite_auf(md)
    assert b["geordnet"] and len(b["eintraege"]) == MAX_LISTE and hinweis["text"] == "… gekürzt"


@pytest.mark.parametrize(
    "md",
    [
        "\n\n".join(["kurz"] * 5000),
        "\n\n".join(["a|b\n-|-\n1|2"] * 5000),
        "\n\n".join(["- x\n- y"] * 5000),
        "\n\n".join(["# h"] * 5000),
        "\n\n".join(["```\nc\n```"] * 5000),
        ("a|b\n-|-\n1|2\n\n" * 22_000)[:GROSS],
    ],
    ids=["absaetze", "tabellen", "listen", "ueberschriften", "code", "tabellen_22000"],
)
def test_gemeinsame_grenze_je_dokument(md):
    import time

    t0 = time.perf_counter()
    bloecke = bereite_auf(md)
    assert time.perf_counter() - t0 < GRENZE_S
    assert delegates(bloecke) <= MAX_DELEGATES
    assert len(bloecke) <= MAX_DELEGATES
    assert [b["text"] for b in bloecke if b["art"] == "absatz" and b["text"] == "… gekürzt"] == ["… gekürzt"] or any(
        b.get("gekuerzt") for b in bloecke
    )


def test_hinweis_erscheint_genau_einmal():
    bloecke = bereite_auf("\n\n".join(["kurz"] * 5000))
    assert [b["text"] for b in bloecke].count("… gekürzt") == 1 and bloecke[-1]["text"] == "… gekürzt"


def test_kleines_dokument_ohne_hinweis():
    assert all(b["text"] != "… gekürzt" for b in bereite_auf("a\n\nb\n\n- c") if "text" in b)


@pytest.mark.parametrize(
    "md",
    [
        "x" * GROSS,
        "# " + "x" * GROSS,
        "- " + "x" * GROSS,
        "a|b\n-|-\n" + "x" * 100_000 + "|y",
        "```\n" + "x" * GROSS + "\n```",
    ],
    ids=["absatz", "ueberschrift", "listeneintrag", "tabellenzelle", "code"],
)
def test_feldlaenge_ist_begrenzt(md):
    (b,) = bereite_auf(md)
    felder = [b["text"]] if "text" in b else b["eintraege"] if b["art"] == "liste" else [*b["kopf"], *b["zeilen"][0]]
    assert max(len(f) for f in felder) <= MAX_ZEICHEN and any(f.endswith("…") for f in felder)


def test_cache_der_zeichenpruefung_ist_begrenzt():
    from jarvis.anzeige.markdown import _erlaubt

    assert _erlaubt.cache_parameters()["maxsize"] == 4096


def test_formel_in_doppelten_dollarzeichen_wird_eigener_block():
    bloecke = bereite_auf("Text\n\n$$x = \\frac{a}{b}$$\n\nWeiter")
    assert [b["art"] for b in bloecke] == ["absatz", "formel", "absatz"]
    assert bloecke[1]["text"] == "x = \\frac{a}{b}"


def test_formel_ueber_mehrere_zeilen_und_mit_eckigen_klammern():
    (a,) = bereite_auf("$$\nx = 1\n+ 2\n$$")
    (b,) = bereite_auf("\\[ y = 3 \\]")
    assert a == {"art": "formel", "text": "x = 1 + 2"} and b == {"art": "formel", "text": "y = 3"}
