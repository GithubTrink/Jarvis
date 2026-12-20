---
id: TASK-161
type: TASK
title: "Stufe 1a: Testlücken Obsidian-Prüfer, Archiv-Kopfschema, Notbremse, Handänderung (K F-05, F-06, F-08, F-09)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-05, F-06, F-08, F-09"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Testlücken Obsidian-Prüfer, Archiv-Kopfschema, Notbremse, Handänderung (K F-05, F-06, F-08, F-09)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-05, F-06, F-08, F-09
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Eigenschaftstest des Obsidian-Prüfers deckt die fünf Operationen aus TASK-125 ab
- [ ] Der Prüflauf prüft auch `_archiv/` gegen das Kopfschema
- [ ] Notbremse-Test reicht bis zur Übernahme durch den Kern nach der Frist
- [ ] Test mit handgeändertem Ziel bei Verschieben/Zusammenführen
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt.
