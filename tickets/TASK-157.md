---
id: TASK-157
type: TASK
title: "Stufe 1a: Härtung Rücknahme: Teilwirkung bei gesperrtem Eingang/kaputter notbremse.json, Symlinkordner, Rücknahme einer Rücknahme (SEC-F-60, SEC-F-63, SEC-F-65, F-03)"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-60, SEC-F-63, SEC-F-65; docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-03"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Rücknahme: Teilwirkung bei gesperrtem Eingang/kaputter notbremse.json, Symlinkordner, Rücknahme einer Rücknahme (SEC-F-60, SEC-F-63, SEC-F-65, F-03)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-60, SEC-F-63, SEC-F-65; docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-03
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [ ] Gesperrter `_eingang/vorschlaege.md` mit Konflikt und kaputte `notbremse.json` brechen die Rücknahme nicht nach Teilwirkung ab; Meldungen von Kommandozeile, Sprachbefehl und Prüflauf stimmen (SEC-F-60)
- [ ] `_ruecknahme_ziel` prüft Symlinks auf jedem Pfadteil (SEC-F-63)
- [ ] Rücknahme einer reinen Rücknahme zählt nicht für die Notbremse (SEC-F-65)
- [ ] Sprachbefehl-Rücknahme betrifft nur Themendateien und Register; was darüber hinaus zurückgeht oder bleibt, nennt die Antwort ausdrücklich (PO 2026-12-20, F-03)
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen (F-03):** „Gedächtnis zurücknehmen“ entfernt auch Tagesnotiz, Profil-Merkpunkte und `memory/journal.jsonl` des Abschnitts, ohne Rückfall; Varianten a/b/c im Bericht.
- 2026-12-20: **PO-Entscheidung** (Empfehlung übernommen): Die Rücknahme per Sprachbefehl betrifft nur Themendateien und Register; alles andere bleibt oder die Antwort nennt es ausdrücklich.
