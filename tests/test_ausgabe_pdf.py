"""TASK-127: PDF-Ausgabe über einen kurzlebigen Hilfsprozess (ARCH-051, E-5 P1).

Kein echter Ausgabeordner (``tmp_path``). Der Hilfsprozess wird mit kleinen Fake-Programmen geprüft; wenige
Tests starten den echten Qt-Hilfsprozess mit Plattform ``offscreen`` (läuft ohne Bildschirm).
"""

from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import replace

import pytest

from jarvis.config import lade
from jarvis.core.ausgabe import GESPERRTE_ENDUNGEN, Ausgabe, AusgabeFehler
from jarvis.core.pdf import PdfErzeuger, PdfFehler, bereinige_markdown
from jarvis.sec.schwaerzung import Schwaerzer
from tests.hilfen import SimulierteUhr
from tests.test_dialog import START

KONF = lade().ausgabe
FAKE_PDF = b"%PDF-1.4\nfake\n%%EOF\n"


def _aus(tmp_path, erzeuger=None, **ueber):
    wurzel = tmp_path / "Out"
    wurzel.mkdir(parents=True, exist_ok=True)
    konf = replace(KONF, ordner=str(wurzel), **ueber)
    return Ausgabe(konf, tmp_path / "home", SimulierteUhr(START), Schwaerzer(), pdf_erzeuger=erzeuger), wurzel


def _dateien(wurzel):
    return sorted(p for p in wurzel.rglob("*") if p.is_file())


def _py(code: str) -> list[str]:
    return [sys.executable, "-c", code]


# ── Konfiguration und Positivliste ────────────────────────────────────────────


def test_positivliste_enthaelt_md_und_pdf():
    assert KONF.formate == ("md", "pdf", "csv")  # csv seit DEC-009
    assert KONF.pdf_zeitlimit_s > 0


def test_pdf_wird_mit_endung_pdf_und_dem_ergebnis_des_erzeugers_geschrieben(tmp_path):
    aufrufe = []

    def erzeuger(markdown):
        aufrufe.append(markdown)
        return FAKE_PDF

    a, wurzel = _aus(tmp_path, erzeuger)
    e = a.schreibe("Cronjob einrichten", "pdf", "# Cron\n\nText", "befehl")
    assert e.pfad.suffix == ".pdf" and e.pfad.read_bytes() == FAKE_PDF
    assert "cronjob-einrichten" in e.pfad.name
    assert "Cron" in aufrufe[0] and "Cronjob einrichten" in aufrufe[0]  # Titel steht im Dokument
    assert len(_dateien(wurzel)) == 1


def test_pdf_ist_ohne_eintrag_in_der_positivliste_abgelehnt(tmp_path):
    a, wurzel = _aus(tmp_path, lambda m: FAKE_PDF, formate=("md",))
    with pytest.raises(AusgabeFehler):
        a.schreibe("x", "pdf", "# x", "test")
    assert not _dateien(wurzel)


def test_weitere_harmlose_formate_sind_ueber_die_positivliste_freischaltbar(tmp_path):
    a, wurzel = _aus(tmp_path, lambda m: FAKE_PDF, formate=("md", "pdf", "txt", "csv"))
    t = a.schreibe("Notiz", "txt", "# Notiz\nHallo", "test")
    c = a.schreibe("Tabelle", "csv", "a;b\n1;2", "test")
    assert t.pfad.suffix == ".txt" and "Hallo" in t.pfad.read_text(encoding="utf-8")
    assert c.pfad.suffix == ".csv" and c.pfad.read_text(encoding="utf-8").startswith("a;b")
    assert len(_dateien(wurzel)) == 2


def test_nicht_konfiguriertes_format_wird_abgelehnt_und_aktive_endungen_bleiben_gesperrt(tmp_path):
    a, wurzel = _aus(tmp_path, lambda m: FAKE_PDF, formate=("md", "pdf", "html", "svg", "sh", "py", "js", "exe"))
    for fmt in ("txt", "csv", "html", "svg", "sh", "py", "js", "exe"):
        with pytest.raises(AusgabeFehler):
            a.schreibe("x", fmt, "# x", "test")
    assert not _dateien(wurzel)
    assert {"sh", "py", "html", "js", "exe", "svg"} <= GESPERRTE_ENDUNGEN


