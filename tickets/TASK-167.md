---
id: TASK-167
type: TASK
title: "Stufe 1a: Anstehende Themenpflege-Aufträge nach „Vergiss“ verwerfen oder anpassen (K F-03)"
level: C
parent: EPIC-181
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-task-156-163-166.md F-03"
history:
  - { ts: 2026-12-20T19:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Anstehende Themenpflege-Aufträge nach „Vergiss“ verwerfen oder anpassen (K F-03)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-156-163-166.md F-03
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Nach einer Umbenennung durch „Vergiss“ schicken bereits abgelegte Themenpflege-Aufträge den alten Dateinamen und Titel nicht mehr an das externe Modell (Aufträge verwerfen oder neu erzeugen)
- [ ] Test: Auftrag vor „Vergiss“ abgelegt, Prompt danach ohne den vergessenen Text
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt.
