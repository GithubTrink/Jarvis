---
id: TASK-170
type: TASK
title: "Prozess: „Test zuerst“ und Aktivitätsprotokoll auch bei parallelen Strängen nachweisen (K F-06)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-156-163-166.md F-06"
history:
  - { ts: 2026-12-20T19:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Prozess: „Test zuerst“ und Aktivitätsprotokoll auch bei parallelen Strängen nachweisen (K F-06)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-156-163-166.md F-06
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Jeder Strang trägt je Ticket „Test zuerst“ (rot) mit Beleg im Aktivitätsprotokoll ein; Auftragsvorlage für parallele Agenten verlangt das
- [ ] Kritiker prüft den Eintrag als festen Punkt
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt. Anlass: Bei TASK-156 und 163 bis 166 fehlte der Eintrag; die Tests wurden ohne die Umsetzung trotzdem rot (Gegenprobe des Kritikers).
