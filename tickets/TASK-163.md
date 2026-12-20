---
id: TASK-163
type: TASK
title: "Stufe 1a: Antworten des Sprachbefehls „Gedächtnis zurücknehmen“ in Fehlerfällen korrigieren (SEC-F-70)"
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
  summary: "docs/reviews/SECURITY-2026-12-20-task-156-162.md SEC-F-70"
history:
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Antworten des Sprachbefehls „Gedächtnis zurücknehmen“ in Fehlerfällen korrigieren (SEC-F-70)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-156-162.md SEC-F-70
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Bei Symlink oder Lauf ohne Änderungen sagt die Antwort nicht „alte Stände nicht mehr aufbewahrt“, sondern den wahren Grund
- [ ] Wählen zwei Aufrufe gleichzeitig denselben Lauf, meldet der zweite „schon zurückgenommen“, nicht „0 Dateien“
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt.
