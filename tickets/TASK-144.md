---
id: TASK-144
type: TASK
title: "Stufe 1a: Härtung Dateiausgabe: Verzeichnis-Deskriptor, Antworterkennung, PDF-Fehlerersatz, Speichergrenze"
level: C
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "Review Welle 2, 2026-12-19"
  summary: "Kritiker TASK-118 F-03/F-04; TASK-127 F-06..F-08"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus Kritiker- und Security-Review Welle 2" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Dateiausgabe: Verzeichnis-Deskriptor, Antworterkennung, PDF-Fehlerersatz, Speichergrenze
- **Quelle:** Kritiker TASK-118 F-03/F-04; TASK-127 F-06..F-08; Berichte unter `docs/reviews/` (2026-12-19)
- **Abgrenzung:** nur die genannten Funde.

## Akzeptanzkriterien
- [ ] Ausgabe über `dir_fd` (`O_DIRECTORY|O_NOFOLLOW`) und `fsync` des Verzeichnisses
- [ ] Antworterkennung der Rückfrage verfeinert („nie“ wird gespeichert, „nicht“ ist kein Nein); `format` und `bytes` im Anfrageprotokoll
- [ ] PO entscheidet, ob bei PDF-Fehler ersatzweise Markdown abgelegt wird (Konzept FF-14)
- [ ] `<` in eingerückten Codeblöcken korrekt im PDF; Ausgabe des PDF-Hilfsprozesses wird vor dem Lesen begrenzt

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Reviews zu Welle 2.

## Weitere Funde (2. Prüfrunde)
- CSV ohne Schutz gegen Formeln (Zellen mit =, +, -, @ am Anfang entschärfen).
- Backtick-Bereinigung: maskierter erster Backtick lässt rohes HTML vor die zweite Sperre; `json`/`yaml` freischaltbar machen.
