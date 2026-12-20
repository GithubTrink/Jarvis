---
id: TASK-164
type: TASK
title: "Stufe 1a: `fakt_veraltet` und `fakt_verschieben` bei vielen Operationen je Lauf melden (SEC-F-71; PO: Meldung statt Bindung)"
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
  summary: "docs/reviews/SECURITY-2026-12-20-task-156-162.md SEC-F-71"
history:
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidung 2026-12-20, Freigabe (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:30:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Tests grün, ci/local steht aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker und Security-Audit G8 bestanden (SEC-F-71 geschlossen); ci/local grün (2347 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: `fakt_veraltet` und `fakt_verschieben` an Hinweise oder eine Menge je Lauf binden (SEC-F-71)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-156-162.md SEC-F-71
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [x] Führt ein Lauf viele `fakt_veraltet`/`fakt_verschieben` aus, bekommt der Mensch eine Meldung (Schwelle konfigurierbar, Standard 10 je Lauf); keine Bindung, keine Obergrenze (PO 2026-12-20)
- [x] Test: Schwelle überschritten → Meldung, Operationen laufen weiter; darunter keine Meldung
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2347 passed, 13 skipped; Kritiker und Security-Audit: REVIEW/SECURITY-2026-12-20-task-156-163-166)_

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen.** Hinweis: Die Obergrenze für strukturelle Operationen hatte der PO bei TASK-158 abgelehnt.
- 2026-12-20: **PO-Entscheidung:** Meldung statt Bindung oder Obergrenze.

## Umsetzung und Nachweis
- 2026-12-20: Konfigschlüssel `fakt_meldung_schwelle` (Standard 10) in `config/default/gedaechtnis_ki.yaml`, `GedaechtnisKiKonf`, Prüfung ≥ 1 in `config/laden.py`; `gk/__main__.py` reicht ihn an `Arbeiter(fakt_schwelle=…)`. Der Arbeiter zählt in der Themenpflege die ausgeführten `fakt_veraltet`/`fakt_verschieben`; mehr als die Schwelle je Lauf → Hinweis an die Anzeige (`hinweis_schreiben`) und Journalvermerk `meldung`/`viele_faktoperationen` (`Lauf.vermerke`). Keine Bindung, keine Obergrenze, alle Operationen laufen. Tests: `tests/test_ruecknahme_folge.py` (TASK-164). Hinweis: Bei fehlgeschlagener Prüfung (Lauf zurückgenommen) entfällt die Meldung, dort meldet bereits der Rücknahmehinweis.
- Nachweis: `python -m pytest` (451 Tests der betroffenen Bereiche grün), `ruff check src tests` sauber. Offen: `ci/local` (Mensch/Kritiker), Freigabe durch Kritiker und Security-Auditor.