def test_txt_wird_vor_dem_schreiben_geschwaerzt(tmp_path):
    wurzel = tmp_path / "Out"
    wurzel.mkdir()
    schwaerzer = Schwaerzer()
    geheim = "geheimwert" + "-" + "abc123xyz"
    schwaerzer.registriere(geheim)
    a = Ausgabe(replace(KONF, ordner=str(wurzel), formate=("md", "txt")), tmp_path / "h", SimulierteUhr(START),
                schwaerzer)
    e = a.schreibe("Notiz", "txt", f"Schluessel {geheim}", "test")
    assert geheim not in e.pfad.read_text(encoding="utf-8")


def test_befehl_pdf_schreibt_ein_pdf_ohne_modellaufruf(tmp_path):
    from tests.fakes import Antwort
    from tests.test_ausgabe import _dateien as dateien_von
    from tests.test_ausgabe import _frage
    from tests.test_orchestrator import bauen, meta

    a, wurzel = _aus(tmp_path, lambda m: FAKE_PDF, immer_erlaubt=True)
    o, fake, _, befehle = bauen(Antwort(
        "<sprechtext>Das geht so. Details stehen auf dem Bildschirm.</sprechtext>"
        f"<anzeige>## Backup einrichten\nrsync -a</anzeige><meta>{meta()}</meta>"), ausgabe=a)
    _frage(o, "Wie richte ich ein Backup ein?")
    befehle.melde_langfassung("a1", "## Backup einrichten\nrsync -a")
    aufrufe = fake.aufrufe
    gesprochen = " ".join(_frage(o, "Jarvis, schreib mir das als PDF"))
    assert fake.aufrufe == aufrufe
    dateien = dateien_von(wurzel)
    assert len(dateien) == 1 and dateien[0].suffix == ".pdf" and dateien[0].read_bytes() == FAKE_PDF
    assert "Gespeichert als" in gesprochen


def test_code_mit_unterschiedlich_langen_backtick_folgen_wird_nicht_gepaart():
    # „``“ ohne gleich lange Schließfolge ist kein Code; das rohe HTML dazwischen darf nicht durchrutschen
    ergebnis = bereinige_markdown("x `` <img src=x onerror=1> ` y")
    assert "<img" not in ergebnis
    assert "`` a ``" in bereinige_markdown("`` a `` und <b>fett</b>")
    assert "<b>" not in bereinige_markdown("`` a `` und <b>fett</b>")


# ── Regeln aus TASK-118 gelten unverändert ────────────────────────────────────


def test_pdf_nur_neue_dateien_mit_nummer_bei_gleichem_namen(tmp_path):
    a, wurzel = _aus(tmp_path, lambda m: FAKE_PDF)
    e1 = a.schreibe("x", "pdf", "# x", "test")
    e2 = a.schreibe("x", "pdf", "# x", "test")
    assert e1.pfad != e2.pfad and e2.pfad.name.endswith("-2.pdf")
    assert len(_dateien(wurzel)) == 2


def test_pdf_schwaerzer_laeuft_vor_der_umwandlung(tmp_path):
    erhalten = []
    schwaerzer = Schwaerzer()
    schwaerzer.registriere("geheimwert-1234567890")
    wurzel = tmp_path / "Out"
    wurzel.mkdir()
    a = Ausgabe(replace(KONF, ordner=str(wurzel)), tmp_path / "h", SimulierteUhr(START), schwaerzer,
                pdf_erzeuger=lambda m: erhalten.append(m) or FAKE_PDF)
    a.schreibe("x", "pdf", "Schlüssel geheimwert-1234567890 hier", "test")
    assert "geheimwert-1234567890" not in erhalten[0]


def test_pdf_journal_ohne_inhalt_mit_format_pdf(tmp_path):
    a, _ = _aus(tmp_path, lambda m: FAKE_PDF)
    a.schreibe("Titel", "pdf", "# streng vertrauliche Zeile", "modell")
    zeile = (tmp_path / "home" / "ausgabe" / "journal.jsonl").read_text(encoding="utf-8")
    eintrag = json.loads(zeile.splitlines()[-1])
    assert eintrag["format"] == "pdf" and eintrag["quelle"] == "modell" and eintrag["bytes"] == len(FAKE_PDF)
    assert "vertraulich" not in zeile


