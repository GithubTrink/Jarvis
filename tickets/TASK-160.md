---
id: TASK-160
type: TASK
title: "Stufe 1a: Themenpflege-Planer sieht Dateinamen und Faktanker; `ersetzt_durch_text` erreichbar (K F-04, F-07 TASK-125)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-04, F-07"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "umgesetzt, Kritiker und Security-Auditor ausstehend (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker F-02 behoben (`ersetzt_durch_text` auch aus dem Schreiber entfernt, Kriterientext wiederhergestellt); Security-Audit G8 bestanden; ci/local grün (2296 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Themenpflege-Planer sieht Dateinamen und Faktanker; `ersetzt_durch_text` erreichbar (K F-04, F-07 TASK-125)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-04, F-07
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [x] PO-Entscheidung liegt vor (2026-12-20): Planer sieht Dateinamen und Faktanker, keine Quelltexte
- [x] Die fünf Operationen aus TASK-125 sowie `kurz_setzen`/`verweis_setzen` sind für ein echtes Modell ansteuerbar (Test mit Fake-Modell)
- [x] `ersetzt_durch_text` wird gestrichen, bis es Bedarf gibt (PO 2026-12-20)
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2296 passed, 13 skipped; Kritiker und Security-Audit: Berichte REVIEW/SECURITY-2026-12-20-task-156-162)_

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Fragen offen:** Datenumfang für den Planer; Schicksal von `ersetzt_durch_text`.
- 2026-12-20: **PO-Entscheidung** (Empfehlung übernommen): Dateinamen und Faktanker sichtbar, keine Quelltexte; `ersetzt_durch_text` entfällt vorerst.

## Umsetzung / Nachweis
- Test zuerst: `tests/test_themenpflege_planer.py` rot (Auftrag ohne `stamm`/`fakten`, Prompt nannte `ersetzt_durch_text`), danach grün.
- Auftrag `themenpflege`: je aktivem Thema `stamm` (nur Form `memory_[a-z0-9äöüß_-]+`) und `fakten` (nur Anker `f-xxxxxx`, höchstens 100); keine Faktentexte, keine Quelltexte. Dateinamen und Anker mit abweichender Form bleiben draußen (Daten, nie Anweisungen; TASK-152). `gk/pflegehinweise.py` (`Auswahl.anker`, Formprüfung), `gk/themenpflege.py`, Systemtext in `gk/planer.py`.
- `ersetzt_durch_text`: aus Prompt gestrichen, im Planer nicht zulässig und (Korrekturrunde 1, Kritiker F-02) auch im Schreiber entfernt (`_FELDER`, Prüfung, Wirkung, `_auffaellig`); der Schreiber lehnt ein Feld dieses Namens als unbekannt ab (`test_operationen_teil2.py::test_fakt_veraltet_mit_ersatz_legt_den_neuen_fakt_an`, umgestellt auf Ablehnung). Kriterientext wieder auf den Freigabestand gesetzt.
- Ende-zu-Ende mit Fake-Modell, das nur Namen und Anker aus dem Datenblock nennt: `kurz_setzen`, `verweis_setzen`, `fakt_veraltet`, `fakt_verschieben`, `themen_zusammenfuehren` (Hinweis Ähnlichkeit), `thema_archivieren` (Hinweis 180 Tage), `thema_teilen` (Hinweis Größe + Teilgruppe) laufen mit Status `ok`; strukturelle Operationen bleiben an Hinweise gebunden (TASK-158).
- Bestandstest angepasst: `tests/test_themenpflege.py` (erwartete Themenform um `stamm` und `fakten` ergänzt).
- Offen: `ci/local`, Kritiker und Security-Auditor.
