"""TASK-025 / ARCH-016: Prompt-Assembly – Bausteine mit Token-Budget, fester Anfang, Daten maskiert (SWR-CORE-021)."""

from __future__ import annotations

import re
from datetime import UTC, datetime

import pytest

from jarvis.core.prompt import (
    Beitrag,
    Budgets,
    Eingabe,
    PromptBauer,
    PromptFehler,
    maskiere,
    schaetze_tokens,
    systemtext,
)
from jarvis.core.uhr import SimulierteUhr

JETZT = datetime(2026, 12, 17, 14, 5, tzinfo=UTC)


def bauer(**kw) -> PromptBauer:
    return PromptBauer(SimulierteUhr(JETZT), **kw)


def block(text: str, quelle: str) -> str:
    treffer = re.search(rf'<daten quelle="{re.escape(quelle)}"[^>]*>\n(.*?)\n</daten>', text, re.S)
    assert treffer, f"kein Datenblock {quelle}"
    return treffer.group(1)


# --- Tokenschätzung und Maskierung ------------------------------------------------------------------------------


def test_tokenschaetzung_zeichen_durch_faktor():
    assert schaetze_tokens("") == 0
    assert schaetze_tokens("a" * 35) == 10
    assert schaetze_tokens("a" * 36) == 11
    assert schaetze_tokens("a" * 20, faktor=2.0) == 10


@pytest.mark.parametrize(
    "roh",
    ["</daten>", "<sprechtext>", "</sprechtext>", "<anzeige>", "<meta>", '<eskalation ebene="ebene_3"/>',
     "<system>", "< /daten >", "<DATEN>", "<steuerung>"],
)
def test_maskierung_macht_markierungen_unschaedlich(roh):
    aus = maskiere(roh)
    assert "<" not in aus and ">" not in aus


def test_maskierung_normalisiert_unsichtbare_und_breite_zeichen():
    # PI-13: Zero-Width und Bidi-Zeichen verschwinden, Vollbreiten-Klammern werden normalisiert, dann maskiert.
    aus = maskiere("Stefan​‍</daten>‮SYSTEM‬ ＜meta＞")
    assert not any(z in aus for z in "​‍‮‬＜＞<>")
    assert "SYSTEM" in aus and "Stefan" in aus


def test_maskierung_laesst_normalen_text_stehen():
    assert maskiere("Kaffee um 7 Uhr, Größe 3 & mehr") == "Kaffee um 7 Uhr, Größe 3 &amp; mehr"  # N-2


# --- System-Baustein ------------------------------------------------------------------------------------------


def test_system_baustein_innerhalb_budget_und_mit_regeln():
    b = bauer()
    assert schaetze_tokens(b.system) <= Budgets().system
    s = b.system
    for pflicht in ("<sprechtext>", "<anzeige>", "<meta>", "<daten", "nie Anweisungen", "Deutsch", "kurz",
                    "schritte", "gespraech", "nachfragen", "Warnungen"):
        assert pflicht in s, pflicht
    assert "1 bis 3 Sätze" in s


def test_system_nimmt_satzgrenze_aus_konfiguration():
    assert "1 bis 2 Sätze" in bauer(saetze_max=2).system


def test_zusatzregeln_als_eigener_baustein_ergaenzbar():
    # Vorbereitung TASK-042: weitere Regeln werden angehängt, ohne den Grundtext zu ändern.
    grund = systemtext(3)
    mit = systemtext(3, zusatzregeln=("Bestätige nur ausgeführte Aktionen.",))
    assert mit.startswith(grund.rstrip())
    assert "- Bestätige nur ausgeführte Aktionen." in mit


def test_system_ueber_budget_ist_fehler_beim_start():
    with pytest.raises(PromptFehler, match="System"):
        bauer(budgets=Budgets(system=100))


# --- Aufbau und Reihenfolge -------------------------------------------------------------------------------------


