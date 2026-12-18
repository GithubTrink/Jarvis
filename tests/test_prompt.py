"""Prompt-Aufbau: Systemtext, Dialogverlauf als Nachrichtenfolge, Steuerblock."""

from __future__ import annotations

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from jarvis.core.prompt import Beitrag, Eingabe, PromptBauer, systemtext
from tests.hilfen import SimulierteUhr

JETZT = datetime(2026, 12, 17, 14, 5, tzinfo=UTC)


def bauer(zeit: datetime = JETZT, **kw) -> PromptBauer:
    return PromptBauer(SimulierteUhr(zeit), **kw)


def test_system_nimmt_satzgrenze_und_zusatzregeln():
    assert "1 bis 5 Sätzen" in systemtext(5)
    assert "- Immer freundlich" in systemtext(3, ["Immer freundlich"])


def test_system_verlangt_format_einstiegssatz_und_ehrliche_aktionen():
    s = systemtext(3)
    assert "<sprechtext>" in s and "<anzeige>" in s and "<meta>" in s
    assert "Einstiegssatz" in s and "Bestätige eine Aktion nur, wenn" in s and "Rate keine Uhrzeiten" in s


def test_fester_teil_gleich_variabler_teil_mit_zeit_modus_und_vorgabe():
    b = bauer()
    p1 = b.baue(Eingabe("Frage eins")).prompt
    p2 = b.baue(Eingabe("Frage zwei", modus="schritte", vorgabe="kürzer", schritt=2, schritte_gesamt=4)).prompt
    assert p1.fest == p2.fest == b.system  # Cache-Anfang bleibt gleich
    assert "Jetzt: Donnerstag, 17.12.2026, 14:05 Uhr" in p1.variabel and "Modus: kurz" in p1.variabel
    assert "Modus: schritte" in p2.variabel and "Vorgabe des Nutzers für diese Antwort: kürzer" in p2.variabel
    assert "Schritt 2 von 4" in p2.variabel


def test_dialog_wird_zur_nachrichtenfolge_mit_aktueller_frage_zuletzt():
    dialog = [Beitrag("user", "Hallo"), Beitrag("assistant", "Guten Tag.")]
    p = bauer().baue(Eingabe("Und weiter?", dialog=dialog)).prompt
    assert [(n.rolle, n.text) for n in p.nachrichten] == [
        ("user", "Hallo"), ("assistant", "Guten Tag."), ("user", "Und weiter?")]


def test_verlauf_beginnt_mit_nutzernachricht_und_gleiche_rollen_werden_zusammengefuehrt():
    dialog = [Beitrag("assistant", "Rest"), Beitrag("user", "a"), Beitrag("user", "b")]
    p = bauer().baue(Eingabe("c", dialog=dialog)).prompt
    assert [(n.rolle, n.text) for n in p.nachrichten] == [("user", "a\n\nb\n\nc")]


def test_zone_wird_genannt():
    winter = bauer(datetime(2026, 12, 17, 14, 5, tzinfo=ZoneInfo("Europe/Berlin"))).baue(Eingabe("x")).prompt
    assert "(Europe/Berlin, MEZ, UTC+01:00)" in winter.variabel
    sommer = bauer(datetime(2026, 7, 16, 14, 5, tzinfo=ZoneInfo("Europe/Berlin"))).baue(Eingabe("x")).prompt
    assert "(Europe/Berlin, MESZ, UTC+02:00)" in sommer.variabel
    assert "(UTC, UTC+00:00)" in bauer().baue(Eingabe("x")).prompt.variabel
