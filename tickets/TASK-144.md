---
id: TASK-144
type: TASK
title: "Stufe 1a: Härtung Dateiausgabe: Verzeichnis-Deskriptor, Antworterkennung, PDF-Fehlerersatz, Speichergrenze"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "Review Welle 2, 2026-12-19"
  summary: "Kritiker TASK-118 F-03/F-04; TASK-127 F-06..F-08"
history:
  - { ts: 2026-12-19T15:21:00Z, by: R4, event: created, to: backlog, note: "Funde aus Kritiker- und Security-Review Welle 2" }
  - { ts: 2026-12-19T22:32:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-19T22:37:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen" }
  - { ts: 2026-12-19T23:23:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umgesetzt, Tests und Regression grün, Kritiker-Prüfung steht aus" }
  - { ts: 2026-12-19T23:40:00Z, by: R4, event: status, from: review, to: in-arbeit, note: "Kritiker zurück (F-01), Security-Audit zurück (SEC-F-23): Nacharbeit" }
  - { ts: 2026-12-19T23:50:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Nacharbeit: Verneinung vor immer, CSV-Zellgrenzen, Grenzen über Deskriptor; Prüfung steht aus" }
  - { ts: 2026-12-19T23:58:00Z, by: R4, event: status, from: review, to: in-arbeit, note: "3. Prüfrunde zurück (F-11, SEC-F-23): Positivform statt Verneinungsliste" }
  - { ts: 2026-12-20T00:10:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Nacharbeit 3: Dauererlaubnis nur bei fester Positivform, CSV-BOM/Anführungszeichen; Prüfung steht aus" }
  - { ts: 2026-12-20T00:30:00Z, by: R4, event: status, from: review, to: in-arbeit, note: "4. Korrektur (F-18, F-15) vom PO freigegeben" }
  - { ts: 2026-12-20T00:45:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "F-18 CSV-Entquotung, F-15 Positivform nur Wörter und . , !; Prüfung steht aus" }
  - { ts: 2026-12-20T02:30:00Z, by: R4, event: status, from: review, to: done, note: "abgeschlossen mit DEC-009: PO nimmt Restrisiko CSV-Formelschutz an, csv auf der Positivliste; Folgeticket TASK-148 (geschätzte Zeit)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Dateiausgabe: Verzeichnis-Deskriptor, Antworterkennung, PDF-Fehlerersatz, Speichergrenze
- **Quelle:** Kritiker TASK-118 F-03/F-04; TASK-127 F-06..F-08; Berichte unter `docs/reviews/` (2026-12-19)
- **Abgrenzung:** nur die genannten Funde.

## Akzeptanzkriterien
- [x] Ausgabe über `dir_fd` (`O_DIRECTORY|O_NOFOLLOW`) und `fsync` des Verzeichnisses
- [x] Antworterkennung der Rückfrage verfeinert („nie“ wird gespeichert, „nicht“ ist kein Nein); `format` und `bytes` im Anfrageprotokoll
- [x] PO entscheidet, ob bei PDF-Fehler ersatzweise Markdown abgelegt wird (Konzept FF-14)
- [x] `<` in eingerückten Codeblöcken korrekt im PDF; Ausgabe des PDF-Hilfsprozesses wird vor dem Lesen begrenzt

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Reviews zu Welle 2.

## Weitere Funde (2. Prüfrunde)
- CSV ohne Schutz gegen Formeln (Zellen mit =, +, -, @ am Anfang entschärfen).
- Backtick-Bereinigung: maskierter erster Backtick lässt rohes HTML vor die zweite Sperre; `json`/`yaml` freischaltbar machen.
- PO-Entscheidung 2026-12-19 (DEC-008): Bei PDF-Fehler wird Markdown als Ersatz gespeichert und die Antwort nennt es (Konzept FF-14).

## Nachweise
Tests in `tests/test_ausgabe_haertung.py` (neu, 34 Fälle), angepasst: `tests/test_ausgabe_pdf.py` (zwei PDF-Fehler-Tests laufen jetzt mit `formate=("pdf",)`, weil mit `md` der Ersatz greift).
- Kriterium 1: `test_wurzel_und_monat_werden_als_verzeichnis_ohne_verknuepfung_geoeffnet_und_relativ_beschrieben`, `test_verzeichnis_wird_nach_dem_umbenennen_mit_fsync_gesichert`, `test_austausch_des_monatsordners_nach_der_pruefung_lenkt_nicht_um`.
- Kriterium 2: `test_ja_warum_nicht_schreibt_die_datei`, `test_nein_bleibt_nein_auch_mit_nicht`, `test_nie_wird_gespeichert_und_danach_wird_nicht_mehr_gefragt`, `test_nie_gilt_nach_neustart_und_immer_hebt_es_auf`, `test_konfigurierte_dauererlaubnis_gilt_auch_bei_gespeichertem_nie`, `test_anfrageprotokoll_fuehrt_format_und_bytes_ohne_inhalt`.
- Kriterium 3 (DEC-008): `test_pdf_fehler_legt_markdown_als_ersatz_ab`, `test_pdf_ersatz_steht_mit_format_md_und_vermerk_im_journal`, `test_pdf_ohne_md_in_der_positivliste_gibt_keinen_ersatz`, `test_pdf_ersatz_beachtet_die_grenze_max_bytes`, `test_aktion_pdf_fehler_sagt_es_und_speichert_markdown`.
- Kriterium 4: Codeblock-/Backtick-Tests (`test_kleiner_als_in_eingerueckten_codeblocks…`, `test_tabulator…`, `test_eingerueckter_text_in_einer_liste…`, `test_fortsetzung…`, `test_maskierter_backtick…`), Begrenzung: `test_uferlose_ausgabe_des_hilfsprozesses_wird_abgebrochen_und_der_prozess_beendet`, `test_gueltiges_pdf_unter_der_grenze…`, `test_grosse_eingabe_blockiert…`.
- 2. Prüfrunde: CSV-Formelschutz (`test_csv_*`), `json`/`yaml` nur über die Positivliste (`test_json_und_yaml_*`).
- Umsetzung: `core/ausgabe.py` (dir_fd, fsync, Ersatz, `nie`, CSV, json/yaml), `core/pdf.py` (Popen mit begrenztem Lesen, Zeitlimit per Timer, Schreib-Thread, Codeblock-/Backtick-Regeln), `core/orchestrator.py` (Antworterkennung, `format`/`bytes` im Protokoll, Ersatzmeldung; kleiner Eingriff über den Ticketzuschnitt hinaus, nötig für Kriterium 2).
- Hinweis: „nie“ wirkt dauerhaft (`erlaubnis.json`: `nie`); aufgehoben wird es nur durch `ausgabe.immer_erlaubt: true` in der Konfiguration oder Löschen der Datei. `_pruefe_grenzen` liest weiter über Pfade (nur lesend, keine Schreibwirkung).
- Regression (schnell): 1810 passed; 6 rote Tests gehören zu parallelen Tickets (`test_freier_zugang` Katalog, `test_prozessaufsicht` ×3, `test_themenpflege` Operationen) bzw. waren der Prozessstart-Wächter (`test_unterprozess`), den TASK-144 ausgelöst hatte: gelöst durch neues `starte_strom()` in `sec/umgebung.py` (Popen mit Minimalumgebung), Wächter unverändert, danach grün. ruff grün.
- Nacharbeit (Kritiker F-01/F-02/F-03/F-10, SEC-F-23/-26): `test_verneinung_hat_vorrang_vor_immer_keine_dauererlaubnis_und_keine_datei` („nicht immer“, „bitte nicht immer“, „immer nicht“, „auf keinen Fall immer“, „nein, nicht immer“, „kein immer“, „niemals immer“), `test_ja_aber_nicht_immer_ist_ein_einmaliges_ja_ohne_dauererlaubnis`, `test_immer_ohne_verneinung_erteilt_die_dauererlaubnis` („ja immer“, „immer“, „Ja, immer bitte“), `test_einfaches_ja_schreibt_einmal`, `test_ja_warum_nicht_schreibt_die_datei`; CSV: `test_csv_formel_nach_tab_pipe_oder_leerzeichen_wird_entschaerft`, `test_csv_tab_getrennte_harmlose_zellen_bleiben_unveraendert`; Grenzen jetzt über `os.scandir(<Deskriptor>)` (`_pruefe_grenzen`/`_belegt`, bestehende Grenztests in `test_ausgabe.py` grün). DEC-008 Punkt 2 um die Bedingung `md` in der Positivliste ergänzt.
- 3. Nacharbeit (F-11, SEC-F-23, SEC-F-28): Umkehrung – „immer“ erteilt die Dauererlaubnis nur, wenn die ganze Antwort (NFKC, casefold, Cf-/Variationsselektor-Zeichen weg, Satzzeichen weg, kein „?“) eine feste Positivform ist (`DAUERERLAUBNIS_FORMEN` in `core/orchestrator.py`, `antwort_text` in `core/text.py`); jede andere Antwort mit „immer“ gilt höchstens einmal (mit Ja-Wort) oder gar nicht. Tests (zuerst rot, 23 rote Fälle vor der Umsetzung, danach grün): `test_dauererlaubnis_nur_bei_fester_positivform_alles_andere_nie_dauerhaft` („Immer? Nee.“, „nö immer“, „keinesfalls immer“, „ohne immer“, „nich/net/not/never immer“, „warum immer“, „nıcht immer“, Nullbreitenzeichen, Variationsselektor, Vollbreite …), `test_feste_positivformen_erteilen_die_dauererlaubnis`, `test_csv_bom_und_fuehrende_leerzeichen_auch_in_anfuehrungszeichen`. Bewusst: punktloses „ı“ wird nicht gleichgesetzt, die Antwort ist dann keine Positivform und erteilt nichts.
- 4. Korrektur (F-18, F-15): Tests zuerst rot (19 Fälle, Protokoll `/tmp/claude-1000/rot144b.txt`), danach grün. F-18: Zelleninhalt in Anführungszeichen wird bis zum schließenden `"` gelesen, `""` zählt als ein Zeichen und wird vor der Prüfung des ersten Zeichens entquotet (`test_csv_zelle_mit_doppelten_anfuehrungszeichen_wird_vor_der_pruefung_entquotet`, `test_csv_zelle_mit_escape_ohne_formel_bleibt_unveraendert`); die Handarbeit blieb, damit normale Zellen byte-gleich bleiben. F-15: Positivform nur, wenn der normalisierte Text ausschließlich aus Buchstaben/Ziffern, Leerraum und `. , !` besteht (Fragezeichen jeder Schrift, `¬ ~ 👎 ✗ ≠ ❌`, U+0338 u. a. ergeben keine Dauererlaubnis; Testfälle in `test_dauererlaubnis_nur_bei_fester_positivform_…`).
