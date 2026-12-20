---
id: TASK-164
type: TASK
title: "Stufe 1a: `fakt_veraltet` und `fakt_verschieben` an Hinweise oder eine Menge je Lauf binden (SEC-F-71)"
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
  summary: "docs/reviews/SECURITY-2026-12-20-task-156-162.md SEC-F-71"
history:
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: `fakt_veraltet` und `fakt_verschieben` an Hinweise oder eine Menge je Lauf binden (SEC-F-71)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-156-162.md SEC-F-71
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] PO entscheidet: Bindung an Hinweise, Obergrenze oder Benachrichtigung des Menschen bei vielen Faktoperationen
- [ ] Der Schreiber setzt die Entscheidung durch (Test)
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen.** Hinweis: Die Obergrenze für strukturelle Operationen hatte der PO bei TASK-158 abgelehnt.
