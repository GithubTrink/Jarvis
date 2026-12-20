---
id: TASK-176
type: TASK
title: "Zwei instabile Anzeige-Tests unter Rechnerlast stabilisieren"
level: C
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
  - { ts: 2026-12-20T21:00:00Z, by: R4-BE, event: status, from: ready, to: review, note: "beide Tests unter Last (12 Busy-Loops auf 8 Kernen) stabil; ci/local und Kritiker offen" }
  - { ts: 2026-12-20T23:30:00Z, by: R4-BE, event: status, from: review, to: done, note: "ci/local grün (2588 bestanden); Prüfungen abgeschlossen, Berichte unter docs/reviews/" }
---

## Beschreibung
- **Ziel:** Zwei instabile Anzeige-Tests unter Rechnerlast stabilisieren
- **Quelle:** docs/reviews/ABNAHME-STUFE-1-2026-12-20.md
- **Abgrenzung:** nur die genannten Lücken; keine neue Funktion.

## Akzeptanzkriterien
- [x] `test_engine_rendert_grenzfaelle_…[absaetze_2000]` und `test_formel_wird_als_bild_gezeigt_…` sind unter Last (Load > 8) stabil (Wartebedingung statt fester Zeit oder Marker `zeit`)
- [x] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt; PO-Delegation 2026-12-20: Freigabe zur Umsetzung.
Anlass: Abnahmeübersicht, zwei Fehlschläge unter paralleler Last.

## Umsetzung und Nachweis (2026-12-20)
- Beide Fehlschläge reproduziert (12 Busy-Loops auf 8 Kernen): `absaetze_2000` 4,6 s Wanduhr statt < 1 s; Formel-Test lief in die 15-s-Frist (matplotlib baut beim ersten Lauf den Schriftcache).
- `test_engine_rendert_grenzfaelle_schnell_und_klein`: die Grenze misst jetzt Rechenzeit des Prozesses (`time.process_time() < 1.0`, unverändert streng, aber lastunabhängig) plus eine grobe Wanduhr-Obergrenze von 30 s gegen Hänger. Marker `zeit` bleibt.
- `test_formel_wird_als_bild_gezeigt_…`: Wartebedingung (Status Ready/Error) bleibt, Frist 15 s auf 90 s; die Prüfung selbst ist unverändert.
- Nachweis: beide Tests unter derselben Last grün. Offen: `ci/local`, Kritiker.
