---
id: TASK-168
type: TASK
title: "Stufe 1a: Zwischenspeicher des Journals schlank halten und mit großem Journal messen (K F-07)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-156-163-166.md F-07"
history:
  - { ts: 2026-12-20T19:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Zwischenspeicher des Journals schlank halten und mit großem Journal messen (K F-07)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-156-163-166.md F-07
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Der Zwischenspeicher hält nicht das ganze geparste Journal dauerhaft im Speicher von Kern und Arbeiter (nur Kopfdaten oder begrenzte Größe)
- [ ] Messung mit großem Journal (z. B. 10 000 Läufe): Speicher und Zeit im Ticket belegt
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt.
