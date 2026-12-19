---
id: TASK-125
type: TASK
title: "Stufe 1a: Operationen Teil 2: veraltet, verschieben, teilen, zusammenführen, archivieren; Betriebsart `probe`/`auto`"
level: B
parent: EPIC-110
depends_on: [TASK-121, TASK-124]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-15 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-15); nachträglich angelegt auf Wunsch des PO" }
---

## Beschreibung
- **Ziel:** Operationen Teil 2: veraltet, verschieben, teilen, zusammenführen, archivieren; Betriebsart `probe`/`auto`
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-15), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §9.8 bis §9.10; Betriebsart nach DEC-006 (Vorgabe `auto`)
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Der Schreiber kennt `fakt_veraltet` (Zeile wandert durchgestrichen mit Enddatum nach `## Veraltet`), `fakt_verschieben`, `thema_teilen`, `themen_zusammenfuehren` (anderes Thema nach `_archiv/` mit `ersetzt_durch`) und `thema_archivieren` (Status `archiviert`, Datei nach `_archiv/`, bleibt durchsuchbar); Felder, Längen und Schwärzer wie in TASK-121 (Tests je Operation, auch abgelehnte Fälle)
- [ ] Löschen von Inhalt ist keine Operation: jede Operation, die Text entfernt, schreibt den Vorzustand und eine Journalzeile, „Löschen“ heißt Verschieben in den Papierkorb (Test: kein Inhalt geht verloren, Vorzustand wiederherstellbar)
- [ ] Betriebsart aus `gedaechtnis_ki.yaml`: bei `probe` werden alle strukturellen Operationen nur als Vorschlag in `_eingang/vorschlaege.md` abgelegt, bei `auto` direkt ausgeführt; hinzufügende Operationen und `thema_anlegen` wirken in beiden Betriebsarten direkt; `bereich_vorschlagen` bleibt in beiden Betriebsarten ein Vorschlag (Tests je Betriebsart und Operation)
- [ ] Aussagen des Menschen haben Vorrang (Konzept §9.10): Zeilen, die der Mensch geschrieben hat, und „Merk dir“-Fakten werden nie als veraltet markiert, es wird höchstens ein Widerspruch gemeldet; Dateien mit `gesperrt: true` oder geänderter Prüfsumme lösen „Mensch gewinnt“ aus (Vorschlag statt Schreiben) (Tests)
- [ ] Auslöser der Regeln (Konzept §9.9) werden rechnerisch ermittelt und dem Planer als Hinweis mitgegeben: Teilen ab > 6000 Zeichen oder > 40 Fakten und Teilgruppe mit ≥ 8 Fakten; Zusammenführen bei Tag-Ähnlichkeit ≥ 0,6 und beiden Themen < 10 Fakten; Archivieren nach 180 Tagen ohne neue Quelle und Abruf, nie bei `fest` (Tests an den Grenzen)
- [ ] Idempotenz: eine bereits wirksame Operation ändert nichts und wird im Journal vermerkt; ein Verweis auf ein archiviertes Thema bleibt gültig (`ersetzt_durch`) (Tests)
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO steht aus; Welle 4).
