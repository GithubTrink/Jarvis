---
id: TASK-136
type: TASK
title: "Stufe 1a: Aufbewahrung (Versionen, Papierkorb, Wortlaut) als Auftrag; Sicherung nimmt Sperre, Ausnahmen"
level: C
parent: EPIC-110
depends_on: [TASK-130, TASK-132, TASK-143]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-26 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-26); nachträglich angelegt auf Wunsch des PO" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: review, note: "umgesetzt, Tests grün; ci/local steht aus (Hauptagent)" }
  - { ts: 2026-12-21T01:20:00Z, by: R7, event: status, from: review, to: done, note: "Kritiker-Nachprüfung freigegeben; ci/local grün (2645); Restfunde N-01..N-03 als TASK-182 unter EPIC-181" }
---

## Beschreibung
- **Ziel:** Aufbewahrung (Versionen, Papierkorb, Wortlaut) als Auftrag; Sicherung nimmt Sperre, Ausnahmen
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-26), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §7.1 (`aufbewahrung`), §9.12, §9.13; Frage der Aufbewahrungsdauer „Verlauf gelöscht“ siehe TASK-143 (PO-Entscheidung offen)
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Täglicher Auftrag `aufbewahrung` ohne Modell, vom Arbeiter selbst ausgeführt (kein Netz, kein Schlüssel; Fallback: auch der Kern kann ihn ausführen, wenn der Arbeiter aus ist): ruft die vorhandenen Bereinigungen auf – `Schreiber.bereinige()` (Vorzustände älter als 30 Tage bzw. über 200 Läufe, Papierkorb 30 Tage; besteht seit TASK-116, läuft bisher nur beim Lauf) und `Verlauf.bereinige()` (Wortlaut älter als 7 Tage; besteht seit TASK-113) – und gleicht den Suchindex ab (nach TASK-132); jede endgültige Löschung steht im Journal; außerhalb von `wortlaut/`, `.gk/versionen/` und `.gk/papierkorb/` wird nichts entfernt (Tests mit Fake-Uhr an den Grenzen 6/7/8 und 29/30/31 Tagen) – Nachweis: `core/aufbewahrung.py` (`Aufbewahrung.taeglich`), Arbeiter `lauf_einmal` (auch bei Notbremse) und Kern-Rückfall `Gedaechtnis.gk_pflege`; Tests `test_aufbewahrung_auftrag.py` (Grenzen 6/7/8, 29/30/31, Journal, Index, außerhalb nichts, Arbeiter, Kern)
- [x] Fristen konfigurierbar in `gedaechtnis_ki.yaml` (`aufbewahrung.wortlaut_tage` 7, `versionen_tage` 30, `versionen_laeufe` 200, `papierkorb_tage` 30; Schema mit Ober- und Untergrenzen); `0` bedeutet **nie löschen**, nicht sofort löschen (Test); der Erststand unter `versionen/erststand/` bleibt bis zu der Entscheidung aus TASK-143 unangetastet – Nachweis: `KiAufbewahrung` in `config/schema.py`, Prüfung in `laden.py` (Grenzen 1..30 / 1..365 / 10..10000 / 1..365, 0 = nie), Standard in `gedaechtnis_ki.yaml`; Tests `test_null_heisst_nie_loeschen`, `test_null_gilt_auch_beim_schreiblauf...`, `test_konfiguration_nimmt_null...`
- [x] Eine zentrale Liste der Aufbewahrungsregeln (Ordner, Frist, Quelle) im Code, in die TASK-142 (`rueckfall/`, `defekt/`) und TASK-147 (`plaene/`) ihre Ordner eintragen; dieses Ticket legt nur die Liste und die bestehenden Einträge an, die Ordner der Folgetickets werden dort **nicht** doppelt geregelt (Test: Liste enthält genau die bekannten Einträge) – Nachweis: `REGELN` in `core/aufbewahrung.py`; Test `test_regelliste_enthaelt_genau_die_bekannten_eintraege`
- [x] Der Auftrag wartet auf die Schreibsperre statt parallel zu einem Schreiblauf oder zur Sicherung zu laufen (kurzer Test mit gehaltener Sperre, Frist wie in TASK-141); ein ausgefallener Tag wird nachgeholt, nicht übersprungen; höchstens ein Lauf je Tag (`stand.json`) – Nachweis: `schreibsperre(frist)`, Arbeiter 10 s je Versuch, Kern `DIALOG_FRIST_S`; `stand.json` Schlüssel `aufbewahrung.tag`; Tests `test_wartet_auf_gehaltene_schreibsperre...`, `test_hoechstens_ein_lauf_je_tag...`
- [x] Sicherung (Bestand aus TASK-117, keine Neuimplementierung): Regressionstests bleiben grün – `.gk/versionen/`, `.gk/papierkorb/`, `.gk/sperre` und `.obsidian/workspace*.json` ausgenommen, `ausgabe/journal.jsonl` aufgenommen, Schreibsperre während der Kopie von `brain/`; ergänzt wird nur der Test, dass `index.sqlite`, `gk/` (Arbeitszustand) und `wortlaut/` nie im Sicherungsstand liegen; die Ausnahmeliste muss der PO bestätigen (siehe `docs/discovery/welle4-uebersicht.md`) – Nachweis: Sicherung unverändert; Test `test_sicherung_enthaelt_nie_index_arbeitszustand_und_wortlaut` (neu), Bestandstests `test_sicherung.py` grün
- [x] Journal bleibt unbegrenzt erhalten (nur anhängen); überschreitet der Ordner `brain/.gk/journal/` 50 MB, erhält die Anzeige einmalig einen Hinweis (Test) – eine Löschung des Journals ist ausdrücklich **nicht** Teil dieses Tickets – Nachweis: `Aufbewahrung._pruefe_journal` (einmaliger Hinweis über 50 MB, Vermerk in `stand.json`); Tests `test_grosses_journal...`, `test_kleines_journal...`, `test_hinweis_des_kerns...`
- [ ] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün – Nachweis: Tests grün (Fake-Uhr, temporärer Pfad, kein Netz); `ci/local` steht aus (Hauptagent)

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`; Welle 4).
- 2026-12-19: Im Code vorhanden: `Schreiber.bereinige()` (30 Tage/200 Läufe, beim Lauf), `Verlauf.bereinige()` (7 Tage), Ausnahmen in `sicherung.py` (`_ausnehmen`). Offen: die Entscheidung zur Aufbewahrung „Verlauf gelöscht“ (TASK-143) bestimmt die Voreinstellung `papierkorb_tage`; bis dahin gilt 30.
- 2026-12-19: Akzeptanzkriterien Welle 4 ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`).
- PO-Entscheidung 2026-12-19 (DEC-008): Papierkorb 30 Tage; Sicherungsausnahmen bestätigt.
- 2026-12-20 (R4-BE) Umsetzung: neues Modul `core/aufbewahrung.py`; `Schreiber.bereinige` und `Verlauf.bereinige` folgen den Fristen (0 = nie) und melden jede Löschung ins Journal (`op: aufbewahrung`, `status: geloescht`); `Verlauf.gleiche_index_ab`; Arbeiter gleicht auch die Tag-Statistik ab. Test zuerst: der neue Testmodul scheiterte vorab beim Import (Collection-Fehler), danach 26 grün.
- Offene Frage (PO): Grenzen der Fristen sind festgelegt als wortlaut_tage 0 oder 1..30, versionen_tage 0 oder 1..365, versionen_laeufe 0 oder 10..10000, papierkorb_tage 0 oder 30..365 (Untergrenze 30 nach Review F-06) (Konzept nennt nur „Ober- und Untergrenzen“ ohne Werte) – bitte bestätigen.
- 2026-12-20 (R4-BE) Nacharbeit nach `docs/reviews/REVIEW-2026-12-20-task-136.md`, Test zuerst (11 rot in `tests/test_aufbewahrung_haertung.py`, im Aktivitätsprotokoll vermerkt): F-01/SEC-02 `Verlauf.protokolliere` löscht nichts mehr, der Wortlaut wird nur noch vom Auftrag gelöscht (mit Journal); der Test `test_mem004_...` in `tests/test_verlauf.py` löst die Löschung jetzt über `Aufbewahrung.taeglich` aus (gleiche Erwartungen, nur der Auslöser wechselte). F-02/SEC-01 Symlinks auf `brain`, `.gk`, `versionen`, `papierkorb`, `wortlaut`, auf Laufordner und Wortlautdateien werden nie gefolgt (`Schreiber.ohne_symlink`). F-04 `_erledigt` prüft auf Gleichheit. F-05 „Verlauf zeigen“ (Woche) und `Tagstatistik` folgen `wortlaut_tage`. F-06 Untergrenze `papierkorb_tage` 30. F-07 vorhandene `Verlauf`-Instanz wird übergeben (`app.py`). SEC-03/04 Journal `geplant` vor dem Löschen, danach `geloescht` oder `teilweise`. SEC-05 Hinweis zu `wortlaut_tage: 0` in `gedaechtnis_ki.yaml`. Der Kern führt den Auftrag über `gk_pflege` aus (Rückfall), nicht beim Schreiben.
