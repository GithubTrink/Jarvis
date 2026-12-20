---
id: TASK-148
type: TASK
title: "Stufe 1a: CSV-Ausgabe über das csv-Modul entschärfen (F-19, F-20, SEC-F-30..32 des CSV-Nachtests)"
level: B
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-19, F-20; docs/reviews/SECURITY-2026-12-20-haertung.md (Nachprüfung 3: Trennzeichenwechsel, T"
history:
  - { ts: 2026-12-20T02:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T20:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO: „ja, mach weiter“ (2026-12-20), Freigabe zur Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T20:10:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T20:40:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "umgesetzt; ci/local, Kritiker und Security-Auditor stehen aus (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:15:00Z, by: R10, event: status, from: review, to: done, note: "G8 bestanden nach Nachprüfung 3; SEC-F-91 als TASK-180 im Backlog" }
---

## Beschreibung
- **Ziel:** Stufe 1a: CSV-Ausgabe über das csv-Modul entschärfen (F-19, F-20, SEC-F-30..32 des CSV-Nachtests)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-19, F-20; docs/reviews/SECURITY-2026-12-20-haertung.md (Nachprüfung 3: Trennzeichenwechsel, Tabulator, leeres Zitat); DEC-009
- Hinweis: Hat Vorrang; `csv` steht seit DEC-009 auf der Positivliste, das Restrisiko hat der PO angenommen.
- Abgrenzung: nur `entschaerfe_csv` in `core/ausgabe.py`; keine neuen Formate.

## Akzeptanzkriterien
- [x] `entschaerfe_csv` zerlegt die Zellen mit dem csv-Modul (ohne Handparser) und setzt `'` vor jedes Formelzeichen `= + - @` (auch nach Leerraum, BOM, NBSP, Tabulator, leerem Zitat)
- [x] Die Ausgabe ist für jedes Trennzeichen `, ; Tab |` mit und ohne `skipinitialspace` geprüft: keine Zelle beginnt mit einem Formelzeichen (Test mit Fuzz-Korpus, mindestens die Belege F-19, F-20, SEC-F-30..32)
- [x] Normale Zellen bleiben byte-gleich; Tests aus TASK-144 bleiben grün
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei (Nachprüfung 3: G8 bestanden)

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).

## Umsetzung
- `core/ausgabe.py`: Der Handparser ist ersetzt. Kandidaten sind alle Formelzeichen `= + - @`, vor denen (nach Leerraum) Textanfang, Zellgrenze (`, ; Tab | CR LF`) oder `"` steht. Vor jeden Kandidaten kommt eine Marke (freies Zeichen aus dem Privatbereich); das **csv-Modul** liest den markierten Text mit `, ; Tab |` je mit und ohne `skipinitialspace` (`_zellanfaenge`). Beginnt in einer Lesart eine Zelle (nach Leerraum) mit der Marke und ist der Rest bis zur nächsten Zellgrenze keine Zahl und länger als ein Zeichen, bekommt der Kandidat ein `'`. Die Marken werden in Lesereihenfolge gezählt, so ist keine Positionsverfolgung nötig. `csv.Error` → alle Kandidaten geschützt.
- Einfügestelle: am Anfang des Leerraums nach der letzten Zellgrenze/dem `"` (BOM/Leerzeichen/NBSP wie bisher vor dem Leerraum, bei Tabulator dahinter, weil er Zellgrenze ist, SEC-F-31). Alles andere bleibt byte-gleich.
- Zwei Tests aus TASK-144 mit Tabulator vor dem Formelzeichen (`test_csv_zellen_mit_formelanfang_werden_entschaerft[\t=cmd]`, `...entquotet[\t+...]`) erwarteten das `'` vor dem Tabulator. Das ist genau die Lücke SEC-F-31 (Tab-Lesart: `'` in eigener Zelle). Erwartung auf „hinter dem Tabulator“ geändert, die Prüfung wurde nicht gelockert (sie prüft weiter den Ort des `'`).

## Nachweis
- **Test zuerst:** neue Tests in `tests/test_ausgabe_haertung.py` (`test_csv_belege_f19_f20_sec_f30_bis_32_...` 21 Belege, `test_csv_fuzzkorpus_ist_in_jeder_lesart_geschuetzt` über 3 000 Eingaben, `test_csv_normale_zellen_bleiben_byte_gleich` 14 Fälle). Vor der Umsetzung rot: 22 Fehlschläge (21 Belege + Fuzzkorpus), die Byte-Gleichheitstests waren grün. Danach grün.
- `python -m pytest tests/test_ausgabe.py tests/test_ausgabe_haertung.py tests/test_ausgabe_pdf.py`: 234 bestanden. `ruff check src tests`: ohne Befund.
- Offen: `ci/local`, Kritiker, Security-Auditor.

## Korrekturrunde 1 (Security, 2026-12-20)
Status bleibt `review`. Beleg „Test zuerst“: Die Tests standen vor der Änderung in `tests/test_ausgabe_haertung.py` und waren rot (18 Fehlschläge: die Belege `"=\n1+1"`, `"=\r\n1+1"`, `"@\nSUM(A1)"`, `"-\n2+3"`, `a,"=\tHYPERLINK(...)"`, `"-5\n+2+3"`, `"+1\n+cmd|…"`, `"=,1"`, `"=|cmd"` sowie `\u200b=1+1` u. a., dazu der erweiterte Fuzzkorpus); `test_csv_zitierte_zelle_zahl_trenner_formel_…` (360 Proben des Kritikers F-01) war gegen den alten Stand rot.
- **SEC-F-77 / F-01:** `_zellanfaenge` schneidet Zellen, deren Formelzeichen direkt hinter einem Anführungszeichen steht (zitiert), nicht mehr an der ersten Zellgrenze ab; Zahl- und Einzelzeichen-Ausnahme gelten nur für den ganzen Zellinhalt. In unzitierten Zellen bleibt der Tab Zellinhalt (kein Schnitt am Tab). Fuzzkorpus um zitierte Zellen mit Zeilenumbruch/Tab erweitert, das projekteigene Orakel (csv-Modul, 4 Trenner mit/ohne `skipinitialspace`) ist grün; die normalen Zellen bleiben byte-gleich (neue Fälle `"-"`, `a,"-"`, `"+3,5"`, `"Zeile\n-5"`).
- **SEC-F-79:** `_LEER` zählt Nullbreite (U+200B..200D, U+2060), U+3000, VT, FF, weichen Bindestrich, Unicode-Leerraum (U+2000..200A, 202F, 205F, 1680, 180E, 85, 2028/2029) wie Leerraum; das Test-Orakel kennt dieselben Zeichen (strenger, nicht schwächer).
