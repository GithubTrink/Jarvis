---
id: TASK-143
type: TASK
title: "Stufe 1a: Aufbewahrung „Verlauf gelöscht“: Papierkorb 30 Tage, Erststand, ehrliche Antwort"
level: B
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: review
owner: R4-BE
change:
  reason: new_feature
  trigger: "Review Welle 2, 2026-12-19"
  summary: "Kritiker TASK-116/117 F-05; PO-Entscheidung nötig (Empfehlung: 30 Tage)"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus Kritiker- und Security-Review Welle 2" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Rot zuerst: test_antwort_auf_verlauf_loeschen_nennt_papierkorb_und_frist (Antwort war nur 'Verlauf gelöscht.'); Umsetzung: Antwort in orchestrator._gedaechtnis_befehl; Regression 1924 passed; test_gedaechtnis Erwartung an neuen Wortlaut angepasst (DEC-008)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Aufbewahrung „Verlauf gelöscht“: Papierkorb 30 Tage, Erststand, ehrliche Antwort
- **Quelle:** Kritiker TASK-116/117 F-05; PO-Entscheidung nötig (Empfehlung: 30 Tage); Berichte unter `docs/reviews/` (2026-12-19)
- **Abgrenzung:** nur die genannten Funde.

## Akzeptanzkriterien
- [x] PO legt die Aufbewahrungsdauer fest (Empfehlung: 30 Tage Papierkorb) – DEC-008: 30 Tage; Test `test_aufbewahrung_ist_30_tage`, `test_geloeschter_verlauf_liegt_im_papierkorb_und_bleibt_30_tage`
- [x] Antwort auf „Lösche den Verlauf“ nennt Papierkorb und Frist – `test_antwort_auf_verlauf_loeschen_nennt_papierkorb_und_frist`, `test_antwort_ohne_verlauf_verspricht_keinen_papierkorb`
- [x] Der Erststand hat eine festgelegte Aufbewahrung – Festlegung: bleibt dauerhaft, wird von `bereinige` nie gelöscht (Kommentar an `AUFBEWAHRUNG_TAGE`); `test_erststand_wird_nie_durch_die_bereinigung_geloescht`. Hinweis: Dauer „dauerhaft“ ist meine Auslegung, DEC-008 nennt den Erststand nicht ausdrücklich; PO bitte bestätigen.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Reviews zu Welle 2.
- PO-Entscheidung 2026-12-19 (DEC-008): Papierkorb 30 Tage, ehrliche Antwort; die Entscheidung ist hiermit getroffen.
