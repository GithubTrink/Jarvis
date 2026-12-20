---
id: TASK-136
type: TASK
title: "Stufe 1a: Aufbewahrung (Versionen, Papierkorb, Wortlaut) als Auftrag; Sicherung nimmt Sperre, Ausnahmen"
level: C
parent: EPIC-110
depends_on: [TASK-130, TASK-132, TASK-143]
sprint: null
release: "0.1.0"
status: ready
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-26 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-26); nachträglich angelegt auf Wunsch des PO" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
---

## Beschreibung
- **Ziel:** Aufbewahrung (Versionen, Papierkorb, Wortlaut) als Auftrag; Sicherung nimmt Sperre, Ausnahmen
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-26), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §7.1 (`aufbewahrung`), §9.12, §9.13; Frage der Aufbewahrungsdauer „Verlauf gelöscht“ siehe TASK-143 (PO-Entscheidung offen)
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [ ] Täglicher Auftrag `aufbewahrung` ohne Modell, vom Arbeiter selbst ausgeführt (kein Netz, kein Schlüssel; Fallback: auch der Kern kann ihn ausführen, wenn der Arbeiter aus ist): ruft die vorhandenen Bereinigungen auf – `Schreiber.bereinige()` (Vorzustände älter als 30 Tage bzw. über 200 Läufe, Papierkorb 30 Tage; besteht seit TASK-116, läuft bisher nur beim Lauf) und `Verlauf.bereinige()` (Wortlaut älter als 7 Tage; besteht seit TASK-113) – und gleicht den Suchindex ab (nach TASK-132); jede endgültige Löschung steht im Journal; außerhalb von `wortlaut/`, `.gk/versionen/` und `.gk/papierkorb/` wird nichts entfernt (Tests mit Fake-Uhr an den Grenzen 6/7/8 und 29/30/31 Tagen)
- [ ] Fristen konfigurierbar in `gedaechtnis_ki.yaml` (`aufbewahrung.wortlaut_tage` 7, `versionen_tage` 30, `versionen_laeufe` 200, `papierkorb_tage` 30; Schema mit Ober- und Untergrenzen); `0` bedeutet **nie löschen**, nicht sofort löschen (Test); der Erststand unter `versionen/erststand/` bleibt bis zu der Entscheidung aus TASK-143 unangetastet
- [ ] Eine zentrale Liste der Aufbewahrungsregeln (Ordner, Frist, Quelle) im Code, in die TASK-142 (`rueckfall/`, `defekt/`) und TASK-147 (`plaene/`) ihre Ordner eintragen; dieses Ticket legt nur die Liste und die bestehenden Einträge an, die Ordner der Folgetickets werden dort **nicht** doppelt geregelt (Test: Liste enthält genau die bekannten Einträge)
- [ ] Der Auftrag wartet auf die Schreibsperre statt parallel zu einem Schreiblauf oder zur Sicherung zu laufen (kurzer Test mit gehaltener Sperre, Frist wie in TASK-141); ein ausgefallener Tag wird nachgeholt, nicht übersprungen; höchstens ein Lauf je Tag (`stand.json`)
- [ ] Sicherung (Bestand aus TASK-117, keine Neuimplementierung): Regressionstests bleiben grün – `.gk/versionen/`, `.gk/papierkorb/`, `.gk/sperre` und `.obsidian/workspace*.json` ausgenommen, `ausgabe/journal.jsonl` aufgenommen, Schreibsperre während der Kopie von `brain/`; ergänzt wird nur der Test, dass `index.sqlite`, `gk/` (Arbeitszustand) und `wortlaut/` nie im Sicherungsstand liegen; die Ausnahmeliste muss der PO bestätigen (siehe `docs/discovery/welle4-uebersicht.md`)
- [ ] Journal bleibt unbegrenzt erhalten (nur anhängen); überschreitet der Ordner `brain/.gk/journal/` 50 MB, erhält die Anzeige einmalig einen Hinweis (Test) – eine Löschung des Journals ist ausdrücklich **nicht** Teil dieses Tickets
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`; Welle 4).
- 2026-12-19: Im Code vorhanden: `Schreiber.bereinige()` (30 Tage/200 Läufe, beim Lauf), `Verlauf.bereinige()` (7 Tage), Ausnahmen in `sicherung.py` (`_ausnehmen`). Offen: die Entscheidung zur Aufbewahrung „Verlauf gelöscht“ (TASK-143) bestimmt die Voreinstellung `papierkorb_tage`; bis dahin gilt 30.
- 2026-12-19: Akzeptanzkriterien Welle 4 ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`).
- PO-Entscheidung 2026-12-19 (DEC-008): Papierkorb 30 Tage; Sicherungsausnahmen bestätigt.
