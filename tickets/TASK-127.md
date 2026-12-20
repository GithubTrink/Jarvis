---
id: TASK-127
type: TASK
title: "Stufe 1a: Dateiausgabe PDF über Hilfsprozess; weitere Formate auf Wunsch"
level: B
parent: EPIC-110
depends_on: [TASK-118]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-17 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-17)" }
---

## Beschreibung
- **Ziel:** Dateiausgabe PDF über Hilfsprozess; weitere Formate auf Wunsch
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-17), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** E-5
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Die Aktion `datei_schreiben` und der Befehl akzeptieren `format = pdf` (Schema erlaubt es bereits, TASK-118); die Positivliste in `ausgabe.yaml` enthält danach `md` und `pdf` (Test)
- [ ] PDF entsteht in einem **kurzlebigen Hilfsprozess** (Markdown → `QTextDocument` → `QPdfWriter`, Plattform `offscreen`, keine neue Abhängigkeit, E-5 Option P1, PO 2026-12-19 angenommen); der Hilfsprozess bekommt keine Schlüssel und keine Umgebung außer der Minimalumgebung (`sec/umgebung.py`), hat ein Zeitlimit und wird bei Zeitüberschreitung beendet (Tests mit Fake-Hilfsprozess)
- [ ] Kein HTML aus dem Modell, keine Bilder, keine externen Verweise im PDF (gleiche Regeln wie in der Anzeige); aktive Inhalte sind ausgeschlossen (Test mit eingebettetem HTML/Link)
- [x] Layout nach den ersten Dateien bewerten (PO 2026-12-19): Versuch mit Tabellen, Umlauten, Code, Seitenumbruch; Bericht oder Notiz im Ticket mit Beispiel-PDF (synthetischer Inhalt) – ob das Schriftbild reicht, entscheidet der PO
- [ ] Dieselben Regeln wie TASK-118 gelten unverändert für PDF: Namensbildung, nur neue Dateien (`O_EXCL`), Verknüpfungen abgelehnt, atomar, Schwärzer vor der Umwandlung, Journal ohne Inhalt, Erlaubnis „immer“; Fehler des Hilfsprozesses führen zu einer verständlichen Meldung und lassen keine Teildatei zurück (Test)
- [ ] Weitere Formate (`txt`, `csv`, …) nur über die Positivliste in der Konfiguration; ausführbare und aktive Endungen (`sh, py, html, js, exe, svg`) bleiben gesperrt, auch bei geänderter Konfiguration (Test); SVG bleibt TASK-138
- [ ] Tests ohne echten Ausgabeordner (nur `tmp_path`), die Qt-Tests laufen auf dem virtuellen Desktop (offscreen/xvfb); Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).

## Nachweise (2026-12-19)
Tests: `tests/test_ausgabe_pdf.py` (24), angepasst `tests/test_ausgabe.py` (Vorgabe `formate = (md, pdf)`; „pdf wird abgelehnt“ ersetzt durch „txt wird abgelehnt“, da PDF jetzt erlaubt ist).
1. Positivliste/Aktion/Befehl: `test_positivliste_enthaelt_md_und_pdf`, `test_pdf_wird_mit_endung_pdf_und_dem_ergebnis_des_erzeugers_geschrieben`, `test_pdf_ist_ohne_eintrag_in_der_positivliste_abgelehnt`, `test_aktion_datei_schreiben_mit_format_pdf_legt_ein_pdf_ab`.
2. Hilfsprozess (`jarvis.core.pdf` / `pdf_hilfe`, Markdown → `QTextDocument` → `QPdfWriter`, offscreen, über `sec/umgebung.starte`): `test_hilfsprozess_liefert_pdf_ueber_stdout`, `test_hilfsprozess_fehler_werden_zu_pdffehler`, `test_hilfsprozess_wird_nach_dem_zeitlimit_beendet`, `test_hilfsprozess_bekommt_keine_schluessel_und_nur_die_minimalumgebung`, `test_hilfsprozess_nicht_startbar_ist_pdffehler`, `test_echtes_pdf_ueber_ausgabe_mit_hilfsprozess`.
3. Keine aktiven Inhalte: `test_bereinigung_entfernt_html_bilder_und_verweise`, `test_bereinigung_laesst_code_unveraendert`, `test_echtes_pdf_ohne_verweise_bilder_und_skripte` (kein `/URI`, `/Link`, `/Subtype /Image`, `/JS`). Befund: Qt wertet rohes HTML im Markdown aus und legt für Adressen Verweise an – deshalb Bereinigung vor dem Hilfsprozess und Ankerentfernung im Hilfsprozess.
4. Layout: `test_echtes_pdf_layoutversuch_tabelle_umlaute_code_seitenumbruch` (Tabelle, Umlaute, Code, ≥ 2 Seiten); Beispiel (synthetisch) `reports/evidence/TASK-127/beispiel.pdf`. Eindruck: Tabellen mit Rahmen, Umlaute und Überschriften sauber, Code nichtproportional ohne Hintergrund, Seitenzahl unten. **Ob das Schriftbild reicht, entscheidet der PO.**
5. Regeln wie TASK-118: `test_pdf_nur_neue_dateien_mit_nummer_bei_gleichem_namen`, `test_pdf_schwaerzer_laeuft_vor_der_umwandlung`, `test_pdf_journal_ohne_inhalt_mit_format_pdf`, `test_pdf_verknuepfung_als_monatsordner_wird_abgelehnt`, `test_pdf_grenze_max_bytes_gilt_fuer_das_pdf`, `test_pdf_fehler_des_hilfsprozesses_ist_verstaendlich_und_laesst_keine_datei_zurueck`, `test_aktion_pdf_fehler_wird_gesprochen_und_nichts_gespeichert` (Hilfsprozess-Fehler führt vor der Namensreservierung zum Abbruch).
6. Weitere Formate/Sperre: `test_weitere_harmlose_formate_sind_ueber_die_positivliste_freischaltbar` (txt, csv), `test_nicht_konfiguriertes_format_wird_abgelehnt_und_aktive_endungen_bleiben_gesperrt`, `test_txt_wird_vor_dem_schreiben_geschwaerzt`; SVG bleibt TASK-138. (Kritiker F-01)
7. Tests nur in `tmp_path`, Qt offscreen; schnelle Regression: 1031 passed (ein Wächtertest `test_unterprozess` wurde durch Umstellung auf `starte()` behoben), ruff sauber. **Offen:** `ci/local` (Commit-Hook) und PO-Urteil zum Layout.

### Nachbesserung nach Kritiker (2026-12-19)
- F-01: Positivliste kann `txt`/`csv` freischalten (reiner Text, geschwärzt; Schema-Enum `md, pdf, txt, csv`); aktive Endungen bleiben gesperrt.
- F-02: Befehlswörter `befehl_woerter_pdf` in `ausgabe.yaml`; Test `test_befehl_pdf_schreibt_ein_pdf_ohne_modellaufruf`.
- F-03: `_CODE` paart nur gleich lange Backtick-Folgen; Test `test_code_mit_unterschiedlich_langen_backtick_folgen_wird_nicht_gepaart`.
- Schnelle Regression 1148 passed, ruff sauber. Offen: `ci/local` beim Commit (Elternprozess).
- 2026-12-20: PO hat das Beispiel-PDF `reports/evidence/TASK-127/beispiel.pdf` beurteilt: „das PDF passt“ – das Schriftbild reicht.
