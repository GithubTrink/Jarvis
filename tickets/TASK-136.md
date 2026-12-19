---
id: TASK-136
type: TASK
title: "Stufe 1a: Aufbewahrung (Versionen, Papierkorb, Wortlaut) als Auftrag; Sicherung nimmt Sperre, Ausnahmen"
level: C
parent: EPIC-110
depends_on: [TASK-130]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-26 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-26); nachträglich angelegt auf Wunsch des PO" }
---

## Beschreibung
- **Ziel:** Aufbewahrung (Versionen, Papierkorb, Wortlaut) als Auftrag; Sicherung nimmt Sperre, Ausnahmen
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-26), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §7.1 (`aufbewahrung`), §9.12, §9.13; Frage der Aufbewahrungsdauer „Verlauf gelöscht“ siehe TASK-143 (PO-Entscheidung offen)
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Täglicher Auftrag `aufbewahrung` ohne Modell: löscht Wortlaut älter als 7 Tage, Versionen und Papierkorb älter als 30 Tage bzw. über die letzten 200 Läufe hinaus, gleicht den Index ab; jede endgültige Löschung steht im Journal; nichts außerhalb von `wortlaut/`, `.gk/versionen/`, `.gk/papierkorb/` wird entfernt (Tests mit Fake-Uhr, Grenzfälle 6/7/8 Tage und 29/30/31 Tage)
- [ ] Die Sicherung nimmt die Schreibsperre für die Dauer der Kopie von `brain/` (mit Frist, kein Blockieren des Dialogs), nimmt `.gk/versionen/`, `.gk/papierkorb/`, `.gk/sperre` und `.obsidian/workspace*.json` aus (Ausnahmeliste vorbehaltlich deiner Bestätigung) und nimmt `ausgabe/journal.jsonl` auf (Tests mit Beispielbaum)
- [ ] Die Aufbewahrungsfristen sind konfigurierbar (`gedaechtnis_ki.yaml`), Vorgaben 7 und 30 Tage; Wert 0 bedeutet nie löschen, nicht sofort löschen (Test)
- [ ] Ein Lauf bei laufendem Schreiber oder laufender Sicherung wartet bzw. wird verschoben, nie parallel zu einem Schreiblauf (Test mit gehaltener Sperre)
- [ ] Tests mit Fake-Uhr und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO steht aus; Welle 4).