def test_pdf_verknuepfung_als_monatsordner_wird_abgelehnt(tmp_path):
    a, wurzel = _aus(tmp_path, lambda m: FAKE_PDF)
    ziel = tmp_path / "fremd"
    ziel.mkdir()
    heute = SimulierteUhr(START).jetzt()
    os.symlink(ziel, wurzel / f"{heute:%Y-%m}")
    with pytest.raises(AusgabeFehler):
        a.schreibe("x", "pdf", "# x", "test")
    assert not list(ziel.iterdir())


def test_pdf_grenze_max_bytes_gilt_fuer_das_pdf(tmp_path):
    a, wurzel = _aus(tmp_path, lambda m: FAKE_PDF, max_bytes=5)
    with pytest.raises(AusgabeFehler):
        a.schreibe("x", "pdf", "# x", "test")
    assert not _dateien(wurzel)


def test_pdf_fehler_des_hilfsprozesses_ist_verstaendlich_und_laesst_keine_datei_zurueck(tmp_path):
    def kaputt(markdown):
        raise PdfFehler("Absturz")

    a, wurzel = _aus(tmp_path, kaputt, formate=("pdf",))  # ohne md in der Positivliste: kein Ersatz (DEC-008)
    with pytest.raises(AusgabeFehler) as fehler:
        a.schreibe("x", "pdf", "# x", "test")
    assert "PDF" in fehler.value.meldung and "nichts gespeichert" in fehler.value.meldung
    assert not _dateien(wurzel)
    assert not (tmp_path / "home" / "ausgabe" / "journal.jsonl").exists()


# ── Hilfsprozess (Fake-Programme) ─────────────────────────────────────────────


def test_hilfsprozess_liefert_pdf_ueber_stdout():
    code = "import sys; sys.stdin.buffer.read(); sys.stdout.buffer.write(b'%PDF-1.4 ok')"
    assert PdfErzeuger(befehl=_py(code))("# x").startswith(b"%PDF-")


@pytest.mark.parametrize("code", [
    "import sys; sys.exit(3)",                                      # Absturz
    "import sys; sys.stdout.buffer.write(b'kein pdf')",             # ungültige Ausgabe
    "import sys; sys.stdout.buffer.write(b'%PDF-1'); sys.exit(1)",  # Fehlercode trotz Ausgabe
])
def test_hilfsprozess_fehler_werden_zu_pdffehler(code):
    with pytest.raises(PdfFehler):
        PdfErzeuger(befehl=_py(code))("# x")


def test_hilfsprozess_wird_nach_dem_zeitlimit_beendet(tmp_path):
    marke = tmp_path / "pid"
    code = f"import os, time; open({str(marke)!r}, 'w').write(str(os.getpid())); time.sleep(30)"
    start = time.monotonic()
    with pytest.raises(PdfFehler):
        PdfErzeuger(zeitlimit_s=1.0, befehl=_py(code))("# x")
    assert time.monotonic() - start < 10
    pid = int(marke.read_text())
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_hilfsprozess_bekommt_keine_schluessel_und_nur_die_minimalumgebung(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "geheim-nicht-weitergeben")
    monkeypatch.setenv("OPENROUTER_API_KEY", "geheim-nicht-weitergeben")
    monkeypatch.setenv("MEIN_ANDERER_WERT", "x")
    ziel = tmp_path / "umgebung.json"
    code = ("import os, sys, json; sys.stdin.buffer.read(); "
            f"open({str(ziel)!r}, 'w').write(json.dumps(sorted(os.environ))); sys.stdout.buffer.write(b'%PDF-1.4')")
    PdfErzeuger(befehl=_py(code))("# x")
    namen = json.loads(ziel.read_text())
    assert "ANTHROPIC_API_KEY" not in namen and "OPENROUTER_API_KEY" not in namen and "MEIN_ANDERER_WERT" not in namen
    assert "QT_QPA_PLATFORM" in namen