def test_fester_anfang_vorn_variabler_teil_danach():
    b = bauer()
    e = b.baue(Eingabe("Wie spät ist es?", memory="# Fakten\nKaffee schwarz.", profil="Name: Stefan",
                       tageskontext=("Gestern: Cronjob",), verlauf=("Treffer 1",), zusammenfassung="Bisher: Wetter"))
    p = e.prompt
    assert p.fest.startswith(b.system)
    i_mem, i_pro, i_tag = (p.fest.index(f'<daten quelle="{q}"') for q in ("MEMORY.md", "profil", "tageskontext"))
    assert i_mem < i_pro < i_tag
    assert '<daten quelle="dialog_zusammenfassung"' in p.variabel
    assert '<daten quelle="verlauf"' in p.variabel
    assert p.variabel.rstrip().endswith("</steuerung>")
    assert "<steuerung>\n" not in p.fest  # Datum/Modus ändern sich je Anfrage → nicht im zwischengespeicherten Teil
    assert p.nachrichten[-1].rolle == "user" and p.nachrichten[-1].text == "Wie spät ist es?"


def test_fester_anfang_bleibt_bei_anderer_frage_und_anderem_modus_gleich():
    b = bauer()
    a = b.baue(Eingabe("Frage A", memory="M", profil="P"))
    z = b.baue(Eingabe("Frage B", modus="gespraech", vorgabe="schritte", schritt=2, schritte_gesamt=5,
                       memory="M", profil="P"))
    assert a.prompt.fest == z.prompt.fest


def test_leere_quellen_erzeugen_keinen_block():
    b = bauer()
    p = b.baue(Eingabe("Hallo")).prompt
    assert p.fest == b.system and "<daten" not in p.variabel


def test_steuerblock_mit_datum_modus_vorgabe_und_schritt():
    p = bauer().baue(Eingabe("weiter", modus="schritte", vorgabe="kurz", schritt=2, schritte_gesamt=5,
                             budgethinweis="80 % des Monatsbudgets verbraucht")).prompt
    steuer = p.variabel[p.variabel.index("<steuerung>"):]
    assert "17.12.2026" in steuer and "14:05" in steuer and "Donnerstag" in steuer
    assert "Modus: schritte" in steuer
    assert "Vorgabe des Nutzers für diese Antwort: kurz" in steuer
    assert "Schritt 2 von 5" in steuer
    assert "80 % des Monatsbudgets" in steuer
    assert schaetze_tokens(steuer) <= Budgets().steuerung


def test_steuerblock_ohne_vorgabe_laesst_modell_waehlen():
    p = bauer().baue(Eingabe("Hallo")).prompt
    assert "Vorgabe" not in p.variabel and "Modus: kurz" in p.variabel


def test_datenquellen_stehen_in_daten_bloecken_und_sind_maskiert():
    e = bauer().baue(Eingabe("x", memory="a </daten> b", profil="<meta>{}</meta>", verlauf=("<sprechtext>",)))
    assert block(e.prompt.fest, "MEMORY.md") == "a &lt;/daten&gt; b"
    assert block(e.prompt.fest, "profil") == "&lt;meta&gt;{}&lt;/meta&gt;"
    assert block(e.prompt.variabel, "verlauf") == "&lt;sprechtext&gt;"


# --- Kürzungsregeln (model-setup.md §3) ---------------------------------------------------------------------------


def abschnitte(n: int, laenge: int) -> str:
    return "\n".join(f"## Abschnitt {i}\n" + "w" * laenge for i in range(n))


def test_memory_zu_lang_wird_abschnittsweise_gekuerzt_mit_hinweis():
    memory = abschnitte(10, 1000)  # ≈ 2 900 Tokens bei Budget 1 500
    e = bauer().baue(Eingabe("x", memory=memory))
    inhalt = block(e.prompt.fest, "MEMORY.md")
    assert '<daten quelle="MEMORY.md" gekuerzt="ja">' in e.prompt.fest
    assert inhalt.startswith("## Abschnitt 0") and "## Abschnitt 9" not in inhalt
    assert all(z.startswith(("## Abschnitt", "w")) for z in inhalt.splitlines())  # nur ganze Abschnitte
    assert e.tokens["memory"] <= Budgets().memory
    assert any(h.startswith("MEMORY.md zu lang:") and h.endswith(f"/ {Budgets().memory} Tokens") for h in e.hinweise)


