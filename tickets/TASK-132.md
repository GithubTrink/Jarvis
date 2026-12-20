---
id: TASK-132
type: TASK
title: "Stufe 1a: Suche: Themen und Tags im Index; „Vergiss …“ über Themendateien"
level: B
parent: EPIC-110
depends_on: [TASK-121, TASK-122, TASK-124]
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-22 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-22); nachträglich angelegt auf Wunsch des PO" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
---

## Beschreibung
- **Ziel:** Suche: Themen und Tags im Index; „Vergiss …“ über Themendateien
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-22), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §9.13 (Suche) und Befehl `vergiss`; setzt `tag_vorkommen` aus TASK-124 fort
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Der Suchindex (`index.sqlite`, FTS5; besteht seit TASK-124 für `tag_vorkommen`) kennt die Quellenart `t` (Themendatei) neben `z` und `w`; Kopfdaten werden **nicht** als Fließtext indiziert (Test: Suche nach „jarvis“ trifft nicht jede Datei), `_archiv/` und `_eingang/` sind auffindbar, aber als solche gekennzeichnet; der Abgleich läuft über Änderungszeit und Größe; Neuaufbau aus den Dateien ergibt denselben Index (Tests)
- [ ] Suche nach Tag („Was haben wir zu Linux besprochen?“) liefert Treffer aus `tag_vorkommen` und Themendateien; die lokale Aktion `verlauf_suchen` bzw. ein neuer lesender Suchweg gibt weder `id`, `zu`, `abschnitt` noch `tags_quelle` des Wortlauts aus (Test mit Beispieldaten, Ausgabe vergleichen)
- [ ] „Vergiss …“ wirkt zusätzlich auf Themendateien: passende Fakt-Zeilen (Anker `^f-…`) werden über `entferne_zeilen` in den Papierkorb verschoben (Vorzustand und Journal), anschließend wird `MEMORY.md` aus den Dateien neu erzeugt (die Themenliste selbst wird nie zeilenweise bearbeitet – die heutige Ausnahme `- [[` bleibt); gesperrte Dateien und Dateien mit handgeänderter Prüfsumme bleiben unverändert und der Mensch erhält den Hinweis „nichts entfernt“ (Rückgabe `-1` wie heute) (Tests)
- [ ] Die Antwort auf „Vergiss …“ ist ehrlich und nennt, wo etwas entfernt wurde (Profil, Themen) und was bestehen bleibt: Tagesnotizen, Papierkorb (30 Tage), Vorzustände, Sicherungen, **Pläne** unter `brain/.gk/plaene/` bis TASK-147 sie erfasst (Test auf den Antworttext; der Wortlaut der Aussage wird mit dem PO abgestimmt)
- [ ] Nach „Vergiss …“ ist der Fakt auch im Index nicht mehr auffindbar (Test: Suche vor und nach dem Befehl); der Index enthält nie etwas, was nicht in den Dateien steht, wird nicht gesichert und ist jederzeit neu aufbaubar (Test: Sicherungsstand enthält keine `index.sqlite`)
- [ ] Der Aufwand der Suche bleibt klein: ein Index mit 500 Themendateien wird inkrementell aktualisiert (nur geänderte Dateien, Test mit Zählung der gelesenen Dateien); die Suche läuft ohne Schreibsperre (nur lesend)
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`; Welle 4).
- 2026-12-19: Im Code vorhanden: `Gedaechtnis.vergiss` entfernt heute Zeilen aus Profil und Hub (ohne `- [[`-Zeilen), noch nicht aus Themendateien. Überschneidung: Aufbewahrung der Pläne (TASK-147 F-04/SEC-F-18), Aufbewahrungsfrist des Papierkorbs (TASK-143/136).
- 2026-12-19: Akzeptanzkriterien Welle 4 ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`).
