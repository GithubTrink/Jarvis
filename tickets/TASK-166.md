---
id: TASK-166
type: TASK
title: "Stufe 1a: Teil-Rücknahme per Sprachbefehl bei gemischten Läufen: Marke für den Rest des Laufs (K F-01 Punkt 3)"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-task-156-162.md F-01"
history:
  - { ts: 2026-12-20T17:40:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Teil-Rücknahme per Sprachbefehl bei gemischten Läufen: Marke für den Rest des Laufs (K F-01 Punkt 3)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-156-162.md F-01
- **Abgrenzung:** nur die genannten Befunde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] PO entscheidet, ob nach einer Teil-Rücknahme der Rest des Laufs für die Kommandozeile zurücknehmbar bleibt
- [ ] Umsetzung und Test entsprechend
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen:** Bei gemischten Läufen setzt die Teil-Rücknahme per Sprachbefehl heute die Marke für den ganzen Lauf; die Kommandozeile meldet danach „schon zurückgenommen“, obwohl Profil und Tagesnotiz geändert bleiben.