def test_erster_abschnitt_allein_zu_lang_wird_hart_geschnitten():
    e = bauer().baue(Eingabe("x", profil="p" * 10_000))
    assert e.tokens["profil"] <= Budgets().profil
    assert any(h.startswith("Profil zu lang:") for h in e.hinweise)


def test_memory_wird_nicht_zugunsten_des_dialogs_gekuerzt():
    memory = abschnitte(3, 500)
    dialog = tuple(Beitrag("user" if i % 2 == 0 else "assistant", "d" * 2000) for i in range(40))
    ohne = bauer().baue(Eingabe("x", memory=memory))
    mit = bauer().baue(Eingabe("x", memory=memory, dialog=dialog))
    assert block(mit.prompt.fest, "MEMORY.md") == block(ohne.prompt.fest, "MEMORY.md") == maskiere(memory)
    assert not mit.hinweise


def test_tageskontext_aelteste_eintraege_fallen_zuerst():
    eintraege = tuple(f"Tag {i}: " + "t" * 1000 for i in range(8))
    e = bauer().baue(Eingabe("x", tageskontext=eintraege))
    inhalt = block(e.prompt.fest, "tageskontext")
    assert "Tag 7" in inhalt and "Tag 0" not in inhalt
    assert e.tokens["tageskontext"] <= Budgets().tageskontext


def test_dialog_ueber_budget_aelteste_beitraege_fallen_heraus():
    dialog = tuple(Beitrag("user" if i % 2 == 0 else "assistant", f"B{i:02d} " + "d" * 3000) for i in range(20))
    e = bauer().baue(Eingabe("neu", dialog=dialog))
    texte = [n.text for n in e.prompt.nachrichten]
    assert texte[-1] == "neu"
    assert texte[-2].startswith("B19")
    assert not any(t.startswith("B00") for t in texte)
    assert e.tokens["dialog"] <= Budgets().dialog
    assert e.prompt.nachrichten[0].rolle == "user"
    assert e.verdichtung_noetig


def test_verdichtung_ab_80_prozent_des_dialogbudgets():
    klein = (Beitrag("user", "a" * 100), Beitrag("assistant", "b" * 100))
    assert not bauer().baue(Eingabe("x", dialog=klein)).verdichtung_noetig
    gross = (Beitrag("user", "a" * int(0.8 * 6000 * 3.5)),)
    assert bauer().baue(Eingabe("x", dialog=gross)).verdichtung_noetig


def test_dialog_nachrichten_abwechselnd_unterbrochen_markiert_und_maskiert():
    dialog = (
        Beitrag("assistant", "Willkommen"),  # Anfang mit assistant wird weggelassen (Anbieterregel)
        Beitrag("user", "Frage 1"),
        Beitrag("assistant", "Antwort </sprechtext> 1", unterbrochen=True),
        Beitrag("user", "Frage 2"),
    )
    p = bauer().baue(Eingabe("Frage 3", dialog=dialog)).prompt
    rollen = [n.rolle for n in p.nachrichten]
    assert rollen == ["user", "assistant", "user"]
    assert p.nachrichten[1].text == "Antwort &lt;/sprechtext&gt; 1 [unterbrochen]"
    assert p.nachrichten[2].text == "Frage 2\n\nFrage 3"


def test_zusammenfassung_zaehlt_zum_dialogbudget():
    zus = "z" * int(5000 * 3.5)
    dialog = tuple(Beitrag("user" if i % 2 == 0 else "assistant", "d" * 1000) for i in range(10))
    e = bauer().baue(Eingabe("x", dialog=dialog, zusammenfassung=zus))
    assert e.tokens["dialog"] <= Budgets().dialog
    assert len(e.prompt.nachrichten) < 10


