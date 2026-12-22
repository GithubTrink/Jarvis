---
id: TASK-185
type: TASK
title: "Maskierung der Datenblock-Marken: Ähnlichzeichen (＜ ＞ ﹤ ﹥) nach NFKC (SEC-F-93)"
level: B
parent: EPIC-181
depends_on: []
sprint: null
release: null
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Prüfung 2026-12-22"
  summary: "docs/reviews/REVIEW-2026-12-22-task-171-173-174.md, docs/reviews/SECURITY-2026-12-22-task-171-173.md"
history:
  - { ts: 2026-12-22T14:00:00Z, by: R4, event: created, to: backlog, note: "aus der Prüfung 2026-12-22, Härtung nach der letzten Ausbaustufe (PO-Auftrag 2026-12-22, Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** `maskiere` (`core/gedaechtnis_schreiber.py` ca. Z. 253-255) ersetzt nur ASCII-Klammern. Vollbreite und kleine Varianten (U+FF1C/FF1E, U+FE64/FE65) gehen durch und ergeben nach NFKC wieder `</gedaechtnis>` bzw. `<system>`. Die Maskierung muss auch diese Zeichen abdecken.
- **Quelle:** docs/reviews/REVIEW-2026-12-22-task-171-173-174.md, docs/reviews/SECURITY-2026-12-22-task-171-173.md
- **Abgrenzung:** nur die genannten Funde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Test zuerst: Fälle mit ＜／＞ und ﹤﹥ in Gedächtnisinhalt, die nach dem Prompt-Aufbau keine Marke ergeben; gegen den alten Stand rot
- [ ] Maskierung deckt Ähnlichzeichen ab (Normalisierung vor oder in `maskiere`); bestehende 37 Fälle bleiben grün
- [ ] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-22: angelegt, Eltern EPIC-181.