def test_hilfsprozess_nicht_startbar_ist_pdffehler():
    with pytest.raises(PdfFehler):
        PdfErzeuger(befehl=["/nicht/vorhanden/programm"])("# x")


# ── Keine aktiven Inhalte ─────────────────────────────────────────────────────


def test_bereinigung_entfernt_html_bilder_und_verweise():
    roh = ("<script>alert(1)</script> <b>fett</b> [Link](http://e.example/x) ![Bild](http://i.example/p.png) "
           "<http://auto.example> [Ref][1]\n\n[1]: http://ref.example\n")
    text = bereinige_markdown(roh)
    assert "<script" not in text and "<b>" not in text and "<http" not in text
    assert "http://e.example" not in text and "http://i.example" not in text and "http://ref.example" not in text
    assert "Link" in text and "Bild" in text and "fett" in text


def test_bereinigung_laesst_code_unveraendert():
    roh = "```\n<div>a</div> [x](y)\n```\n\nund `<b>` im Satz"
    assert bereinige_markdown(roh) == roh


def _echt(md: str) -> bytes:
    return PdfErzeuger(zeitlimit_s=60)(md)


def test_echtes_pdf_ohne_verweise_bilder_und_skripte():
    md = ("# Titel\n\n<b>x</b> <img src='http://x/y.png'> <script>a</script> [l](http://e.example) "
          "http://bare.example ![b](http://i.example/p.png)\n")
    pdf = _echt(md)
    assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF")
    for verboten in (b"/URI", b"/Subtype /Link", b"/Subtype /Image", b"/JS", b"/JavaScript", b"/Launch",
                     b"e.example", b"bare.example", b"i.example", b"x/y.png"):  # XMP-Namensräume sind kein Verweis
        assert verboten not in pdf, verboten


def test_echtes_pdf_layoutversuch_tabelle_umlaute_code_seitenumbruch():
    zeilen = "\n\n".join(f"Absatz {i}: Äpfel, Öl und Übung, groß ß – Länge genug für eine Zeile." for i in range(120))
    md = ("# Größenvergleich\n\n| Name | Wert |\n|---|---|\n| Äpfel | 1 |\n| Öl | 2 |\n\n"
          "```\nprint('Grüße')\n```\n\n" + zeilen)
    pdf = _echt(md)
    seiten = pdf.count(b"/Type /Page\n")
    assert seiten >= 2, seiten


def test_echtes_pdf_ueber_ausgabe_mit_hilfsprozess(tmp_path):
    a, wurzel = _aus(tmp_path, PdfErzeuger(zeitlimit_s=60))
    e = a.schreibe("Größe über Äpfel", "pdf", "# Größe\n\n| a | b |\n|---|---|\n| 1 | 2 |\n", "befehl")
    assert e.pfad.suffix == ".pdf" and e.pfad.read_bytes().startswith(b"%PDF-")
    assert not [p for p in _dateien(wurzel) if p.name.startswith(".teil")]


def test_aktion_datei_schreiben_mit_format_pdf_legt_ein_pdf_ab(tmp_path):
    from tests.test_ausgabe import _antwort, _bau, _frage

    o, _, _, wurzel, _, a = _bau(tmp_path, _antwort(fmt="pdf"))
    a._pdf = lambda markdown: FAKE_PDF
    gesprochen = " ".join(_frage(o, "Mach daraus ein PDF"))
    dateien = _dateien(wurzel)
    assert len(dateien) == 1 and dateien[0].suffix == ".pdf"
    assert "Gespeichert als" in gesprochen


def test_aktion_pdf_fehler_wird_gesprochen_und_nichts_gespeichert(tmp_path):
    from tests.test_ausgabe import _antwort, _bau, _frage

    def kaputt(markdown):
        raise PdfFehler("Absturz")

    o, _, _, wurzel, _, a = _bau(tmp_path, _antwort(fmt="pdf"))
    a._pdf = kaputt
    a._konf = replace(a._konf, formate=("pdf",))  # ohne md in der Positivliste: kein Ersatz (DEC-008)
    gesprochen = " ".join(_frage(o, "Mach daraus ein PDF"))
    assert not _dateien(wurzel)
    assert "nichts gespeichert" in gesprochen
