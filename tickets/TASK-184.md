---
id: TASK-184
type: TASK
title: "Testsammlung unabhängig von der echten Nutzerkonfiguration: Konfiguration beim Import nicht aus ~/.config/jarvis laden (F-01, SEC-F-92)"
level: B
parent: STORY-013
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: bug
  trigger: "Kritiker F-01 und Security SEC-F-92, 2026-12-22"
  summary: "docs/reviews/REVIEW-2026-12-22-task-171-173-174.md, docs/reviews/SECURITY-2026-12-22-task-171-173.md"
history:
  - { ts: 2026-12-22T13:00:00Z, by: R4, event: created, to: ready, note: "aus F-01/SEC-F-92; PO-Auftrag 2026-12-22 „mach den Fix für F-01“" }
  - { ts: 2026-12-22T13:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Test zuerst" }
  - { ts: 2026-12-22T13:30:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Fix in tests/conftest.py, ci/local grün mit vorhandener Nutzerkonfiguration; Kritiker steht aus" }
  - { ts: 2026-12-22T16:00:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker bestanden G4 (docs/reviews/REVIEW-2026-12-22-task-174-184.md), ci/local grün; Reste F-04/F-05 als TASK-189" }
---

## Beschreibung
- **Ziel:** Sieben Testmodule rufen `lade()` beim Import auf (`KONF = lade()`). Beim Einsammeln ist die Umlenkung der XDG-Verzeichnisse (Fixture `_leitplanken`) noch nicht aktiv. Existiert eine echte `~/.config/jarvis/*.yaml`, liest `lade()` sie, und die Leitplanke bricht die Sammlung ab (23 Fehler, `ci/local` rot). Die Sammlung soll unabhängig von der echten Nutzerkonfiguration laufen.
- **Ursache:** `tests/test_ausgabe.py:25`, `test_ausgabe_pdf.py:24`, `test_app.py:40`, `test_ausgabe_haertung.py:29`, `test_befehle.py:33`, `test_orchestrator.py:30`, `test_ruecknahme.py:241`.
- **Ansatz:** `tests/conftest.py` setzt `XDG_CONFIG_HOME` in `pytest_configure` auf ein leeres, temporäres Verzeichnis (Rechte 0700) und stellt es in `pytest_unconfigure` wieder her. Die Leitplanke bleibt unverändert (sie hält die echten Pfade beim Import fest) und wird nicht gelockert.
- **Abgrenzung:** Keine Änderung an Produktivcode, keine Änderung an den Leitplanken, keine Tests gelöscht oder abgeschwächt.

## Akzeptanzkriterien
- [x] Test `tests/test_sammeln_leitplanke.py`: Während der Sammlung zeigt `XDG_CONFIG_HOME` auf ein leeres temporäres Verzeichnis außerhalb der echten Pfade; gegen den alten Stand rot
- [x] Mit einer vorhandenen `~/.config/jarvis/gedaechtnis_ki.yaml` sammelt `pytest --collect-only tests/` ohne Fehler (Nachweis im Ticket)
- [x] Leitplanke unverändert: der bestehende Leitplankentest bleibt grün und es gibt keinen Zugriff auf die echte Konfiguration
- [x] `ci/local` grün (auch mit vorhandener Nutzerkonfiguration); Kritiker gibt frei *(ci/local grün: 2650 passed; Kritiker bestanden)*

## Notizen & Entscheidungen
- 2026-12-22: angelegt; Anlass war die vom PO gewünschte Datei `~/.config/jarvis/gedaechtnis_ki.yaml` (`aktiv: true`) für den Gerätetest TASK-120.

## Umsetzung und Nachweis
- Rot: `tests/test_sammeln_leitplanke.py` gegen den alten Stand: `XDG_CONFIG_HOME war beim Einsammeln nicht gesetzt` (1 failed).
- Fix: `tests/conftest.py` `pytest_configure` setzt `XDG_CONFIG_HOME` auf ein leeres Verzeichnis (0700, `tempfile.mkdtemp`), `pytest_unconfigure` stellt den Wert wieder her und löscht es. `tests/leitplanken.py` unverändert.
- Grün: `pytest --collect-only tests/` mit vorhandener `~/.config/jarvis/gedaechtnis_ki.yaml`: 2716 Tests ohne Fehler (vorher 23 Fehler). `ci/local` mit vorhandener Datei: 2650 passed, 13 skipped (6:42 min). Es bleiben keine `jarvis-sammeln-*`-Ordner in /tmp.
