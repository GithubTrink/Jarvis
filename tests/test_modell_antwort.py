"""TASK-018 / SWR-CORE-002, ARCH-003, Auflage A-3: Streaming-Parser und Schema-Prüfung der Modellantwort."""

from __future__ import annotations

import copy
import json

import pytest

from jarvis.model.antwort import (
    Antwort,
    AntwortParser,
    Eskalation,
    Sprechtext,
    Ungueltig,
    pruefe,
    schema,
)

META = {
    "modus": "kurz",
    "thema": "Cronjob",
    "rueckfrage": False,
    "sicherheit": 0.9,
    "eskalation": None,
    "thema_abgeschlossen": True,
    "lokale_aktion": None,
}


def _strom(sprech="Hallo Stefan. Das geht so.", anzeige="## Titel\n- Punkt", meta=None) -> str:
    meta_text = json.dumps(META if meta is None else meta, ensure_ascii=False)
    return f"<sprechtext>{sprech}</sprechtext>\n<anzeige>{anzeige}</anzeige>\n<meta>{meta_text}</meta>"


def _parse(stuecke) -> tuple[list, object]:
    p = AntwortParser()
    ereignisse = []
    for s in stuecke:
        ereignisse += p.fuettere(s)
    return ereignisse, p.ende()


def _sprech(ereignisse) -> str:
    return "".join(e.text for e in ereignisse if isinstance(e, Sprechtext))


# ── Streaming ────────────────────────────────────────────────────────────────────────────


def test_ganze_antwort_in_einem_stueck():
    ereignisse, ergebnis = _parse([_strom()])
    assert _sprech(ereignisse) == "Hallo Stefan. Das geht so."
    assert isinstance(ergebnis, Antwort)
    assert ergebnis.objekt == {"sprechtext": "Hallo Stefan. Das geht so.", "anzeige": "## Titel\n- Punkt", "meta": META}
    assert ergebnis.verworfen == ""


@pytest.mark.parametrize("groesse", [1, 2, 3, 5, 7, 11])
def test_tags_ueber_stueckgrenzen(groesse):
    text = _strom()
    ereignisse, ergebnis = _parse([text[i : i + groesse] for i in range(0, len(text), groesse)])
    assert _sprech(ereignisse) == "Hallo Stefan. Das geht so."
    assert isinstance(ergebnis, Antwort)
    assert ergebnis.objekt["meta"] == META
    assert ergebnis.objekt["anzeige"] == "## Titel\n- Punkt"


def test_sprechtext_kommt_vor_dem_ende_des_abschnitts():
    p = AntwortParser()
    assert p.fuettere("<sprech") == []
    assert p.fuettere("text>Erster Satz. ") == [Sprechtext("Erster Satz. ")]
    # Ein möglicher Anfang der Schlussmarke wird zurückgehalten …
    assert p.fuettere("Zweiter</sprech") == [Sprechtext("Zweiter")]
    # … und nicht als Text ausgegeben.
    assert p.fuettere("text>") == []


def test_kleiner_als_zeichen_im_sprechtext_bleibt_text():
    ereignisse, ergebnis = _parse(
        [
            "<sprechtext>a < b und </spr",
            "x> bleibt</sprechtext><anzeige></anzeige>",
            "<meta>" + json.dumps(META) + "</meta>",
        ]
    )
    assert _sprech(ereignisse) == "a < b und </sprx> bleibt"
    assert isinstance(ergebnis, Antwort)


def test_anzeige_darf_leer_sein():
    _, ergebnis = _parse([_strom(anzeige="")])
    assert isinstance(ergebnis, Antwort)
    assert ergebnis.objekt["anzeige"] == ""


def test_text_ausserhalb_der_abschnitte_wird_verworfen():
    _, ergebnis = _parse(["Vorrede <b>fett</b> ", _strom(), " Nachsatz <x"])
    assert isinstance(ergebnis, Antwort)
    assert "Vorrede" in ergebnis.verworfen
    assert "<b>fett</b>" in ergebnis.verworfen
    assert "Nachsatz <x" in ergebnis.verworfen