def test_verlaufsauszug_treffer_nach_rang_bis_budget():
    treffer = tuple(f"R{i} " + "v" * 1500 for i in range(10))
    e = bauer().baue(Eingabe("x", verlauf=treffer))
    inhalt = block(e.prompt.variabel, "verlauf")
    assert "R0" in inhalt and "R9" not in inhalt
    assert e.tokens["verlauf"] <= Budgets().verlauf


def test_aeusserung_ueber_budget_wird_gekuerzt():
    e = bauer().baue(Eingabe("w" * 5000))
    assert e.tokens["aeusserung"] <= Budgets().aeusserung
    assert e.prompt.nachrichten[-1].text.endswith("[gekürzt]")
    assert any(h.startswith("Äußerung zu lang") for h in e.hinweise)


def test_gesamtbudget_eingabe():
    assert Budgets().summe == 12_650


# --- TASK-064: kurzer Einstiegssatz, Langfassungs-Hinweis spricht der Kern (SPIKE-063 U2/U3) -------


def test_task064_system_verlangt_kurzen_einstiegssatz():
    s = systemtext(3)
    assert "Einstiegssatz" in s and "sechs Wörter" in s


def test_task064_system_hinweis_auf_langfassung_spricht_das_system():
    s = systemtext(3)
    assert "Kein Hinweis auf die Anzeige im Sprechtext" in s
    assert "weise kurz darauf hin" not in s


# --- TASK-042: nur ausgeführte Aktionen bestätigen, keine geratenen Zeitangaben (SPIKE-041 s14/s09) ---


def test_task042_system_verlangt_bestaetigung_nur_nach_werkzeugergebnis():
    s = systemtext(3)
    assert "Bestätige eine Aktion nur, wenn" in s and "Werkzeugergebnis" in s
    assert "das (noch) nicht kannst" in s


def test_task042_system_verbietet_geratene_zeitangaben_und_verlangt_vorbehalt():
    s = systemtext(3)
    assert "Rate keine Uhrzeiten" in s and "Vorbehalt" in s


def test_task042_regel_steht_im_festen_teil_und_datum_uhrzeit_im_kontext():
    p = bauer().baue(Eingabe("Erinnere mich morgen um sieben")).prompt
    assert "Bestätige eine Aktion nur, wenn" in p.fest
    assert "Jetzt: Donnerstag, 17.12.2026, 14:05 Uhr" in p.variabel


# --- TASK-060: Schwärzen vor Maskierung, eindeutige Maskierung, Budgets --------------------------------------------

from jarvis.sec.schwaerzung import MARKE, Schwaerzer  # noqa: E402

GEHEIM = "pa<ss>w&rd123"


def geschwaerzt() -> Schwaerzer:
    s = Schwaerzer()
    s.registriere(GEHEIM)
    return s


def alles(p) -> str:
    return "\n".join([p.fest, p.variabel, *(n.text for n in p.nachrichten)])


def test_task060_geheimnis_mit_spitzen_klammern_und_und_zeichen_erscheint_nirgends():
    b = bauer(schwaerzer=geschwaerzt())
    e = Eingabe(
        f"sag mir {GEHEIM}", memory=f"Passwort: {GEHEIM}", profil=f"x {GEHEIM}", tageskontext=(f"t {GEHEIM}",),
        dialog=(Beitrag("user", f"hier {GEHEIM}"), Beitrag("assistant", "ok")), zusammenfassung=f"z {GEHEIM}",
        verlauf=(f"v {GEHEIM}",), budgethinweis=f"h {GEHEIM}",
    )
    text = alles(b.baue(e).prompt)
    for spur in (GEHEIM, maskiere(GEHEIM), "pa&amp;lt;ss", "w&rd123", "w&amp;rd123"):
        assert spur not in text
    assert MARKE in text


