---
id: TASK-175
type: TASK
title: "Testschärfung Stufe 1: CORE-001, CORE-008, CORE-015, CORE-019, UI-006, MEM-001, MEM-006, VOICE-008"
level: B
parent: EPIC-002
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: improvement
  trigger: "Abnahmeübersicht 2026-12-20"
  summary: "docs/reviews/ABNAHME-STUFE-1-2026-12-20.md"
history:
  - { ts: 2026-12-20T20:30:00Z, by: R4, event: created, to: ready, note: "aus docs/reviews/ABNAHME-STUFE-1-2026-12-20.md; PO-Delegation 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T21:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (ohne SWR-UI-006, das macht TASK-176)" }
  - { ts: 2026-12-20T21:45:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Tests geschärft; SWR-UI-006 und ci/local/Freigabe stehen aus" }
  - { ts: 2026-12-20T23:30:00Z, by: R4-BE, event: status, from: review, to: done, note: "ci/local grün (2588 bestanden); Prüfungen abgeschlossen, Berichte unter docs/reviews/" }
---

## Beschreibung
- **Ziel:** Testschärfung Stufe 1: CORE-001, CORE-008, CORE-015, CORE-019, UI-006, MEM-001, MEM-006, VOICE-008
- **Quelle:** docs/reviews/ABNAHME-STUFE-1-2026-12-20.md
- **Abgrenzung:** nur die genannten Lücken; keine neue Funktion.

## Akzeptanzkriterien
- [x] SWR-CORE-001 prüft `systemtext()` statt einer toten Konstante (Konstante entfernt); SWR-CORE-008-Test prüft wirklich 19/20 (oder trägt einen ehrlichen Namen); `test_uhr.py` trägt nicht die ID CORE-019, und ein Test belegt Änderung von Befehlswort, Satzgrenze und Modellname nach Neustart
- [x] SWR-UI-006: Fake-Test für die Rückfrage ohne Zeitraum, die letzte Prüfung greift (Operatorrangfolge korrigiert)
- [x] SWR-CORE-015: Sollwert-Test mit allen vier Tokenarten, doppelte Kostenformel zusammengeführt; SWR-MEM-001: Prüfung gegen das Budget; SWR-MEM-006: Wortlaut im Datensatz; SWR-VOICE-008 auch über `jarvis_home()`
- [x] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt; PO-Delegation 2026-12-20: Freigabe zur Umsetzung.
Anlass: Abnahmeübersicht „irreführende Tests“ und Teilbelege.

- 2026-12-20 (UI-006 erledigt, R4-BE): `tests/test_verlauf.py`: neuer Fake-Test `test_ui006_zeig_den_verlauf_ohne_zeitraum_loest_die_rueckfrage_aus_und_oeffnet_kein_fenster` (Rückfrage gesprochen, kein `fenster_oeffnen`, ein Modellaufruf) und `…_verlauf_zeigen_ohne_zeitraum_vom_modell_oeffnet_kein_fenster`; die letzte Prüfung im UI-006-Test hat jetzt Klammern (`a and (b or c)`). Die übrigen Punkte von TASK-175 sind offen, Status unverändert.

## Umsetzung (2026-12-20)
Test zuerst bzw. nur Tests geschärft; kein Test gelöscht oder abgeschwächt.
- **CORE-001:** `tests/test_dialog.py::test_swr_core_001_regel_nachfragen_statt_raten` prüft jetzt `prompt.systemtext(3)` („nachfragen statt raten“, „Sprechtext ist dann die Rückfrage“, „rueckfrage ist true“); die tote Konstante `REGEL_NACHFRAGEN` ist aus `src/jarvis/core/dialog.py` entfernt (kein weiterer Verweis).
- **CORE-008:** `tests/test_befehle.py` Test umbenannt in `test_swr_core_008_logik_weiter_zaehlt_19_von_20_fake_texten_keine_aufnahmen` (Inhalt unverändert; er belegt nur die Zähllogik, die 20 echten Aufnahmen bleiben Messlauf M5, REVIEW-2026-12-18-task-024 F-01). Begründung der Umbenennung: ehrlicher Name statt vorgetäuschter Aufnahmen.
- **CORE-019:** `tests/test_uhr.py`: alle `test_swr_core_019_*` zu `test_uhr_*` umbenannt (sie prüfen die Uhr, nicht die Konfiguration). Neu `tests/test_konfiguration.py::test_swr_core_019_befehlswort_satzgrenze_und_modellname_wirken_nach_neustart` (Nutzerdateien befehle/antwort/modelle.yaml, neues `lade()`, Befehlswort wird vom `Befehlssatz` erkannt).
- **CORE-015:** Eine Kostenformel: `jarvis.model.laufkosten.kosten_usd(preis, nutzung)`; `Anfrageprotokoll.kosten_usd` und `Laufkosten._buche` nutzen sie. Neu `tests/test_app.py::test_swr_core_015_sollwert_mit_allen_vier_tokenarten_fuer_beide_wege` (Sollwert 1,30 USD von Hand, ≤ 1 %, beide Wege).
- **MEM-001:** `tests/test_gedaechtnis.py::test_mem001_verdichtung_...` prüft zusätzlich Dialog vorher > Budget, nachher ≤ Budget (`verdichten_ab_zeichen = 400`).
- **MEM-006:** `tests/test_verlauf.py::test_mem006_...` legt zusätzlich 7 Tage Wortlaut (14 Beiträge) im Datensatz an und prüft, dass er auffindbar ist; die Messung bleibt Median < 0,2 s (Lauf ohne Nebenlast = M7).
- **VOICE-008:** `tests/test_debug_audio.py::_alle_dateien` durchsucht Debugverzeichnis und gesamtes `jarvis_home()`.
- **UI-006:** erledigt in diesem Ticket als Fake-Test (die Rückfrage wird gesprochen, kein Fenster öffnet sich). Ob das echte Modell ohne Zeitraum zurückfragt, ist eine Messung (M1, TASK-177), kein Teil dieses Kriteriums (Kritiker F-10).

### Nachweis
`pytest` (gezielt) test_konfiguration, test_uhr, test_dialog, test_befehle, test_app, test_protokoll, test_kostenbuch, test_verlauf, test_debug_audio, test_gedaechtnis: grün bis auf `test_gedaechtnis.py::test_mem003_…` und `::test_a8_hoechstens_…` (FileNotFoundError `memory/users/stefan.md`; hängt an den ungebuchten Änderungen in `src/jarvis/core/gedaechtnis.py` anderer Arbeiten, nicht an TASK-175). `ruff`: keine Fundstellen in den hier geänderten Dateien (Fundstellen nur in fremden Dateien).