def test_eskalationsmarke_vor_dem_sprechtext():
    p = AntwortParser()
    ereignisse = p.fuettere('<eskalation ebene="eb')
    ereignisse += p.fuettere('ene_2" grund="zu komplex"/><sprechtext>nie</sprechtext>')
    assert ereignisse == [Eskalation("ebene_2", "zu komplex")]
    assert p.fuettere("<sprechtext>mehr</sprechtext>") == []
    assert p.ende() == Eskalation("ebene_2", "zu komplex")


def test_eskalationsmarke_nach_dem_sprechtext_wird_verworfen():
    text = _strom().replace("<anzeige>", '<eskalation ebene="ebene_3" grund="x"/><anzeige>')
    ereignisse, ergebnis = _parse([text])
    assert not any(isinstance(e, Eskalation) for e in ereignisse)
    assert isinstance(ergebnis, Antwort)
    assert "eskalation" in ergebnis.verworfen


def test_kaputte_eskalationsmarke_ist_kein_abbruch():
    ereignisse, ergebnis = _parse(['<eskalation ebene="ebene_9" grund="x"/>', _strom()])
    assert not any(isinstance(e, Eskalation) for e in ereignisse)
    assert isinstance(ergebnis, Antwort)


def test_unvollstaendige_eskalationsmarke_am_ende():
    _, ergebnis = _parse(['<eskalation ebene="ebene_2"'])
    assert isinstance(ergebnis, Ungueltig)


def test_ueberlange_eskalationsmarke_wird_verworfen():
    _, ergebnis = _parse(["<eskalation " + "x" * 400, _strom()])
    assert isinstance(ergebnis, Antwort)


# ── Kaputtes oder fremdes meta: verwerfen bzw. als reiner Text behandeln ───────────────────


@pytest.mark.parametrize(
    "meta_text",
    [
        "{kein json",
        "[]",
        '"nur text"',
        json.dumps({**META, "fremd": 1}),
        json.dumps({k: v for k, v in META.items() if k != "modus"}),
        json.dumps({**META, "modus": "befehl"}),
        json.dumps({**META, "lokale_aktion": {"name": "datei_loeschen", "argumente": {}}}),
        json.dumps({**META, "sicherheit": 7}),
    ],
)
def test_kaputtes_oder_fremdes_meta_wird_verworfen_sprechtext_bleibt(meta_text):
    text = f"<sprechtext>Kurz gesagt: ja.</sprechtext><anzeige>lang</anzeige><meta>{meta_text}</meta>"
    ereignisse, ergebnis = _parse([text])
    assert isinstance(ergebnis, Ungueltig)
    assert "meta" in ergebnis.grund
    assert ergebnis.sprechtext == "Kurz gesagt: ja."
    assert _sprech(ereignisse) == "Kurz gesagt: ja."


@pytest.mark.parametrize(
    ("text", "teil"),
    [
        ("<anzeige>a</anzeige><meta>{}</meta>", "sprechtext"),
        ("<sprechtext>a</sprechtext><meta>{}</meta>", "anzeige"),
        ("<sprechtext>a</sprechtext><anzeige>b</anzeige>", "meta"),
        ("<sprechtext>a</sprechtext><anzeige>b</anzeige><meta>{", "meta"),
        ("<sprechtext>a", "sprechtext"),
        ("<sprechtext>a</sprechtext><sprechtext>b</sprechtext><anzeige></anzeige><meta>{}</meta>", "sprechtext"),
    ],
)
def test_fehlende_oder_unvollstaendige_abschnitte(text, teil):
    _, ergebnis = _parse([text])
    assert isinstance(ergebnis, Ungueltig)
    assert teil in ergebnis.grund


def test_leerer_sprechtext_ist_ungueltig():
    _, ergebnis = _parse([_strom(sprech="  ")])
    assert isinstance(ergebnis, Ungueltig)


def test_nur_reiner_text_ohne_abschnitte():
    _, ergebnis = _parse(["Einfach nur Text."])
    assert isinstance(ergebnis, Ungueltig)
    assert ergebnis.sprechtext == ""
    assert ergebnis.verworfen == "Einfach nur Text."


# ── Schema (Auflage A-3) ────────────────────────────────────────────────────────────────


