---
id: TASK-177
type: TASK
title: "Messläufe Stufe 1: M1 echtes Modell (Spike-Startskript), Aufnahmen und Modelle zurückholen, Bildnachweise neu (M1, M3..M8)"
level: B
parent: EPIC-002
depends_on: []
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: improvement
  trigger: "Abnahmeübersicht 2026-12-20"
  summary: "docs/reviews/ABNAHME-STUFE-1-2026-12-20.md"
history:
  - { ts: 2026-12-20T20:30:00Z, by: R4, event: created, to: ready, note: "aus docs/reviews/ABNAHME-STUFE-1-2026-12-20.md; PO-Delegation 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Messläufe Stufe 1: M1 echtes Modell (Spike-Startskript), Aufnahmen und Modelle zurückholen, Bildnachweise neu (M1, M3..M8)
- **Quelle:** docs/reviews/ABNAHME-STUFE-1-2026-12-20.md
- **Abgrenzung:** nur die genannten Lücken; keine neue Funktion.

## Akzeptanzkriterien
- [ ] M1: `spikes/echt-messen` mit allen Teilen von SPIKE-063 plus UI-006, höchstens 1 USD je Lauf (geschätzt 0,05 bis 0,10 USD), Kostenprotokoll im Ergebnis
- [ ] M3..M8 laut Abnahmeübersicht: Aufnahmen/Modelle bereitstellen, 50 Aufnahmen mit dem Produktcode erkennen, 20 Aufnahmen „Jarvis weiter“, `ss` im Betrieb, Suchtest mit Wortlaut, Bildnachweise TASK-032/033 neu erzeugen
- [ ] Ergebnisse stehen in reports/ und in den Storys (Nachweis je Kriterium)
- [ ] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt; PO-Delegation 2026-12-20: Freigabe zur Umsetzung.
Grundlage: PO-Freigabe vom 2026-12-17 für Messläufe (nur über das Startskript, höchstens 1 USD je Lauf). M2 (Durchsicht der Injection-Antworten) bleibt beim PO.
