---
id: TASK-140
type: TASK
title: "Stufe 1a: Härtung Tags: Register typgeprüft lesen, Telefonnummern mit Wort davor, Registernamen als Daten im Prompt"
level: B
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "Review Welle 2, 2026-12-19"
  summary: "Kritiker TASK-113..115 F-01..F-06; Security SEC-F-11"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus Kritiker- und Security-Review Welle 2" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Tags: Register typgeprüft lesen, Telefonnummern mit Wort davor, Registernamen als Daten im Prompt
- **Quelle:** Kritiker TASK-113..115 F-01..F-06; Security SEC-F-11; Berichte unter `docs/reviews/` (2026-12-19)
- **Abgrenzung:** nur die genannten Funde.

## Akzeptanzkriterien
- [ ] Register mit falschen Typen (`synonyme: 5`, `anzahl: "viel"`) wirft nicht; Eintrag wird verworfen, Anfrage läuft
- [ ] `normalisiere_tag` verwirft Tags mit 7 oder mehr Ziffern
- [ ] `vorrat()` und `uebersicht()` lassen nur Namen zu, für die `normalisiere_tag(name) == [name]` gilt; Vorrat steht im Datenblock des Prompts (vor TASK-131)
- [ ] Abschnittswechsel geht nach Neustart nicht verloren; `_eingefroren` begrenzt; Docstring `sicherung.py` und Zählung „Wortwechsel“ korrigiert

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Reviews zu Welle 2.
