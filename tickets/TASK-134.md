---
id: TASK-134
type: TASK
title: "Stufe 1a: Härtung Ausgabe: Verknüpfungen, Grenzen, fehlendes Laufwerk/Warteschlange, Sperrliste Endungen"
level: C
parent: EPIC-181
depends_on: [TASK-118, TASK-127]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-24 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-24)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Härtung Ausgabe: Verknüpfungen, Grenzen, fehlendes Laufwerk/Warteschlange, Sperrliste Endungen
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-24), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** SIC-15
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] folgen mit der Freigabe aus Konzept und ARCH-011 (Entwurf; Stufe `vor Umsetzung`)

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
