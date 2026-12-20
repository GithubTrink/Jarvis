---
id: TASK-161
type: TASK
title: "Stufe 1a: Testlücken Obsidian-Prüfer, Archiv-Kopfschema, Notbremse, Handänderung (K F-05, F-06, F-08, F-09)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-05, F-06, F-08, F-09"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "umgesetzt bis auf F-06 (braucht eine Zeile im Schreiber), Kritiker und Security-Auditor ausstehend (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker bestanden (F-09 Notiz korrigiert); Security-Audit G8 bestanden; F-08 als Folgeticket; ci/local grün (2296 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Testlücken Obsidian-Prüfer, Archiv-Kopfschema, Notbremse, Handänderung (K F-05, F-06, F-08, F-09)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-130-131-125.md F-05, F-06, F-08, F-09
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [x] Eigenschaftstest des Obsidian-Prüfers deckt die fünf Operationen aus TASK-125 ab
- [x] Der Prüflauf prüft auch `_archiv/` gegen das Kopfschema
- [x] Notbremse-Test reicht bis zur Übernahme durch den Kern nach der Frist
- [x] Test mit handgeändertem Ziel bei Verschieben/Zusammenführen
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2296 passed, 13 skipped; Kritiker und Security-Audit: Berichte REVIEW/SECURITY-2026-12-20-task-156-162)_

## Notizen & Entscheidungen
- 2026-12-20: angelegt.

## Umsetzung / Nachweis
- F-05: `tests/test_vaultpruefer.py::test_eigenschaftstest_nach_den_fuenf_strukturellen_operationen_keine_befunde` (Veraltet, Verschieben, Teilen, Zusammenführen, Archivieren, Teilen unter dem Namen eines archivierten Themas); grün, Archivstand wird mitgeprüft.
- F-08: neue Datei `tests/test_notbremse_rueckfall.py`: Auftrag bleibt bei aktiver Notbremse liegen, nach `vorspulen(Frist)` und `gk_pflege()` liegt er im Rückfall, Tagesnotiz und Eingangsvermerk entstehen.
- F-09: `tests/test_operationen_teil2.py` (angehängt): Ziel B handgeändert bei `fakt_verschieben` und `themen_zusammenfuehren` → `mensch_geaendert`, beide Dateien unverändert, im nächsten Lauf `ok`.
- **F-06 umgesetzt (Kriterium 2):** `_pruefe_datei` prüft auch `_archiv/`-Themendateien gegen das Kopfschema; der Test `test_pruefung_nimmt_archivdateien_gegen_das_kopfschema_in_die_pflicht` (`tests/test_notbremse_rueckfall.py`) ist grün, ohne `xfail` (Korrekturrunde 1, Kritiker F-09).
- Offen: `ci/local`, Kritiker und Security-Auditor.
