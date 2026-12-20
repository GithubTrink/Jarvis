---
id: TASK-172
type: TASK
title: "Ring-Puls: Test und Nachweis für SWR-UI-004 (Pulsieren nur während der Ausgabe, ≤ 3 Wechsel/s)"
level: B
parent: STORY-008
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
  - { ts: 2026-12-20T21:00:00Z, by: R4-BE, event: status, from: ready, to: review, note: "Test und Nachweis umgesetzt; ci/local und Kritiker offen" }
  - { ts: 2026-12-20T23:30:00Z, by: R4-BE, event: status, from: review, to: done, note: "ci/local grün (2588 bestanden); Prüfungen abgeschlossen, Berichte unter docs/reviews/" }
---

## Beschreibung
- **Ziel:** Ring-Puls: Test und Nachweis für SWR-UI-004 (Pulsieren nur während der Ausgabe, ≤ 3 Wechsel/s)
- **Quelle:** docs/reviews/ABNAHME-STUFE-1-2026-12-20.md
- **Abgrenzung:** nur die genannten Lücken; keine neue Funktion.

## Akzeptanzkriterien
- [x] QML-/Engine-Test belegt: Pulsieren nur während der Ausgabe und höchstens 3 Helligkeitswechsel je Sekunde
- [x] Bildfolge oder Messung als Nachweis unter reports/evidence/; Kriterientext zu SWR-UI-004 an die Entscheidung zum Ring angepasst
- [x] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt; PO-Delegation 2026-12-20: Freigabe zur Umsetzung.
Anlass: Abnahmeübersicht UI-004 Lücke.

## Umsetzung und Nachweis (2026-12-20)
- `src/jarvis/anzeige/qml/Main.qml`: `objectName: "kernSymbol"` am Ring (nur Testzugriff, keine Verhaltensänderung).
- `tests/test_anzeige_fenster.py::test_ring_puls_nur_beim_sprechen_und_hoechstens_drei_wechsel_pro_sekunde` (Test zuerst: rot, weil `kernSymbol` fehlte). Misst `puls` des Rings nach Wanduhr: still in zuhoeren/arbeiten/mute; beim Sprechen volle Spanne 0..1; Richtungswechsel je Ein-Sekunden-Fenster ≤ 3; Steigung < 6/s (weicher Übergang, Sprung wäre > 20/s); nach dem Sprechen bleibt der Wert stehen.
- Messung (Lauf mit `JARVIS_EVIDENZ_DIR`): 2 Wechsel/s, Steigung max. 4,2/s, Spanne 0,00..1,00. Nachweis: `reports/evidence/TASK-172/` (Messreihe CSV, Messprotokoll, Bildfolge des Rings unter xvfb/offscreen).
- Kriterientext: STORY-008 (UI-004) auf „Ring“ angepasst. `requirements/software.yaml` (SWR-UI-004 „Hintergrund“) ist PO-Sache und unverändert; Vorschlag: „Der Ring pulsiert während der Sprachausgabe …“.
- Offen: `ci/local`, Kritiker.

## Korrekturrunde 1 (Kritiker, 2026-12-20)
Status bleibt `review`. **F-06:** Der Ring-Puls-Test misst nach Wanduhr und trägt jetzt den Marker `zeit` (läuft damit getrennt von der schnellen Suite). **F-07:** Der Test leert vor dem Schreiben der Nachweise `SWR-UI-004_*` im Evidenzordner; die Bilder des älteren Laufs (19:21) sind aus `reports/evidence/TASK-172/` entfernt, es bleibt ein Lauf (24 Bilder, CSV, Messprotokoll).
