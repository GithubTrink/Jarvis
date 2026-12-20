---
id: TASK-149
type: TASK
title: "Stufe 1a: Härtung Antworterkennung der Dateiausgabe (F-16, F-17)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-16, F-17"
history:
  - { ts: 2026-12-20T02:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Antworterkennung der Dateiausgabe (F-16, F-17)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-16, F-17
- Abgrenzung: nur die Auswertung der Rückfrage in `core/orchestrator.py`.

## Akzeptanzkriterien
- [ ] „ja nicht speichern“, „ja bloß nicht“, „okay, lieber nicht“, „ja warte“ speichern keine Datei; „warum nicht“ bleibt Ja (Test)
- [ ] Das Dauerverbot („nie“) gilt nur bei fester Form („nie“, „niemals“, „nie wieder“, „nein nie“); „nicht nie“ und „nie immer“ setzen es nicht (Test)
- [ ] `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).
