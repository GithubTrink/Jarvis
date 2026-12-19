---
id: TASK-109
type: TASK
title: "Datenschutz Gedächtnis-KI: Abfluss an freie Modelle überarbeiten (DEC-005)"
level: C
parent: null
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "DEC-005"
  summary: "Merkposten: Datenabfluss an freie OpenRouter-Modelle später entschärfen"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "PO akzeptiert den Abfluss aktuell (DEC-005), Überarbeitung später" }
---

## Beschreibung
- **Ziel:** Den in DEC-005 vorläufig akzeptierten Datenabfluss an freie OpenRouter-Modelle später entschärfen.
- **Technischer Inhalt:** Optionen prüfen: nur Tags/Metadaten statt Volltext, Opt-in je Datenklasse, OpenRouter-Datenschutzeinstellungen (kein Training/Logging), lokale Modelle als Alternative, Kennzeichnung sensibler Themen.
- **Abgrenzung:** Nicht Teil von Stufe 1a; Umsetzung erst nach PO-Entscheidung.
- **Abhängigkeiten/Risiken:** Stufe 1a (Gedächtnis-KI); Risiko: private Inhalte bei Dritten.

## Akzeptanzkriterien
- [ ] Vom PO festgelegt, welche Datenklassen an externe Modelle gehen dürfen (Entwurf folgt mit dem Stufe-1a-Konzept)

## Notizen & Entscheidungen
- 2026-12-19 PO: aktuell in Ordnung, später bearbeiten (DEC-005).
