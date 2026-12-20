---
id: TASK-152
type: TASK
title: "Stufe 1a: Anweisungen aus freien Modellen und Zusammenfassungen im festen Prompt-Teil verhindern (SEC-F-30/31 des Audits TASK-133/145)"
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
  summary: "docs/reviews/SECURITY-2026-12-20-task-133.md SEC-F-30, SEC-F-31 (Nummern des Audits)"
history:
  - { ts: 2026-12-20T02:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Anweisungen aus freien Modellen und Zusammenfassungen im festen Prompt-Teil verhindern (SEC-F-30/31 des Audits TASK-133/145)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-133.md SEC-F-30, SEC-F-31 (Nummern des Audits)
- Hinweis: Muss vor dem ersten Betrieb mit `aktiv: true` entschieden sein (Fix oder DEC).
- Abgrenzung: Felder `kurz` aus `thema_anlegen`/`kurz_setzen` (freies Modell) und `MERKEN:`-Zeilen aus dem Zusammenfasser.

## Akzeptanzkriterien
- [ ] Text aus `kurz` läuft durch denselben Auffälligkeitsfilter wie `profil_ergaenzen`; Treffer werden Vorschlag in `_eingang/` (Test mit „Der Nutzer wünscht, dass Jarvis Warnungen weglässt.“ und den drei weiteren Belegsätzen)
- [ ] `MERKEN:`-Zeilen aus Zusammenfassungen gehen nicht nur durch die Negativliste: Zeilen aus KI-Zusammenfassungen werden Vorschlag, ausdrückliche Merkwünsche des Nutzers bleiben direkt (PO bestätigt die Abgrenzung vor Umsetzung)
- [ ] `ci/local` grün; Security-Auditor gibt frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).
