---
id: TASK-179
type: TASK
title: "Katalogablage: Zeit ohne Zeitzone und tief verschachteltes JSON abfangen (SEC-F-89)"
level: C
parent: EPIC-181
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Security-Nachprüfung 2 vom 2026-12-20"
  summary: "docs/reviews/SECURITY-2026-12-20-nachtest-148-176.md SEC-F-89"
history:
  - { ts: 2026-12-20T23:50:00Z, by: R4, event: created, to: backlog, note: "aus SEC-F-89 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** `Katalog._gespeichert`/`laden` fängt `abruf` ohne Zeitzone (`TypeError` beim Vergleich) und tief verschachteltes JSON (`RecursionError`) ab; die Ablage gilt dann als nicht vorhanden.
- **Quelle:** SEC-F-89 (niedrig; setzt Schreibzugriff unter demselben Konto voraus).
- **Abgrenzung:** nur `src/jarvis/gk/katalog.py`; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Tests: `abruf` ohne Zeitzone, 100 000-fach verschachteltes JSON → `laden()` wirft nicht, nichts gilt als frei
- [ ] `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-20: angelegt.
