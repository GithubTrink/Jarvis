---
id: TASK-116
type: TASK
title: "Stufe 1a: Gedächtnis-Schreiber: atomar, Sperre, Journal, Vorzustand; `gedaechtnis.py` schreibt darüber"
level: A
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-06 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-06)" }
---

## Beschreibung
- **Ziel:** Gedächtnis-Schreiber: atomar, Sperre, Journal, Vorzustand; `gedaechtnis.py` schreibt darüber
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-06), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-054, Verhalten unverändert
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] folgen mit der Freigabe aus Konzept und ARCH-011 (Entwurf; Stufe `vor Umsetzung`)

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.

## Notiz 2026-12-19 (PO)
- Neue Themen ohne Obergrenze je Lauf; neue Bereiche nur als Vorschlag (`bereich_vorschlagen`, Bestätigung durch den PO) – siehe DEC-006 Ergänzung.
