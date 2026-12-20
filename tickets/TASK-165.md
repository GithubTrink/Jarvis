---
id: TASK-165
type: TASK
title: "Stufe 1a: Test von „Merk dir“ bis „Vergiss“ über den Dialog; Journal unter der Schreibsperre nicht ganz lesen (K F-08, F-10)"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-task-156-162.md F-08, F-10"
history:
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO: „mache weiter“ (2026-12-20), keine offene Frage (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:30:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Tests grün, ci/local steht aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker und Security-Audit G8 bestanden; SEC-F-74 behoben; Folgeticket TASK-168; ci/local grün (2347 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Test von „Merk dir“ bis „Vergiss“ über den Dialog; Journal unter der Schreibsperre nicht ganz lesen (K F-08, F-10)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-156-162.md F-08, F-10
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [x] Ein Test führt „Merk dir …“ und „Vergiss …“ über den Dialog aus und belegt Suche, Eingang und Antwort
- [x] `Schreiber.laeufe` unter der Schreibsperre liest das Journal nicht mehr vollständig (Zwischenspeicher je Journaldatei oder Index)
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2347 passed, 13 skipped; Kritiker und Security-Audit: REVIEW/SECURITY-2026-12-20-task-156-163-166)_

## Notizen & Entscheidungen
- 2026-12-20: angelegt.

## Umsetzung und Nachweis
- 2026-12-20: F-08: Test über den Dialog (Orchestrator mit Fake-Modell): „Merk dir …“, Verdichtung, Arbeiter, Suche (Thema, Eingang), „Vergiss …“ mit Antwort, Eingang bereinigt, Suche danach ohne Thema/Eingang. F-10: `Schreiber.journal_zeilen` hat einen Zwischenspeicher je Journaldatei (Schlüssel Änderungszeit und Größe); unveränderte Dateien werden nicht neu gelesen, entfernte vergessen. Änderungen: `core/gedaechtnis_schreiber.py`. Tests: `tests/test_ruecknahme_folge.py` (TASK-165).
- Nachweis: `python -m pytest` (451 Tests der betroffenen Bereiche grün), `ruff check src tests` sauber. Offen: `ci/local` (Mensch/Kritiker), Freigabe durch Kritiker und Security-Auditor.
