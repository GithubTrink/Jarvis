---
id: TASK-163
type: TASK
title: "Stufe 1a: Antworten des Sprachbefehls „Gedächtnis zurücknehmen“ in Fehlerfällen korrigieren (SEC-F-70)"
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
  summary: "docs/reviews/SECURITY-2026-12-20-task-156-162.md SEC-F-70"
history:
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO: „mache weiter“ (2026-12-20), keine offene Frage (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:30:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Tests grün, ci/local steht aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker und Security-Audit G8 bestanden; Folgeticket TASK-169 für den Rest von SEC-F-70; ci/local grün (2347 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Antworten des Sprachbefehls „Gedächtnis zurücknehmen“ in Fehlerfällen korrigieren (SEC-F-70)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-156-162.md SEC-F-70
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [x] Bei Symlink oder Lauf ohne Änderungen sagt die Antwort nicht „alte Stände nicht mehr aufbewahrt“, sondern den wahren Grund
- [x] Wählen zwei Aufrufe gleichzeitig denselben Lauf, meldet der zweite „schon zurückgenommen“, nicht „0 Dateien“
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2347 passed, 13 skipped; Kritiker und Security-Audit: REVIEW/SECURITY-2026-12-20-task-156-163-166)_

## Notizen & Entscheidungen
- 2026-12-20: angelegt.

## Umsetzung und Nachweis
- 2026-12-20: Neue Unterarten von `RuecknahmeUnmoeglich` (`VorzustandFehlt`, `PfadUnzulaessig`, `LaufOhneAenderung`, Meldungstexte unverändert); `Gedaechtnis.zuruecknehmen_letzten` antwortet je Grund (Symlink/Pfad, Lauf ohne Änderungen, Vorzustand fehlt) und bei `schon_zurueckgenommen` „Das war schon zurückgenommen…“ statt „0 Dateien“. Änderungen: `core/gedaechtnis_schreiber.py`, `core/gedaechtnis.py`. Tests: `tests/test_ruecknahme_folge.py` (TASK-163). Nicht umgesetzt (nicht verlangt): erneute Auswahl unter der Sperre, wenn zwischen Auswahl und Sperre ein neuer KI-Lauf entsteht.
- Nachweis: `python -m pytest` (451 Tests der betroffenen Bereiche grün), `ruff check src tests` sauber. Offen: `ci/local` (Mensch/Kritiker), Freigabe durch Kritiker und Security-Auditor.
