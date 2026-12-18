"""TASK-033: Markdown-Aufbereitung im Python-Teil (SWR-UI-003) – Blockmodell ohne HTML, ohne Links, ohne Ressourcen."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from jarvis.anzeige.markdown import MAX_BLOECKE, bereite_auf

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