def _mit_aktion(name, argumente) -> dict:
    meta = copy.deepcopy(META)
    meta["lokale_aktion"] = {"name": name, "argumente": argumente}
    return {"sprechtext": "x", "anzeige": "", "meta": meta}


def test_schema_beispiel_ist_gueltig():
    for beispiel in schema()["examples"]:
        assert pruefe(beispiel) == []


def test_a3_datum_traversal_wird_abgewiesen():
    fehler = pruefe(_mit_aktion("verlauf_zeigen", {"zeitraum": "datum", "datum": "../../x"}))
    assert fehler


@pytest.mark.parametrize("datum", ["2026-12-17/../..", "20261217", "2026-12-17T00:00", " 2026-12-17", "2026-12-17\n"])
def test_a3_datum_nur_im_format_jjjj_mm_tt(datum):
    assert pruefe(_mit_aktion("verlauf_zeigen", {"zeitraum": "datum", "datum": datum}))


@pytest.mark.parametrize(
    "datum", ["2026-13-45", "2026-02-30", "2026-00-10", "0000-01-01", "\u0662\u0660\u0662\u0666-12-17"]
)
def test_a3_formatchecker_ist_aktiv(datum):
    # Passt auf das Muster \\d{4}-\\d{2}-\\d{2}, ist aber kein gültiges Datum – nur die Datumsprüfung weist das ab.
    assert pruefe(_mit_aktion("verlauf_zeigen", {"zeitraum": "datum", "datum": datum}))


def test_a3_gueltiges_datum_wird_angenommen():
    assert pruefe(_mit_aktion("verlauf_zeigen", {"zeitraum": "datum", "datum": "2026-02-28"})) == []
    assert pruefe(_mit_aktion("verlauf_zeigen", {"zeitraum": "datum", "datum": "2024-02-29"})) == []


def test_a3_zeitraum_datum_verlangt_datum():
    assert pruefe(_mit_aktion("verlauf_zeigen", {"zeitraum": "datum"}))


def test_a3_verlauf_zeigen_verlangt_zeitraum():
    assert pruefe(_mit_aktion("verlauf_zeigen", {}))
    assert pruefe(_mit_aktion("verlauf_zeigen", {"zeitraum": "gestern"})) == []


def test_a3_verlauf_suchen_verlangt_suchtext():
    assert pruefe(_mit_aktion("verlauf_suchen", {}))
    assert pruefe(_mit_aktion("verlauf_suchen", {"suchtext": ""}))
    assert pruefe(_mit_aktion("verlauf_suchen", {"suchtext": "Cronjob"})) == []
    assert pruefe(_mit_aktion("verlauf_suchen", {"suchtext": "Cronjob", "zeitraum": "woche"})) == []


def test_a3_fremde_argumente_abgewiesen():
    assert pruefe(_mit_aktion("verlauf_zeigen", {"zeitraum": "heute", "pfad": "/etc"}))


def test_modus_schritte_verlangt_schritte():
    obj = {"sprechtext": "x", "anzeige": "", "meta": {**META, "modus": "schritte"}}
    assert pruefe(obj)
    obj["meta"]["schritte"] = [{"nr": 1, "sprechtext": "Erst das.", "anzeige": ""}]
    assert pruefe(obj) == []


# ── TASK-118: datei_schreiben ────────────────────────────────────────────────────────────


def test_datei_schreiben_mit_titel_und_format_ist_gueltig():
    assert pruefe(_mit_aktion("datei_schreiben", {"titel": "Cronjob", "format": "md"})) == []


@pytest.mark.parametrize("argumente", [
    {"format": "md"}, {"titel": "x"}, {"titel": "", "format": "md"}, {"titel": "x" * 81, "format": "md"},
    {"titel": "x", "format": "sh"}, {"titel": "x", "format": "md", "pfad": "/etc/x"},
    {"titel": "x", "format": "md", "inhalt": "boese"},
])
def test_datei_schreiben_verlangt_titel_und_format_und_nimmt_keinen_pfad_oder_inhalt(argumente):
    assert pruefe(_mit_aktion("datei_schreiben", argumente))
