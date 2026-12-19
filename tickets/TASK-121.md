---
id: TASK-121
type: TASK
title: "Stufe 1a: Operationen Teil 1: Themen anlegen, Fakt hinzufügen, Kurzfassung; Themendatei-Vorlage, Kopfschema"
level: A
parent: EPIC-110
depends_on: [TASK-116, TASK-119]
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-11 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-11)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** Operationen Teil 1: Themen anlegen, Fakt hinzufügen, Kurzfassung; Themendatei-Vorlage, Kopfschema
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-11), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Themenbaum entsteht
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Der Schreiber kennt zusätzlich zu `thema_anlegen` und `fakt_hinzufuegen` (Welle 2) die Operationen `kurz_setzen` (Kopf `kurz` und Abschnitt Kurzfassung, alter Stand im Journal), `verweis_setzen` (Zeile unter `## Verwandt`, Verweissyntax setzt der Schreiber, nur auf vorhandene Themen oder `ref` desselben Plans), `widerspruch_melden` (Zeile unter `## Offen und Widersprüche`) und `profil_ergaenzen` (datierter Abschnitt im Profil, Verhalten wie `uebernehme` heute); je Operation Felder, Längen (Fakt/`kurz` ≤ 300, Titel ≤ 60), Einzeiligkeit, Maskierung und Schwärzer wie in Konzept §9.8 (Tests je Operation, auch abgelehnte Fälle)
- [ ] `bereich_vorschlagen` (Konzept §9.8, PO 2026-12-19 Variante B) legt **immer** einen Vorschlag in `_eingang/vorschlaege.md` ab, auch bei `betriebsart: auto`; das Register wird nicht verändert; bis zur Bestätigung gilt der nächstliegende vorhandene Bereich (Test: Register vor und nach dem Plan identisch, Vorschlag mit Begründung und Beispielen steht in der Datei)
- [ ] Neue Themen sind **nicht begrenzt**: ein Plan mit mehr als 3 (Test mit 25) `thema_anlegen` wird vollständig ausgeführt, solange die Grenze für Operationen und Zeichen je Lauf nicht erreicht ist; es gibt keine eigene Themengrenze und keine Rückfrage an den PO (Test, ebenso Prüfung, dass `thema_anlegen` auch im Betrieb `probe` direkt wirkt, DEC-006)
- [ ] Themendatei-Vorlage und Kopfschema (Konzept §9.3/§9.4): jede vom Schreiber erzeugte oder geänderte Themendatei besteht eine Schemaprüfung (Pflichtfelder `typ`, `titel`, `tags`, `status`, `verwaltet`, `gesperrt`, `erstellt`, `aktualisiert`, `kurz`, `schema`; feste Abschnittsreihenfolge); eine Datei, die danach das Schema verletzt, wird nicht geschrieben (Test mit absichtlich beschädigter Datei: Vorschlag statt Schreiben)
- [ ] Grenzen je Themendatei (Konzept §9.6): bei mehr als 6000 Zeichen oder 40 Fakten wird der Fakt trotzdem geschrieben (nichts geht verloren) und einmalig je Thema ein Vorschlag „Thema teilen“ in `_eingang/` abgelegt (Test: ein Vorschlag, nicht je Fakt)
- [ ] Der Plan wird vor der Ausführung unter dem Lauf gespeichert (Journal bzw. `.gk/`); ein zweites Ausführen desselben Plans ändert nichts (`schon_wirksam`, Konzept §9.11); `tag_synonym`/`tag_bereich` sind **nicht** Teil dieses Tickets (Register-Pflege, siehe Hinweis in den Notizen)
- [ ] Der Arbeiter verarbeitet auch die neuen Operationen aus dem Planer (Test mit Fake-Planer: ein Plan mit allen Operationen ergibt die erwarteten Dateien; unbekannte Operationen werden abgelehnt und im Journal vermerkt)
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
- 2026-12-19: Die Operationen aus Konzept 1a-15 (veraltet, verschieben, teilen, zusammenführen, archivieren) und die Tag-Pflege 1a-16 (`tag_synonym`, `tag_bereich`) sind jetzt TASK-125 und TASK-126 (Welle 4).
