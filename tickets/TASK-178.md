---
id: TASK-178
type: TASK
title: "Ring-Puls im Takt der Lautstärke umsetzen oder Anforderung per PO ändern"
level: B
parent: EPIC-181
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Kritiker F-02 (docs/reviews/REVIEW-2026-12-20-task-148-176.md), Rücknahme in TASK-174"
  summary: "SWR-UI-004 / ANZ-11 verlangen „blau im Takt der Lautstärke“; Kern.qml pulsiert mit fester Periode"
history:
  - { ts: 2026-12-20T22:00:00Z, by: R4, event: created, to: backlog, note: "aus Kritiker F-02; PO-Delegation 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:40:00Z, by: R4, event: moved, note: "DEC-012: feste Periode genügt für Stufe 1; Kopplung nach der letzten Ausbaustufe, Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Der Ring pulsiert im Takt der Lautstärke der Sprachausgabe (SWR-UI-004, ANZ-11, SYS-REQ-UI-001), sanft und ohne harte Lichtblitze (≤ 3 Wechsel/s). Alternativ entscheidet der PO, dass die feste Periode (2 × 450 ms) genügt; dann wird der Anforderungstext mit dokumentierter Entscheidung geändert.
- **Quelle:** Kritiker F-02; TASK-172 (Test belegt feste Periode), TASK-174 (Rücknahme der Textänderung).
- **Abgrenzung:** nur der Puls des Rings; keine neue Anzeigefunktion.

## Akzeptanzkriterien
- [x] Entscheidung: Anforderung auf feste Periode geändert (DEC-012); Kopplung an den Pegel bleibt hier als Zusatzfunktion nach der letzten Ausbaustufe
- [ ] Bei Kopplung: Test, dass der Puls dem Pegel folgt (Fake-Pegel), WCAG-Grenze ≤ 3 Wechsel/s bleibt geprüft
- [ ] Anforderungstexte und Tests stimmen überein

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Status backlog, Eltern STORY-008).
