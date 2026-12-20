---
id: TASK-150
type: TASK
title: "Stufe 1a: Härtung Modellzugang: unlesbare Preise bei :free (F-14)"
level: B
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-14"
history:
  - { ts: 2026-12-20T02:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T20:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO: „ja, mach weiter“ (2026-12-20), Freigabe zur Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T21:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Umsetzung (Zeit geschätzt)" }
  - { ts: 2026-12-20T21:20:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Tests grün, ruff grün; ci/local läuft beim Commit durch den Hauptagenten (Zeit geschätzt)" }
  - { ts: 2026-12-20T23:30:00Z, by: R4-BE, event: status, from: review, to: done, note: "ci/local grün (2588 bestanden); Prüfungen abgeschlossen, Berichte unter docs/reviews/" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Modellzugang: unlesbare Preise bei :free (F-14)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-14
- Hinweis: seit TASK-120; `ist_frei` wertet unlesbare Preise zusammen mit `:free` als frei.
- Abgrenzung: `gk/katalog.py` `ist_frei`, Lesen der Preisfelder.

## Akzeptanzkriterien
- [x] Ein Modell mit der Kennung `:free` und unlesbarem Prompt- oder Completion-Preis (z. B. `"0.00000000000015"`, `"1000"`) gilt nicht als frei; fehlende Preise bleiben getrennt behandelt (Test)
- [x] Verhalten frisch und aus der Ablage identisch
- [x] `ci/local` grün

## Umsetzung und Nachweis
- `src/jarvis/gk/katalog.py`: neue `_hauptpreis`; `preis_prompt`/`preis_completion` sind `None` nur bei fehlendem Feld oder `null`, bei Unlesbarem `"?"`. `ist_frei` wertet `"?"` als nicht frei (kein `(None, None)` mehr). Aus der Ablage bleibt `"?"` erhalten (wird beim Lesen wieder `"?"`), `None` bleibt `None`.
- Tests (`tests/test_modellzugang_haertung.py`): `test_free_mit_unlesbarem_hauptpreis_gilt_nicht_als_frei_frisch_und_aus_der_ablage` (8 Fälle: 14 Nachkommastellen, `"1000"`, `"abc"`, einseitig unlesbar, `"$0"`), `test_fehlende_hauptpreise_bleiben_bei_free_frei_auch_aus_der_ablage`.
- Test zuerst: vor der Änderung 6 von 8 Fällen rot (`ist_frei(...) is True`), das Fehlend-Test grün; danach 211 passed (haertung, freier_zugang, zugang_zustand), `ruff check src tests` grün.
- Offen: `ci/local` beim Commit.

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).

## Korrekturrunde 1 (Kritiker, 2026-12-20)
Status bleibt `review`. **F-09:** Die Katalogablage trägt ein Schema (`schema: 2`); eine Ablage ohne oder mit altem Schema gilt als unbrauchbar (nichts gilt aus ihr als frei) und wird neu abgerufen. Test `test_ablage_mit_altem_schema_…` in `tests/test_modellzugang_haertung.py` (vor der Änderung rot).
