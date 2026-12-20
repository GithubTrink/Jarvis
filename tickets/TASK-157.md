---
id: TASK-157
type: TASK
title: "Stufe 1a: Härtung Rücknahme: Teilwirkung bei gesperrtem Eingang/kaputter notbremse.json, Symlinkordner, Rücknahme einer Rücknahme (SEC-F-60, SEC-F-63, SEC-F-65, F-03)"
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
  summary: "docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-60, SEC-F-63, SEC-F-65; docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-03"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung und gezielte Tests grün; ci/local, Kritiker und Security-Auditor stehen aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker F-01 (Sprachbefehl wählt nur Läufe mit Wirkung auf Themen/Register) behoben, Security-Audit G8 bestanden; SEC-F-70 als Folgeticket; ci/local grün (2296 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Rücknahme: Teilwirkung bei gesperrtem Eingang/kaputter notbremse.json, Symlinkordner, Rücknahme einer Rücknahme (SEC-F-60, SEC-F-63, SEC-F-65, F-03)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-130-131-125.md SEC-F-60, SEC-F-63, SEC-F-65; docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-03
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [x] Gesperrter `_eingang/vorschlaege.md` mit Konflikt und kaputte `notbremse.json` brechen die Rücknahme nicht nach Teilwirkung ab; Meldungen von Kommandozeile, Sprachbefehl und Prüflauf stimmen (SEC-F-60)
- [x] `_ruecknahme_ziel` prüft Symlinks auf jedem Pfadteil (SEC-F-63)
- [x] Rücknahme einer reinen Rücknahme zählt nicht für die Notbremse (SEC-F-65)
- [x] Sprachbefehl-Rücknahme betrifft nur Themendateien und Register; was darüber hinaus zurückgeht oder bleibt, nennt die Antwort ausdrücklich (PO 2026-12-20, F-03)
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2296 passed, 13 skipped; Kritiker und Security-Audit: Berichte REVIEW/SECURITY-2026-12-20-task-156-162)_

## Umsetzung und Nachweis
- Rot zuerst: `tests/test_ruecknahme_haertung.py` (gesperrter Eingang, kaputte `notbremse.json`, Symlinkordner, Rücknahmelauf, Umfang des Sprachbefehls); danach grün.
- SEC-F-60: `Lauf.zuruecknehmen` fängt Fehler beim Ablegen der Konflikt-Vorschläge ab (`Ruecknahme.vorschlag_abgelegt`), schreibt Marke (`teilweise`) und zählt die Notbremse; ein Zählfehler wird vermerkt (`notbremse_nicht_gezaehlt`) statt abzubrechen. `Notbremse` liest `anzahl` nur als echten nichtnegativen `int` (sonst 0). CLI meldet `teilweise` mit Exit 0 und Konfliktzahl; die Sprachantwort nennt den gesperrten Eingang statt „nicht mehr aufbewahrt“; der Prüflauf-Hinweis sagt bei gescheiterter Rücknahme „nicht zurückgenommen“ (`arbeiter._pruefe_nach_schreiben`).
- SEC-F-63: `_ruecknahme_ziel` prüft jedes Pfadglied auf Symlink (`RuecknahmeUnmoeglich`, vor jeder Wirkung).
- SEC-F-65: Lauf ohne Änderungen (auch reiner Rücknahme-Lauf) → `RuecknahmeUnmoeglich("Lauf ohne Änderungen")`, keine Marke, keine Zählung; CLI Exit 1.
- F-03: `Lauf.zuruecknehmen(…, nur=…)`; `zuruecknehmen_juengsten` nimmt nur Themendateien (aktiv und `_archiv/`), `MEMORY.md`, `Tags.md` und das Tag-Register zurück; `Ruecknahme.geblieben` nennt, was bleibt (Tagesnotiz, Profil/Merkpunkte, sonstiges), die Antwort sagt es ausdrücklich. Kommandozeile und Prüflauf nehmen weiter den ganzen Lauf zurück.
- Angepasst (kein Abschwächen, Folge der PO-Entscheidung): `tests/test_ruecknahme.py::test_wirkung_nimmt_juengsten_ki_lauf_zurueck…` erwartete, dass der Sprachbefehl auch `memory/alt.md` wiederherstellt; jetzt bleibt sie entfernt und die Antwort nennt das Profil.
- Offen: `ci/local` und die Freigabe von Kritiker und Security-Auditor (Aufrufer).

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen (F-03):** „Gedächtnis zurücknehmen“ entfernt auch Tagesnotiz, Profil-Merkpunkte und `memory/journal.jsonl` des Abschnitts, ohne Rückfall; Varianten a/b/c im Bericht.
- 2026-12-20: **PO-Entscheidung** (Empfehlung übernommen): Die Rücknahme per Sprachbefehl betrifft nur Themendateien und Register; alles andere bleibt oder die Antwort nennt es ausdrücklich.

## Korrekturrunde 1 (2026-12-20)
- Kritiker F-01 / SEC-F-66 umgesetzt: `zuruecknehmen_juengsten` wählt nur KI-Läufe, die in Themen oder Register etwas geändert haben; `Lauf.zuruecknehmen(nur=…)` lehnt einen Lauf ohne Änderung im Umfang ab (`RuecknahmeUnmoeglich("Lauf ohne Änderungen")`), ohne Marke und ohne Notbremsen-Zählung. Die Kommandozeile nimmt einen solchen Lauf weiter ganz zurück.
- Tests (zuerst rot): `tests/test_ruecknahme_haertung.py::test_sprachbefehl_ignoriert_lauf_ohne_aenderung_in_themen_und_register`, `…_nimmt_den_juengsten_lauf_mit_wirkung_im_umfang`, `test_zuruecknehmen_mit_umfang_ohne_treffer_ist_unmoeglich_ohne_marke_und_zaehlung`.
- Offen (PO): Teil-Rücknahme eines gemischten Laufs setzt weiter die Marke für den ganzen Lauf (Kritiker F-01 Punkt 3); SEC-F-70 als Folgeticket.
