---
id: TASK-141
type: TASK
title: "Stufe 1a: Härtung Gedächtnis-Schreiber und Sicherung: Rechte, Sperrfrist, Symlinks, Verweise, Erststand"
level: B
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "Review Welle 2, 2026-12-19"
  summary: "Security SEC-F-02, 03, 05, 08, 10; Kritiker TASK-116/117 F-07..F-09"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus Kritiker- und Security-Review Welle 2" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Gedächtnis-Schreiber und Sicherung: Rechte, Sperrfrist, Symlinks, Verweise, Erststand
- **Quelle:** Security SEC-F-02, 03, 05, 08, 10; Kritiker TASK-116/117 F-07..F-09; Berichte unter `docs/reviews/` (2026-12-19)
- **Abgrenzung:** nur die genannten Funde.

## Akzeptanzkriterien
- [ ] Datenwurzel 0700, Dateien unter `brain/.gk` 0600 (Test mit umask 022)
- [ ] Dialogpfad nimmt die Schreibsperre mit Frist (ca. 2 s) und antwortet definiert; Sicherung hält die Sperre nicht während der Netzkopie
- [ ] Sicherung folgt keinen Symlinks und kopiert `memory/`/`verlauf/` unter der Sperre
- [ ] Markdown-Verweise `[x](y)` und gefälschte Faktanker in Fakten abgelehnt oder maskiert; Auffälligkeitsfilter um englische Muster erweitert
- [ ] `Tags.md` wird über den Schreiber geschrieben (Sperre, Journal, Schwärzer); Erststand-Kopie wird nach Abbruch nachgeholt

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Reviews zu Welle 2.

## Weitere Funde (2. Prüfrunde)
- "Vergiss" bei gesperrtem Profil: Antwort im Orchestrator ungetestet.
- Telefonprüfung: Fehlalarm bei Datum/Uhrzeit ("Termin 2026-12-17 um 10.30").
- Anker ^g-<id> als Teilzeichenkette (-01 in -010) bei mehr als 100 Abschnitten am Tag; irreführender Eintrag quelle: rueckfall nach spätem Rückholen.
