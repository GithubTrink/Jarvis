---
id: TASK-116
type: TASK
title: "Stufe 1a: Gedächtnis-Schreiber: atomar, Sperre, Journal, Vorzustand; `gedaechtnis.py` schreibt darüber"
level: A
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-06 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-06)" }
---

## Beschreibung
- **Ziel:** Gedächtnis-Schreiber: atomar, Sperre, Journal, Vorzustand; `gedaechtnis.py` schreibt darüber
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-06), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-054, Verhalten unverändert
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Alle Schreibzugriffe von `gedaechtnis.py` auf `MEMORY.md`, Profil, Tagesnotizen und Eingang laufen über den neuen Schreiber (ARCH-054, Konzept §9.12); das Verhalten nach außen bleibt unverändert (bestehende Gedächtnistests laufen unverändert grün, keine Abschwächung)
- [ ] Atomar: temporäre Datei im selben Ordner (Name beginnt mit `.`), `fsync`, Umbenennen; nach Abbruch bleibt kein Rest liegen und keine halbe Datei sichtbar (Test mit simuliertem Abbruch)
- [ ] Schreibsperre `~/.jarvis/brain/.gk/sperre` (`flock`, nur während einer Operationsgruppe); der Dialog liest ohne Sperre; zwei gleichzeitige Schreiber werden serialisiert (Test)
- [ ] Vorzustand: vor jeder Änderung Kopie nach `.gk/versionen/<lauf>/<pfad>` (30 Tage bzw. letzte 200 Läufe, Bereinigung getestet); Rücknahme-Journal `.gk/journal/<datum>.jsonl` mit `lauf, nr, zeit, op, datei, vorher_sha, nachher_sha, modell, status`, nur anhängend (Test: Zeilen werden nie verändert)
- [ ] Nie löschen: „Entfernen“ heißt Verschieben nach `.gk/papierkorb/<lauf>/` mit Journalzeile, endgültig erst durch die Aufbewahrung nach 30 Tagen; es gibt keine Operation, die Inhalt löscht (Test: Löschversuch endet im Papierkorb)
- [ ] Prüfungen je Operation (§9.8): Schema, bekannte Operation, Verweise nur auf Vorhandenes, Textlängen (Fakt ≤ 300, `kurz` ≤ 300, Titel ≤ 60), eine Zeile, `<`/`>` maskiert, keine Überschriften, keine Verweissyntax aus Modellhand, Schwärzer auf jedem Schreibweg, `quelle` muss ein Abschnitt aus dem Auftrag sein
- [ ] Grenzen je Lauf gelten für Operationen und geschriebene Zeichen, **nicht** für neue Themen: die Zahl neu angelegter Themen je Lauf ist unbegrenzt (PO 2026-12-19; bisher im Konzept: höchstens 3 – entfällt, Konzept §9.8 und §9.2 entsprechend anpassen); neue Themen brauchen keine Bestätigung
- [ ] Idempotenz (§9.11): Wiederholen derselben Operation wirkt nicht doppelt (Faktanker aus Prüfsumme, Laufkennung), Journal vermerkt es
- [ ] Mensch gewinnt: Zieldatei mit `gesperrt` oder geänderter Prüfsumme wird nicht überschrieben, die Operation wird zum Vorschlag (§10.4, Test mit „vom Menschen geänderter“ Datei)
- [ ] Der bisherige Schreibweg und Datenbestand (`MEMORY.md`, Profil) werden nicht automatisch umgeschrieben; Erststand wird vor dem ersten Lauf vollständig nach `.gk/versionen/erststand/` kopiert (Test)
- [ ] Tests mit temporärem Vault; Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.

## Notiz 2026-12-19 (PO)
- Neue Themen ohne Obergrenze je Lauf; neue Bereiche nur als Vorschlag (`bereich_vorschlagen`, Bestätigung durch den PO) – siehe DEC-006 Ergänzung.
- 2026-12-19: Akzeptanzkriterien Welle 2 ergänzt (Stand `backlog`, Freigabe durch den PO steht aus).
