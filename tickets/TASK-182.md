---
id: TASK-182
type: TASK
title: "Aufbewahrung: Verlauf.bereinige nur mit Journal, Abschluss bei fehlgeschlagenem unlink, Statusnamen vereinheitlichen (N-01..N-03)"
level: C
parent: EPIC-181
depends_on: []
sprint: null
release: null
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Kritiker-Nachprüfung TASK-136 vom 2026-12-21"
  summary: "docs/reviews/REVIEW-2026-12-20-task-136.md N-01..N-03"
history:
  - { ts: 2026-12-21T01:10:00Z, by: R4, event: created, to: backlog, note: "aus N-01..N-03, nach der letzten Ausbaustufe (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** `Verlauf.bereinige(journal=None)` löscht nur noch mit Journal (Pflichtparameter); bei fehlgeschlagenem `unlink` nach `geplant` steht ein Abschluss `fehlgeschlagen`; Statusnamen `teilweise`/`fehlgeschlagen` vereinheitlicht; `LoeschJournal` greift nicht auf `schreiber._uhr` zu.
- **Quelle:** Kritiker N-01..N-03 (niedrig).

## Akzeptanzkriterien
- [ ] Tests für die drei Punkte; `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-21: angelegt, Eltern EPIC-181.
