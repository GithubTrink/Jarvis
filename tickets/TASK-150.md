---
id: TASK-150
type: TASK
title: "Stufe 1a: Härtung Modellzugang: unlesbare Preise bei :free (F-14)"
level: B
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-14"
history:
  - { ts: 2026-12-20T02:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Modellzugang: unlesbare Preise bei :free (F-14)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-14
- Hinweis: seit TASK-120; `ist_frei` wertet unlesbare Preise zusammen mit `:free` als frei.
- Abgrenzung: `gk/katalog.py` `ist_frei`, Lesen der Preisfelder.

## Akzeptanzkriterien
- [ ] Ein Modell mit der Kennung `:free` und unlesbarem Prompt- oder Completion-Preis (z. B. `"0.00000000000015"`, `"1000"`) gilt nicht als frei; fehlende Preise bleiben getrennt behandelt (Test)
- [ ] Verhalten frisch und aus der Ablage identisch
- [ ] `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).
