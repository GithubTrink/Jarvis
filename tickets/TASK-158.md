---
id: TASK-158
type: TASK
title: "Stufe 1a: Strukturelle Operationen im Schreiber an berechnete Hinweise binden, Obergrenze je Lauf (SEC-F-61)"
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
  summary: "docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-61"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Strukturelle Operationen im Schreiber an berechnete Hinweise binden, Obergrenze je Lauf (SEC-F-61)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-61
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [ ] PO hat die Obergrenze je Lauf festgelegt
- [ ] Der Schreiber lehnt archivieren/zusammenführen/teilen ohne passenden Hinweis ab, nicht nur der Prompt (Test)
- [ ] Überschreitung der Obergrenze wird abgelehnt und im Journal vermerkt
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen:** Höhe der Obergrenze je Lauf.
