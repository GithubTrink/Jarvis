---
id: TASK-153
type: TASK
title: "Stufe 1a: Härtung Filterregeln Tags/Anker: Ziffernregel nur für Tags, Anker-Filter auf echte Ankerformen, Datums-Fehlalarm"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-140-141-143.md F-02, F-07, N-01, N-02; TASK-141 „Weitere Funde (2. Prüfrunde)“"
history:
  - { ts: 2026-12-20T05:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Filterregeln Tags/Anker: Ziffernregel nur für Tags, Anker-Filter auf echte Ankerformen, Datums-Fehlalarm
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-140-141-143.md F-02, F-07, N-01, N-02; TASK-141 „Weitere Funde (2. Prüfrunde)“
- **Abgrenzung:** nur Härtung bestehender Funktion, kein neues Nutzerverhalten.

## Akzeptanzkriterien
- [ ] Die Ziffernsumme ≥ 7 gilt nur für Tag-Namen, nicht für Thementitel wie „Steuer 2025 und 2026“ (F-02, Test)
- [ ] Datum/Uhrzeit in der Telefonprüfung löst keinen Fehlalarm aus; der Anker-Filter lehnt nur echte Ankerformen ab (`\^[fwg]-[0-9a-f-]+`), „x^n-1“ und „x ^2“ bleiben erlaubt (N-02, F-07, Tests)
- [ ] Test für die zeilengenaue Doppelt-Prüfung bei abgeschaltetem Filter, mit vorhandener Fälschungszeile und `-01`/`-010` (N-01)
- [ ] `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).
