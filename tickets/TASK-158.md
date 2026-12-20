---
id: TASK-158
type: TASK
title: "Stufe 1a: Strukturelle Operationen im Schreiber an berechnete Hinweise binden, Obergrenze je Lauf (SEC-F-61)"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-61"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung und gezielte Tests grün; ci/local, Kritiker und Security-Auditor stehen aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker bestanden; Bindung über Stämme statt Titel (SEC-F-67, F-05, F-11); Security-Audit G8 bestanden; SEC-F-71 als Folgeticket; ci/local grün (2296 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Strukturelle Operationen im Schreiber an berechnete Hinweise binden, Obergrenze je Lauf (SEC-F-61)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-61
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [x] Der Schreiber lehnt archivieren/zusammenführen/teilen ohne passenden Hinweis ab, nicht nur der Prompt (Test)
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2296 passed, 13 skipped; Kritiker und Security-Audit: Berichte REVIEW/SECURITY-2026-12-20-task-156-162)_

## Umsetzung und Nachweis
- Rot zuerst: `tests/test_bindung_struktur.py` (Import `bindung_aus_hinweisen` fehlte); danach grün (10 Tests).
- `Lauf.fuehre_aus(..., bindung=…)`: Archivieren, Zusammenführen (Paar in beliebiger Reihenfolge) und Teilen laufen nur, wenn die Bindung das Thema bzw. Paar nennt; sonst `abgelehnt` („Kein berechneter Hinweis trägt diese strukturelle Operation“), Journalzeile, keine Wirkung. `None` (direkter Aufruf, bestehende Tests) bindet nicht; eine leere Bindung lässt nichts zu. Keine Obergrenze je Lauf (PO).
- `pflegehinweise.bindung_aus_hinweisen(hinweise, themen)` übersetzt die Titel der Hinweise im Auftrag in Stämme aktiver Themen; der Arbeiter übergibt sie in `_bearbeite_themenpflege` (Stämme bleiben außerhalb des Prompts). Fakt-Operationen sind nicht gebunden (Abgrenzung: SEC-F-61).
- Offen: `ci/local` und die Freigabe von Kritiker und Security-Auditor (Aufrufer).

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen:** Höhe der Obergrenze je Lauf.
- 2026-12-20: **PO-Entscheidung** (Empfehlung übernommen): **keine Obergrenze je Lauf.** Es bleibt die Bindung im Schreiber an die berechneten Hinweise (SEC-F-61); ohne passenden Hinweis lehnt der Schreiber ab.

## Korrekturrunde 1 (2026-12-20)
- Kritiker F-05/F-11, SEC-F-67 umgesetzt: Die Hinweise tragen den Dateinamen (`stamm` bei Teilen/Archivieren, `staemme` bei Zusammenführen); `bindung_aus_hinweisen` bindet nur über diese Stämme (aktive Themen), nie über Titel. Hinweise ohne oder mit fremdem Stamm binden nichts.
- Tests: `tests/test_bindung_struktur.py` (bestehende Hinweise um Stämme ergänzt; neu: Hinweise tragen Stamm, gleiche Titel geben kein fremdes Paar frei, ein Hinweis bindet nicht alle gleich betitelten Themen, Hinweis ohne/mit fremdem Stamm).
