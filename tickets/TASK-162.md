---
id: TASK-162
type: TASK
title: "Stufe 1a: Härtung Tag-Pflege: `schreibe_uebersicht` am Schreiber vorbei, Rücknahme-Grund, Handänderungen in Tags.md (F-06..F-08 TASK-126)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-132-126.md F-06, F-07, F-08"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Tag-Pflege: `schreibe_uebersicht` am Schreiber vorbei, Rücknahme-Grund, Handänderungen in Tags.md (F-06..F-08 TASK-126)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-132-126.md F-06, F-07, F-08
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [ ] `TagRegister.schreibe_uebersicht` ist entfernt oder läuft über den Schreiber; `tests/test_tags.py` umgestellt
- [ ] Rücknahme nach späterer Registeränderung nennt einen eigenen Grund statt „von Hand geändert“
- [ ] PO hat über Handänderungen an Bereich/Synonymen/Anzahl in Tags.md entschieden (Vorschlag statt stilles Überschreiben?)
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen:** werden Handänderungen anderer Spalten überschrieben (heute) oder als Vorschlag abgelegt?
