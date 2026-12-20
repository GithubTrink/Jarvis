---
id: TASK-169
type: TASK
title: "Stufe 1a: Rücknahme per Sprachbefehl: neuer KI-Lauf zwischen Auswahl und Schreibsperre (SEC-F-70 Rest)"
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
  summary: "docs/reviews/SECURITY-2026-12-20-task-156-163-166.md SEC-F-70, Hinweise"
history:
  - { ts: 2026-12-20T19:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Rücknahme per Sprachbefehl: neuer KI-Lauf zwischen Auswahl und Schreibsperre (SEC-F-70 Rest)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-156-163-166.md SEC-F-70, Hinweise
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Entsteht zwischen Auswahl und Sperre ein neuer KI-Lauf, wählt `zuruecknehmen_juengsten` unter der Sperre erneut oder meldet das ehrlich (Test)
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt.