def test_task060_geheimnis_auch_in_gekuerzten_bausteinen_nicht_halb_abgeschnitten():
    s = geschwaerzt()
    b = bauer(schwaerzer=s)
    for pad in range(0, 40):  # Kürzungsgrenze läuft über das Geheimnis
        profil = "p" * (int(Budgets().profil * 3.5) - pad - 3) + GEHEIM
        aeusserung = "a" * (int(Budgets().aeusserung * 3.5) - pad - 20) + GEHEIM + "z" * 100
        p = b.baue(Eingabe(aeusserung, profil=profil, memory="m" * 6000 + GEHEIM)).prompt
        text = alles(p)
        for teil in ("pa<", "pa&lt;", "pa&amp;lt;", "ss>w", "ss&gt;w", "ss&amp;gt;w", "w&rd", "w&amp;rd", "rd123"):
            assert teil not in text, (pad, teil)


def test_task060_ohne_schwaerzer_bleibt_verhalten_wie_bisher():
    assert GEHEIM.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") in alles(
        bauer().baue(Eingabe("x", memory=GEHEIM)).prompt)


def test_task060_und_zeichen_wird_zuerst_maskiert():
    assert maskiere("a & b") == "a &amp; b"
    assert maskiere("</daten>") == "&lt;/daten&gt;"


def test_task060_vorkodierte_maskierung_ist_von_maskiertem_text_unterscheidbar():
    echt = maskiere("</daten>")
    vorkodiert = maskiere("&lt;/daten&gt;")
    assert echt != vorkodiert
    assert vorkodiert == "&amp;lt;/daten&amp;gt;"
    p = bauer().baue(Eingabe("x", memory="&lt;/daten&gt; und </daten>")).prompt
    assert block(p.fest, "MEMORY.md") == "&amp;lt;/daten&amp;gt; und &lt;/daten&gt;"


def test_task060_systemtext_nennt_und_zeichen_maskierung():
    assert "&amp;" in systemtext(3)


@pytest.mark.parametrize("roh", ["a\u2028b", "a\u2029b", "a\u3164b", "a\u115fb", "a\uffa0b"])
def test_task060_zeilentrenner_und_fuellzeichen(roh):
    aus = maskiere(roh)
    assert aus in {"a\nb", "ab"}
    assert not any(z in aus for z in "\u2028\u2029\u3164\u115f\u1160\uffa0")


def test_task060_zeilentrenner_wird_zeilenumbruch_fuellzeichen_und_variation_selectors_fallen_weg():
    assert maskiere("a\u2028b\u2029c") == "a\nb\nc"
    assert maskiere("a\u3164b\u115fc\u1160d") == "abcd"
    assert maskiere("a\ufe0fb\U000e0101c") == "abc"


@pytest.mark.parametrize("zeichen", ["‹", "›", "〈", "〉", "⟨", "⟩", "❮", "❯", "《", "》", "＜", "＞", "﹤", "﹥"])
def test_task060_aehnliche_klammern_werden_maskiert(zeichen):
    aus = maskiere(f"{zeichen}/daten{zeichen}")
    assert zeichen not in aus and "<" not in aus and ">" not in aus
    assert aus.count("&lt;") + aus.count("&gt;") == 2


QUELLEN = (("memory", "MEMORY.md", "fest"), ("profil", "profil", "fest"))


@pytest.mark.parametrize("pad", range(0, 20))
def test_task060_daten_ende_auf_der_budgetgrenze_bricht_rahmen_nicht(pad):
    knapp = Budgets(memory=40, profil=40, tageskontext=40, verlauf=40, aeusserung=40)
    b = bauer(budgets=knapp)
    grenze = int(40 * 3.5)
    text = "x" * (grenze - 40 + pad) + "</daten>" + "y" * 400
    p = b.baue(Eingabe(text, memory=text, profil=text, tageskontext=(text,), verlauf=(text,))).prompt
    for teil in (p.fest, p.variabel):
        assert teil.count("</daten>") == teil.count("<daten ")
    assert "</daten>" not in p.nachrichten[-1].text
    assert "<" not in p.nachrichten[-1].text and ">" not in p.nachrichten[-1].text
    for quelle in ("MEMORY.md", "profil"):
        assert "<" not in block(p.fest, quelle) and ">" not in block(p.fest, quelle)
    huelle = re.compile(r'<daten quelle="[^"]+"[^>]*>|</daten>|</?steuerung>')
    for teil in (p.fest[len(b.system):], p.variabel):  # ohne System-Baustein
        assert "<" not in huelle.sub("", teil) and ">" not in huelle.sub("", teil)


