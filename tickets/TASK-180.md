---
id: TASK-180
type: TASK
title: "CSV-Schutz: Formelanfang mit Vorzeichen und Dezimalkomma hinter dem Schnitt am Komma (SEC-F-91)"
level: C
parent: EPIC-181
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Security-Nachprüfung 3 vom 2026-12-20"
  summary: "docs/reviews/SECURITY-2026-12-20-nachtest-148-176.md SEC-F-91"
history:
  - { ts: 2026-12-21T00:10:00Z, by: R4, event: created, to: backlog, note: "aus SEC-F-91 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** `a;-1,5&A1`, `a;+1,5*2`, `a;-12,75&HYPERLINK(…)` werden in den Lesarten `;`, Tab und `|` geschützt, ohne reine Zahlen zu verändern.
- **Quelle:** SEC-F-91 (niedrig; LibreOffice wertet sie nicht aus, ein deutsches Excel wahrscheinlich).
- **Abgrenzung:** nur `entschaerfe_csv`.

## Akzeptanzkriterien
- [ ] Tests für die genannten Fälle; Zahlen (`-5;-1,5;+2,25`) bleiben byte-gleich
- [ ] `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-21: angelegt.
