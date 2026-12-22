---
id: TASK-189
type: TASK
title: "Testsammlung: Sammeltest schärfen (leeres Temp-Verzeichnis) und Aufräumen/Kommentar in conftest (F-04, F-05 zu TASK-184)"
level: C
parent: EPIC-181
depends_on: []
sprint: null
release: null
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Prüfung 2026-12-22 (TASK-184)"
  summary: "docs/reviews/REVIEW-2026-12-22-task-174-184.md"
history:
  - { ts: 2026-12-22T15:00:00Z, by: R4, event: created, to: backlog, note: "aus F-04/F-05, nach der letzten Ausbaustufe (PO-Auftrag 2026-12-22, Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** F-04: `tests/test_sammeln_leitplanke.py` prüft nicht, dass das Verzeichnis leer und temporär ist (liegt unter `tempfile.gettempdir()`, beginnt mit `jarvis-sammeln-`, enthält keinen `jarvis`-Unterordner). F-05: Der Kommentar in `tests/conftest.py` spricht nur von der Sammlung, die Umlenkung gilt für den ganzen Lauf; bei hartem Abbruch (SIGKILL) bleibt `/tmp/jarvis-sammeln-*` liegen (optional unter dem pytest-basetemp anlegen).
- **Abgrenzung:** nur Tests und Kommentar; kein Produktivcode.

## Akzeptanzkriterien
- [ ] Test zuerst: der Sammeltest prüft Ort, Präfix und Inhalt des Verzeichnisses; Mutation (fremdes Verzeichnis) macht ihn rot
- [ ] Kommentar in `tests/conftest.py` richtig; Aufräumen bei hartem Abbruch geklärt (Entscheidung im Ticket)
- [ ] `ci/local` grün; Kritiker gibt frei

## Notizen & Entscheidungen
- 2026-12-22: angelegt, Eltern EPIC-181.
