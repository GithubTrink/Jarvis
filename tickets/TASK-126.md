---
id: TASK-126
type: TASK
title: "Stufe 1a: Tag-Pflege: Synonyme, Hierarchie, `Tags.md`"
level: B
parent: EPIC-110
depends_on: [TASK-124]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-16 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-16); nachträglich angelegt auf Wunsch des PO" }
---

## Beschreibung
- **Ziel:** Tag-Pflege: Synonyme, Hierarchie, `Tags.md`
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-16), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §8.4 und Auftrag `tagpflege` (§7.1); Härtung der Register-Datei liegt in TASK-140/141
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Operationen `tag_synonym` (von → nach) und `tag_bereich` (Zuordnung eines Tags zu einem vorhandenen Bereich) wirken direkt auf das Tag-Register über den Schreiber (Sperre, Journal, Schwärzer); Normalform und Sperrmuster aus TASK-114 gelten auch hier; ein Tag mit unbekanntem Bereich wird abgelehnt (Tests)
- [ ] Ein Synonym wird auf Wortlaut-Zeilen, Tagesnotizen und Register angewendet, ohne bestehende Zeilen des Wortlauts umzuschreiben (Wortlaut bleibt „nur anhängen“); die Auflösung erfolgt beim Lesen (Test mit Altbestand)
- [ ] `Tags.md` wird aus dem Register erzeugt (Tabelle Tag, Bereich, Synonyme, Häufigkeit, zuletzt) und über den Schreiber geschrieben; Spalten sind maskiert; Handänderungen des Menschen an den Notizspalten bleiben erhalten (Tests)
- [ ] Auftrag `tagpflege` täglich, Prompt nur aus dem Register (K1): schlägt Synonyme, Hierarchie und das Aufräumen seltener Tags vor; seltene Tags (≥ 60 Tage ohne Vorkommen) werden nur als Vorschlag markiert, nie gelöscht (Tests)
- [ ] Neue Bereiche entstehen nur über `bereich_vorschlagen` und deine Bestätigung; `tag_bereich` auf einen noch nicht bestätigten Bereich wird abgelehnt (Test)
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO steht aus; Welle 4).
