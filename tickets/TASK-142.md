---
id: TASK-142
type: TASK
title: "Stufe 1a: Härtung Auftragsordner des Arbeiters: ID-Prüfung, Rückfälle, defekte Aufträge, Aufbewahrung"
level: C
parent: EPIC-181
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "Review Welle 2, 2026-12-19"
  summary: "Security SEC-F-09; Kritiker TASK-119 F-11"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus Kritiker- und Security-Review Welle 2" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Auftragsordner des Arbeiters: ID-Prüfung, Rückfälle, defekte Aufträge, Aufbewahrung
- **Quelle:** Security SEC-F-09; Kritiker TASK-119 F-11; Berichte unter `docs/reviews/` (2026-12-19)
- **Abgrenzung:** nur die genannten Funde.

## Akzeptanzkriterien
- [ ] Auftrags-ID wird gegen das erlaubte Muster geprüft (`../` abgelehnt)
- [ ] Rückfall nach Ausnahme wird erneut versucht; unlesbare Aufträge wandern nach `defekt/` statt gelöscht zu werden
- [ ] `rueckfall/` hat eine Aufbewahrungsfrist
- [ ] Startweg des Arbeiters bei `aktiv: true` festgelegt (mit TASK-120/133 abgestimmt)

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Reviews zu Welle 2.
