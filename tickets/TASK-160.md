---
id: TASK-160
type: TASK
title: "Stufe 1a: Themenpflege-Planer sieht Dateinamen und Faktanker; `ersetzt_durch_text` erreichbar (K F-04, F-07 TASK-125)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-04, F-07"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Themenpflege-Planer sieht Dateinamen und Faktanker; `ersetzt_durch_text` erreichbar (K F-04, F-07 TASK-125)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-04, F-07
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [x] PO-Entscheidung liegt vor (2026-12-20): Planer sieht Dateinamen und Faktanker, keine Quelltexte
- [ ] Die fünf Operationen aus TASK-125 sowie `kurz_setzen`/`verweis_setzen` sind für ein echtes Modell ansteuerbar (Test mit Fake-Modell)
- [ ] `ersetzt_durch_text` wird gestrichen, bis es Bedarf gibt (PO 2026-12-20)
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Fragen offen:** Datenumfang für den Planer; Schicksal von `ersetzt_durch_text`.
- 2026-12-20: **PO-Entscheidung** (Empfehlung übernommen): Dateinamen und Faktanker sichtbar, keine Quelltexte; `ersetzt_durch_text` entfällt vorerst.
