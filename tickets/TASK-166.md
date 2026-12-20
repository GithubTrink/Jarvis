---
id: TASK-166
type: TASK
title: "Stufe 1a: Teil-Rücknahme per Sprachbefehl bei gemischten Läufen: Marke für den Rest des Laufs (K F-01 Punkt 3)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-156-162.md F-01"
history:
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidung 2026-12-20, Freigabe (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:30:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Tests grün, ci/local steht aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T20:00:00Z, by: R4, event: status, from: review, to: in-arbeit, note: "Kritiker F-04/F-05 (PO-Entscheidung Notbremse je Lauf): zurück an die Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T21:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Korrekturrunde umgesetzt, gezielte Tests grün; ci/local und Freigaben stehen aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T19:30:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker F-04/F-05 behoben (Notbremse je Lauf, eigener Status), Security-Audit G8 bestanden; ci/local grün (2347 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Teil-Rücknahme per Sprachbefehl bei gemischten Läufen: Marke für den Rest des Laufs (K F-01 Punkt 3)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-156-162.md F-01
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [x] Nach einer Teil-Rücknahme per Sprachbefehl bleibt der Rest des Laufs für die Kommandozeile zurücknehmbar (PO 2026-12-20: ja)
- [x] Umsetzung und Test entsprechend
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2347 passed, 13 skipped; Kritiker und Security-Audit: REVIEW/SECURITY-2026-12-20-task-156-163-166)_

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen:** Bei gemischten Läufen setzt die Teil-Rücknahme per Sprachbefehl heute die Marke für den ganzen Lauf; die Kommandozeile meldet danach „schon zurückgenommen“, obwohl Profil und Tagesnotiz geändert bleiben.
- 2026-12-20: **PO-Entscheidung:** ja, der Rest bleibt zurücknehmbar.

## Umsetzung und Nachweis
- 2026-12-20: Marke je zurückgenommenen Umfang: Eine Teil-Rücknahme (Sprachbefehl, `nur`) schreibt die Marke mit `umfang: teil`; `Lauf.zuruecknehmen` nimmt danach nur den Rest zurück (Dateien mit `ok`-Zeile der Teil-Rücknahme gelten als erledigt), eine volle Marke bleibt „schon zurückgenommen“. Bleibt nichts im Umfang übrig, antwortet es „schon zurückgenommen“ statt eines Fehlers. Die Notbremse zählt wie bisher je Rücknahme mit Wirkung. Änderungen: `core/gedaechtnis_schreiber.py` (`zuruecknehmen`). Tests: `tests/test_ruecknahme_folge.py` (6 Tests, TASK-166).
- Nachweis: `python -m pytest` (451 Tests der betroffenen Bereiche grün), `ruff check src tests` sauber. Offen: `ci/local` (Mensch/Kritiker), Freigabe durch Kritiker und Security-Auditor.
- 2026-12-20: **PO-Entscheidung (b), Notbremse:** Die Notbremse zählt je Lauf, nicht je Rücknahme. Wird erst per Sprachbefehl ein Teil und dann per Kommandozeile der Rest desselben Laufs zurückgenommen, zählt das einmal.

## Korrekturrunde 2026-12-20 (Kritiker F-04, F-05, F-08, F-09)
- **F-05:** `Notbremse.zaehle_ruecknahme(lauf=None)` führt je Tag die Liste der gezählten Läufe (`laeufe` in `notbremse.json`); derselbe Lauf zählt nicht erneut. Ohne Kennung zählt es wie bisher, ein älterer Zustand ohne `laeufe` bleibt lesbar. `Lauf.zuruecknehmen` übergibt die Lauf-Kennung. Bestandstest `test_rest_nach_teil_ruecknahme_…` schrieb `anzahl == 2` fest (die alte Regel je Rücknahme); er erwartet jetzt 1, begründet mit dieser PO-Entscheidung.
- **F-04:** `Schreiber.laeufe` liefert für Läufe mit offenem Rest (Marke `umfang: teil`) den Status `teilweise_zurueckgenommen`, nach der Rest-Rücknahme `zurueckgenommen`. Bestandstest `test_sprachbefehl_nimmt_nur_themendateien_…` (test_ruecknahme_haertung) erwartete für die Teil-Rücknahme noch `zurueckgenommen`; er erwartet jetzt den neuen Status (Folge der PO-Vorgabe F-04).
- **F-08:** Schranke im Zwischenspeicher-Test prüft jetzt, dass eine unveränderte Altdatei nicht neu geparst wird; toter Assert im Test zu 163 entfernt; der Dialogtest prüft in der Antwort „Eingang“ und „Wortlaut“.
- **F-09 (aus TASK-165/163/166):** doppelter Eingangsvorschlag nach Teil-Rücknahme entfällt (Konflikt mit früherem Vorschlag wird nicht erneut abgelegt); Zwischenspeicher entfernt Einträge mit `pop(…, None)`; Titel von TASK-164 korrigiert.
- **SEC-F-74 (TASK-165):** Zwischenspeicher-Schlüssel enthält `st_ino` und `st_ctime_ns`; `journal_zeilen` liefert Kopien der Zeilen.
- Tests: `tests/test_vergiss_korrektur.py` (neu, Notbremse, Status, Vorschlag, Zwischenspeicher).
