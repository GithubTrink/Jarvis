---
id: TASK-159
type: TASK
title: "Stufe 1a: Leistung `Schreiber.laeufe` bei langem Journal (SEC-F-62)"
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
  summary: "docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-62"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung und gezielte Tests grün; ci/local, Kritiker und Security-Auditor stehen aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker bestanden; Zeitgrenzentests mit Marker zeit (F-07); Security-Audit G8 bestanden; F-10 als Folgeticket; ci/local grün (2296 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Leistung `Schreiber.laeufe` bei langem Journal (SEC-F-62)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-62
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [x] `Schreiber.laeufe` wächst nicht quadratisch mit dem Journal (Messung bei 4000 Läufen unter 1 s)
- [x] Die Rücknahme per Sprachbefehl hält die Schreibsperre nicht über die Auswertung des ganzen Journals
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2296 passed, 13 skipped; Kritiker und Security-Audit: Berichte REVIEW/SECURITY-2026-12-20-task-156-162)_

## Umsetzung und Nachweis
- Rot zuerst: `tests/test_ruecknahme_haertung.py` (Zeit bei 4000 Läufen, lineares Wachstum, Sperre nicht gehalten); vorher 12,7 s bei 4000 Läufen.
- `Schreiber.laeufe`: ein Durchgang, Zeilen je Lauf gruppiert (statt Filter je Lauf); gemessen 0,7 s bei 4000 Läufen/40 000 Zeilen unter Last (Rechner mit Last 17), etwa 2 s bei 10 000 Läufen (JSON-Lesen dominiert, linear).
- `zuruecknehmen_juengsten`: Auswahl des Laufs vor der Schreibsperre; unter der Sperre prüft `Lauf.zuruecknehmen` erneut (`schon_zurueckgenommen`, falls ein anderer Prozess schneller war).
- Hinweis: Die ursprüngliche Empfehlung „10 000 Läufe unter 1 s“ wird nicht erreicht (reines JSON-Parsen von 100 000 Zeilen); das Ticketkriterium (4000 Läufe) ist erfüllt. Ein Zwischenspeicher je Journaldatei wäre eine mögliche Folgemaßnahme.
- Offen: `ci/local` und die Freigabe von Kritiker und Security-Auditor (Aufrufer).

## Notizen & Entscheidungen
- 2026-12-20: angelegt (gemessen 12,7 s bei 4000 Läufen).

## Korrekturrunde 1 (2026-12-20)
- Kritiker F-07 umgesetzt: Beide Zeitgrenzentests tragen `@pytest.mark.zeit`; der Aufbau der langen Journale läuft einmal je Modul (Fixture `lange_journale`, Größen 500, 2000, 4000).
