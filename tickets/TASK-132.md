---
id: TASK-132
type: TASK
title: "Stufe 1a: Suche: Themen und Tags im Index; „Vergiss …“ über Themendateien"
level: B
parent: EPIC-110
depends_on: [TASK-121]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-22 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-22); nachträglich angelegt auf Wunsch des PO" }
---

## Beschreibung
- **Ziel:** Suche: Themen und Tags im Index; „Vergiss …“ über Themendateien
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-22), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §9.13 (Suche) und Befehl `vergiss`; setzt `tag_vorkommen` aus TASK-124 fort
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Der Index (`index.sqlite`, FTS5) kennt die Quellenart `t` (Themendatei) neben `z` und `w`; Kopfdaten werden nicht als Fließtext indiziert (Test: Suche nach „jarvis“ trifft nicht jede Datei); Abgleich über Änderungszeit und Größe; Neuaufbau aus den Dateien ergibt denselben Index (Tests)
- [ ] Suche nach Tag („Was haben wir zu Linux besprochen?“) liefert Treffer über `tag_vorkommen` und Themendateien; Ausgabe ohne Kopfdaten, ohne Tag-Metadaten des Wortlauts (Test mit Beispieldaten)
- [ ] „Vergiss …“ wirkt auch auf Themendateien: passende Fakt-Zeilen werden in den Papierkorb verschoben (Vorzustand und Journal), die Antwort nennt ehrlich, wo etwas entfernt wurde und was bestehen bleibt (Sicherung, Papierkorb, Versionen); gesperrte Dateien und Dateien mit geänderter Prüfsumme werden nicht verändert, der Mensch erhält einen Hinweis (Tests)
- [ ] Der Index wird nicht gesichert und ist jederzeit neu aufbaubar; er enthält nichts, was nicht auch in den Dateien steht (Test: nach „Vergiss“ ist der Fakt auch im Index weg)
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO steht aus; Welle 4).
