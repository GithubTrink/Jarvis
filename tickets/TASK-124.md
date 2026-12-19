---
id: TASK-124
type: TASK
title: "Stufe 1a: Tag-Statistik (`tag_vorkommen`), Gruppenbildung, Auftrag `themenpflege`"
level: B
parent: EPIC-110
depends_on: [TASK-114, TASK-121]
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-14 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-14)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** Tag-Statistik (`tag_vorkommen`), Gruppenbildung, Auftrag `themenpflege`
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-14), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Clustern
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Tag-Statistik ohne Modell im Arbeiter (Konzept §8.7): Tabelle `tag_vorkommen(tag, datum, abschnitt, quelle)` in `index.sqlite`, aufgebaut aus Wortlaut (7 Tage) und Tagesnotizen (dauerhaft); der Index ist jederzeit neu aufbaubar und wird nicht gesichert; der Abgleich über Änderungszeit und Größe bleibt (Tests: Aufbau, Neuaufbau nach Löschen identisch, Altbestand ohne Tags ohne Fehler)
- [ ] Kennzahlen: Häufigkeit je Tag, gemeinsames Auftreten je Abschnitt, Ähnlichkeit zweier Tags (gemeinsame Abschnitte ÷ vereinigte Abschnitte), zeitlicher Verlauf (Tests mit festen Beispieldaten, Werte von Hand nachgerechnet)
- [ ] Gruppenbildung: zusammenhängende Teile des Tag-Graphen oberhalb einer Schwelle (Vorgabe 0,6, konfigurierbar); Neues-Thema-Auslöser: Tag oder Gruppe mit ≥ 3 Abschnitten an ≥ 2 Tagen und ohne passendes Thema (Konzept §9.9) (Tests: genau an der Grenze, darunter, darüber; deterministisch bei gleicher Eingabe)
- [ ] Auftrag `themenpflege` (Konzept §7.1): wird nach einem Abschnitt, höchstens einmal je Stunde, und nachts gründlich erzeugt; der Prompt enthält **nur Statistik** (Gruppen als Tag-Listen mit Zählwerten, Titel und Tags vorhandener Themen, K1), keinen Wortlaut; Kurzfassungen der Themen nur, wenn die Datenklasse `profil_themen` das erlaubt (TASK-128) (Test auf den erzeugten Auftrag)
- [ ] Der Planer darf in diesem Auftrag `thema_anlegen`, `kurz_setzen`, `verweis_setzen`, `bereich_vorschlagen` liefern; strukturelle Operationen (teilen, zusammenführen, archivieren) gehören nicht zu diesem Ticket und werden als unbekannt abgelehnt, bis sie umgesetzt sind (Test)
- [ ] Vorrang bei knappem Kontingent (Konzept §6.7): Abschnitt organisieren, Tagesabschluss, Themenpflege, Tag-Pflege, Proben; `themenpflege` wird bei erreichtem Tageszähler zurückgestellt, nicht verworfen (Test mit Fake-Zähler)
- [ ] Idempotenz: derselbe Statistikstand erzeugt keinen zweiten Auftrag (Prüfsumme der Gruppen in `stand.json`)
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