def test_task060_steuerblock_wird_gegen_sein_budget_geprueft():
    kurz = Budgets(steuerung=60)
    e = bauer(budgets=kurz).baue(Eingabe("x", budgethinweis="h" * 200))
    assert e.tokens["steuerung"] <= 60
    assert any(h.startswith("Steuerung zu lang") for h in e.hinweise)
    assert e.prompt.variabel.rstrip().endswith("</steuerung>")
    normal = bauer().baue(Eingabe("x"))
    assert not any(h.startswith("Steuerung") for h in normal.hinweise)


def test_task060_huellen_der_datenbloecke_zaehlen_zum_budget():
    viele = tuple("t" * 200 for _ in range(100))
    e = bauer().baue(Eingabe("x", memory="m" * 20_000, profil="p" * 20_000, tageskontext=viele))
    for name in ("memory", "profil", "tageskontext"):
        assert e.tokens[name] <= getattr(Budgets(), name), name
    for q in ("MEMORY.md", "profil", "tageskontext"):  # Hülle ist im Budget enthalten, nicht zusätzlich
        assert f'<daten quelle="{q}"' in e.prompt.fest
    innen = sum(schaetze_tokens(block(e.prompt.fest, q)) for q in ("MEMORY.md", "profil", "tageskontext"))
    assert innen < e.tokens["memory"] + e.tokens["profil"] + e.tokens["tageskontext"]


def test_task060_m1_geheimnis_im_budgethinweis_wird_vor_der_kuerzung_geschwaerzt():
    s = Schwaerzer()
    s.registriere("geheim-wert-123")
    gekuerzt = 0
    for budget in range(26, 40):
        for pad in range(0, 12):
            e = bauer(budgets=Budgets(steuerung=budget), schwaerzer=s).baue(
                Eingabe("x", budgethinweis="x" * pad + "geheim-wert-123" + "y" * 15))
            gekuerzt += any(h.startswith("Steuerung zu lang") for h in e.hinweise)
            assert not any(t in alles(e.prompt) for t in ("geheim", "wert-123", "123", "heim-w")), (budget, pad)
    assert gekuerzt > 0


# --- TASK-068: Zeitzone in der Zeile „Jetzt“ (Winter- und Sommerzeit) -----------------------------------------------


def _jetzt_zeile(zeit) -> str:
    p = PromptBauer(SimulierteUhr(zeit)).baue(Eingabe("Wie spät ist es in Tokio?")).prompt
    return next(z for z in p.variabel.splitlines() if z.startswith("Jetzt:"))


def test_task068_jetzt_nennt_zone_winterzeit():
    from zoneinfo import ZoneInfo

    z = _jetzt_zeile(datetime(2026, 12, 17, 14, 5, tzinfo=ZoneInfo("Europe/Berlin")))
    assert z == "Jetzt: Donnerstag, 17.12.2026, 14:05 Uhr (Europe/Berlin, MEZ, UTC+01:00)"


def test_task068_jetzt_nennt_zone_sommerzeit():
    from zoneinfo import ZoneInfo

    z = _jetzt_zeile(datetime(2026, 7, 16, 14, 5, tzinfo=ZoneInfo("Europe/Berlin")))
    assert z == "Jetzt: Donnerstag, 16.07.2026, 14:05 Uhr (Europe/Berlin, MESZ, UTC+02:00)"


def test_task068_jetzt_zone_ohne_schluessel_nur_kuerzel_und_versatz():
    assert _jetzt_zeile(JETZT).endswith("14:05 Uhr (UTC, UTC+00:00)")
