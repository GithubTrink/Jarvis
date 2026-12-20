---
id: TASK-147
type: TASK
title: "Stufe 1a: Härtung Gedächtnis Welle 3: Sperre für stand.json, Vorschläge entdoppeln, Aufbewahrung der Pläne, Randfälle"
level: C
parent: EPIC-181
depends_on: [TASK-121, TASK-122, TASK-124]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde Welle 3 (Kritiker, Security-Audit 2026-12-19)"
  summary: "docs/reviews/REVIEW-2026-12-19-gedaechtnis-121-124.md F-02, F-03, F-04, F-07, F-08, F-09; SEC-F-18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten zu Welle 3" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Härtung Gedächtnis Welle 3: Sperre für stand.json, Vorschläge entdoppeln, Aufbewahrung der Pläne, Randfälle
- **Quelle:** docs/reviews/REVIEW-2026-12-19-gedaechtnis-121-124.md F-02, F-03, F-04, F-07, F-08, F-09; SEC-F-18
- **Hinweis:** Bündelt die mittleren und niedrigen Befunde des Kritikers zu TASK-121 bis 124.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] `Schreiber.stand_setze()` schreibt `stand.json` nur unter der Schreibsperre; kein Eintrag geht bei gleichzeitigen Läufen verloren (F-02, Test mit zwei Schreibern)
- [ ] Ein Vorschlag zu `MEMORY.md` (Handänderung oder Sperre) wird nicht bei jedem Lauf erneut angehängt (F-03, Test)
- [ ] `brain/.gk/plaene/` hat eine Aufbewahrungsfrist (Vorgabe 30 Tage, Aufgabe in TASK-136) und „Vergiss …“ erfasst die Pläne (F-04, SEC-F-18)
- [ ] `kurz_setzen` ersetzt den Abschnitt unabhängig vom Leerraum, der alte Stand ist im Journal rückführbar; „nächstliegender Bereich bis zur Bestätigung“ hat einen Test (F-08)
- [ ] Auslöser für neue Themen prüft auch einzelne Tags (F-09); `## Immer wichtig` ist auf 10 Zeilen begrenzt; ADR stellt klar, was „fester Systemtext“ bedeutet (F-07)
- [ ] Aufträge Tagesabschluss, Tag-Pflege und Proben sind mit Vorrang in der Kontingentreihenfolge angelegt oder bewusst auf TASK-126/136 verschoben (Vermerk im Ticket)
- [ ] Tests mit Fake-Modell/Fake-Transport; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Befunden zu Welle 3 (Entwurf der Kriterien, Freigabe durch den PO steht aus).
- 2026-12-19: Aus dem dritten Durchgang zu TASK-122 (niedrig): D-01 Umbenennen von `## Themen` durch den Menschen lässt die Liste als Notizen kürzen; D-02 nach zu großem Notizenbereich fallen folgende Abschnitte ganz weg; D-03 überlange Zeile in `## Immer wichtig` fällt ganz weg statt gekürzt zu werden. Außerdem Z-02 (Plan ohne `schema` gilt als Schema 1, `auftrag` ungeprüft) und Z-03 (`zaehler.json` ohne Dateisperre, siehe TASK-146).
