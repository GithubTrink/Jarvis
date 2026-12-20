---
id: TASK-156
type: TASK
title: "Stufe 1a: „Vergiss …“ bereinigt auch Eingang, Wortlaut und Kurzfassung (SEC-F-55, F-02/F-03 TASK-132)"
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
  summary: "docs/reviews/REVIEW-2026-12-20-task-132-126.md F-02, F-03; docs/reviews/SECURITY-2026-12-20-task-132-126.md SEC-F-55"
history:
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: „Vergiss …“ bereinigt auch Eingang, Wortlaut und Kurzfassung (SEC-F-55, F-02/F-03 TASK-132)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-132-126.md F-02, F-03; docs/reviews/SECURITY-2026-12-20-task-132-126.md SEC-F-55
- **Abgrenzung:** nur die genannten Befunde; vor der Umsetzung entscheidet der PO die offene Frage.

## Akzeptanzkriterien
- [ ] PO-Entscheidung liegt vor (Umfang von „Vergiss“ und Wortlaut der Antwort)
- [ ] Nach „Vergiss X“ ist der Text in Eingang, Kurzfassung/Titel und – je Entscheidung – Wortlaut nicht mehr suchbar (Test mit Fakt aus echtem Dialog)
- [ ] Die Antwort nennt ehrlich, was bleibt
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt. **PO-Frage offen:** soll „Vergiss“ auch `## Offen und Widersprüche`, `_eingang/`, Kurzfassung/Titel und Wortlaut bereinigen? (Entwurf der Kriterien, Freigabe steht aus.)
