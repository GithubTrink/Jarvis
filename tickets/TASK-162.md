---
id: TASK-162
type: TASK
title: "Stufe 1a: Härtung Tag-Pflege: `schreibe_uebersicht` am Schreiber vorbei, Rücknahme-Grund, Handänderungen in Tags.md (F-06..F-08 TASK-126)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-132-126.md F-06, F-07, F-08"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T16:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO-Entscheidungen vom 2026-12-20 eingetragen, Freigabe zur Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung begonnen (Zeit geschätzt)" }
  - { ts: 2026-12-20T18:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung und gezielte Tests grün; ci/local und Freigaben stehen aus (Zeit geschätzt)" }
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker F-03/F-06 und SEC-F-69 behoben; Security-Audit G8 bestanden; ci/local grün (2296 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Tag-Pflege: `schreibe_uebersicht` am Schreiber vorbei, Rücknahme-Grund, Handänderungen in Tags.md (F-06..F-08 TASK-126)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-132-126.md F-06, F-07, F-08
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [x] `TagRegister.schreibe_uebersicht` ist entfernt oder läuft über den Schreiber; `tests/test_tags.py` umgestellt
- [x] Rücknahme nach späterer Registeränderung nennt einen eigenen Grund statt „von Hand geändert“
- [x] Handänderungen an Bereich/Synonymen/Anzahl in `Tags.md` werden als Vorschlag in `_eingang/` abgelegt statt still überschrieben (PO 2026-12-20)
- [x] `ci/local` grün; Kritiker und Security-Auditor geben frei  _(ci/local grün 2026-12-20: 2296 passed, 13 skipped; Kritiker und Security-Audit: Berichte REVIEW/SECURITY-2026-12-20-task-156-162)_

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen:** werden Handänderungen anderer Spalten überschrieben (heute) oder als Vorschlag abgelegt?
- 2026-12-20: **PO-Entscheidung** (Empfehlung übernommen): Handänderungen anderer Spalten werden als Vorschlag in `_eingang/` abgelegt, nicht überschrieben.

## Umsetzung und Nachweis
- 2026-12-20: `TagRegister.schreibe_uebersicht` entfernt (einziger Schreibweg: `Lauf.schreibe_tags_uebersicht`); `tests/test_tags.py` auf den Schreiber umgestellt, Test, dass die Methode fehlt.
- Handänderungen: `Lauf.uebernimm_tag_handaenderungen` vergleicht Bereich, Synonyme und Anzahl der Zeilen in `Tags.md` mit dem Stand, den der Schreiber zuletzt geschrieben hat (`stand.json`, Schlüssel `tags_md_zellen`; ohne Eintrag: mit dem Register). Abweichungen werden je Tag als Vorschlag `tag_handaenderung` in `_eingang/vorschlaege.md` abgelegt (einmalig); das Register bleibt, `Tags.md` wird wieder daraus erzeugt. Notiz und `fest` gelten weiter. Gesperrte oder vom Menschen verwaltete `Tags.md`: kein Vorschlag, Datei bleibt. Kopftext der Datei angepasst.
- Rücknahme: Konflikt an `tags.json` mit späterem Lauf im Journal nennt „Das Tag-Register wurde seit dem Lauf durch einen späteren Lauf geändert und nicht zurückgenommen“ statt „von Hand geändert“.
- Tests in `tests/test_tagpflege.py` (TASK-162). `ci/local` und Freigaben von Kritiker und Security-Auditor stehen aus.

## Korrekturrunde 1 (2026-12-20)
- Kritiker F-03: Nach der Rücknahme von `Tags.md` wird `stand.json` `tags_md_zellen` aus der wiederhergestellten Datei neu gesetzt (`_stelle_tabellenzellen_wieder_her`); kein falscher Vorschlag „Handänderung“ mehr. Test: `test_ruecknahme_eines_tag_laufs_loest_keinen_falschen_handaenderungs_vorschlag_aus`.
- Kritiker F-06: Der eigene Rücknahme-Grund „durch einen späteren Lauf geändert“ gilt auch für `Tags.md`. Test: `test_ruecknahme_nach_spaeterem_tag_lauf_nennt_auch_fuer_tags_md_den_eigenen_grund`.
- SEC-F-69: Ein gesperrter Eingang beim Ablegen eines Handänderungs-Vorschlags bricht weder `lauf_einmal` noch `_schleife` ab; Journalvermerk `tag_handaenderung` / `vorschlag_nicht_abgelegt`, der Maßstab wird trotzdem gemerkt. Test: `test_gesperrter_eingang_und_handaenderung_in_tags_md_brechen_den_arbeiter_nicht_ab`.
