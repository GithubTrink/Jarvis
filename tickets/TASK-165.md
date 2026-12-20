---
id: TASK-165
type: TASK
title: "Stufe 1a: Test von „Merk dir“ bis „Vergiss“ über den Dialog; Journal unter der Schreibsperre nicht ganz lesen (K F-08, F-10)"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-task-156-162.md F-08, F-10"
history:
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Test von „Merk dir“ bis „Vergiss“ über den Dialog; Journal unter der Schreibsperre nicht ganz lesen (K F-08, F-10)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-156-162.md F-08, F-10
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Ein Test führt „Merk dir …“ und „Vergiss …“ über den Dialog aus und belegt Suche, Eingang und Antwort
- [ ] `Schreiber.laeufe` unter der Schreibsperre liest das Journal nicht mehr vollständig (Zwischenspeicher je Journaldatei oder Index)
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt.
