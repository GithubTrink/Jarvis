---
id: TASK-158
type: TASK
title: "Stufe 1a: Strukturelle Operationen im Schreiber an berechnete Hinweise binden, Obergrenze je Lauf (SEC-F-61)"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-61"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Strukturelle Operationen im Schreiber an berechnete Hinweise binden, Obergrenze je Lauf (SEC-F-61)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-61
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [ ] Der Schreiber lehnt archivieren/zusammenführen/teilen ohne passenden Hinweis ab, nicht nur der Prompt (Test)
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen:** Höhe der Obergrenze je Lauf.
- 2026-12-20: **PO-Entscheidung** (Empfehlung übernommen): **keine Obergrenze je Lauf.** Es bleibt die Bindung im Schreiber an die berechneten Hinweise (SEC-F-61); ohne passenden Hinweis lehnt der Schreiber ab.
