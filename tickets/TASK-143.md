---
id: TASK-143
type: TASK
title: "Stufe 1a: Aufbewahrung „Verlauf gelöscht“: Papierkorb 30 Tage, Erststand, ehrliche Antwort"
level: B
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "Review Welle 2, 2026-12-19"
  summary: "Kritiker TASK-116/117 F-05; PO-Entscheidung nötig (Empfehlung: 30 Tage)"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus Kritiker- und Security-Review Welle 2" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Rot zuerst: test_antwort_auf_verlauf_loeschen_nennt_papierkorb_und_frist (Antwort war nur 'Verlauf gelöscht.'); Umsetzung: Antwort in orchestrator._gedaechtnis_befehl; Regression 1924 passed; test_gedaechtnis Erwartung an neuen Wortlaut angepasst (DEC-008)" }
  - { ts: 2026-12-20T00:00:00Z, by: PO, event: decision, note: "DEC-010: Wortlaut des Tages geht mit in den Papierkorb (30 Tage), Erststand bleibt dauerhaft; Kriterium 3 bestätigt" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: review, to: in-arbeit, note: "DEC-010 umsetzen (SEC-F-37, Kritiker F-03); Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Rot zuerst (4 von 12 rot: Wortlaut nach Löschen noch auffindbar, nicht im Papierkorb, nur-Wortlaut zählt nicht als gelöscht, Antwort ohne Wortlaut/Sicherung). Umsetzung: Lauf.entferne_wortlaut (Papierkorb des Laufs, ISO-Datum geprüft, Symlinks weder verfolgt noch bewegt, .abschnitt mit), Gedaechtnis.verlauf_loeschen, Antwort im Orchestrator; bereinige des Schreibers erfasst den Wortlaut im Papierkorb nach 30 Tagen. Wortlaut kommt nie in Sicherung oder Erststand (geprüft), daher nennt die Antwort nur die Zusammenfassung in älteren Sicherungsständen. Regression 2008 passed (not langsam und not zeit), ruff grün" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: review, to: in-arbeit, note: "SEC-F-46 beheben (Gesprächsspeicher und offene Arbeiter-Aufträge nach Löschen von heute/gestern); Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Rot zuerst (Probe: löschen, weitere Frage, pflege erzwingen: zeigen heute enthielt den gelöschten Inhalt, Profil das MERKEN, Modellkontext den Inhalt, Auftrag des Tages blieb offen). Umsetzung: Orchestrator._vergiss_dialog (Dialog verworfen, wenn er Inhalt des gelöschten Tages hält; Tage werden mitgeführt), Gedaechtnis.tag_von, Auftragsordner.verwirf_tag (offen/in_arbeit/zurueckgestellt/rueckfall plus Ergebnisse, als erledigt markiert). SEC-F-47 nur geprüft, nicht geändert. Tests 5 neu in test_aufbewahrung_verlauf.py" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: review, to: in-arbeit, note: "SEC-F-49..52 beheben (Nachtest, K-02..K-07); Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Rot zuerst (5 Tests in test_aufbewahrung_verlauf.py: SEC-F-49 Mitternacht, 50b Rückfall, 50c Thread, 51 Tagprüfung/Ordnerlink, 52 Wiederholen). Umsetzung: pflege() vereinigt _dialog_tage (|=); Löschbefehl und _vergiss_dialog unter Orchestrator-_sperre (schließt sich mit pflege aus); Gedaechtnis._rueckfall prüft unter der Schreibsperre Auftragsordner.im_rueckfall; verwirf_tag erzwingt ISO-Datum (ValueError) und überspringt Ordnerlinks; _vergiss_dialog leert _letzte, _letzte_tags und Langfassungen (Befehlssatz.vergiss_langfassungen). OFFEN: test_sec_f_50c prüft auch das Profil und bleibt rot, weil Verlauf löschen MERKEN-Punkte nie aus dem Profil entfernt (Entscheidung PO nötig)" }
  - { ts: 2026-12-20T07:30:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker (Nachtest) und Security-Audit bestanden; K-08 vom PO entschieden: Notiz von heute bleibt, Antwort nennt es (Zeit geschätzt); Folgeticket TASK-155" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Aufbewahrung „Verlauf gelöscht“: Papierkorb 30 Tage, Erststand, ehrliche Antwort
- **Quelle:** Kritiker TASK-116/117 F-05; PO-Entscheidung nötig (Empfehlung: 30 Tage); Berichte unter `docs/reviews/` (2026-12-19)
- **Abgrenzung:** nur die genannten Funde.

## Akzeptanzkriterien
- [x] PO legt die Aufbewahrungsdauer fest (Empfehlung: 30 Tage Papierkorb) – DEC-008: 30 Tage; Test `test_aufbewahrung_ist_30_tage`, `test_geloeschter_verlauf_liegt_im_papierkorb_und_bleibt_30_tage`
- [x] Antwort auf „Lösche den Verlauf“ nennt Papierkorb und Frist – `test_antwort_auf_verlauf_loeschen_nennt_papierkorb_und_frist`, `test_antwort_ohne_verlauf_verspricht_keinen_papierkorb`
- [x] Der Erststand hat eine festgelegte Aufbewahrung – Festlegung: bleibt dauerhaft, wird von `bereinige` nie gelöscht (Kommentar an `AUFBEWAHRUNG_TAGE`); `test_erststand_wird_nie_durch_die_bereinigung_geloescht`. Hinweis: Dauer „dauerhaft“ ist meine Auslegung, DEC-008 nennt den Erststand nicht ausdrücklich; PO hat bestätigt (DEC-010 Nr. 2); Test `test_erststand_enthaelt_nie_wortlaut_und_bleibt_dauerhaft`.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Reviews zu Welle 2.
- PO-Entscheidung 2026-12-19 (DEC-008): Papierkorb 30 Tage, ehrliche Antwort; die Entscheidung ist hiermit getroffen.
- 2026-12-20 (DEC-010, SEC-F-37, Kritiker F-03): „Lösche den Verlauf von heute/gestern“ nimmt den Wortlaut des Tages mit (`Lauf.entferne_wortlaut`): nicht mehr über Verlauf zeigen/suchen auffindbar, 30 Tage im Papierkorb unter `wortlaut/<tag>.jsonl` (wiederherstellbar), danach durch `Schreiber.bereinige` endgültig gelöscht. Die 7-Tage-Aufbewahrung des Wortlauts bleibt sonst unverändert. Antwort nennt Papierkorb, Frist und Wortlaut; Sicherungsstände (bis 14) können nur die Zusammenfassung enthalten, der Wortlaut wird nie gesichert (`sicherung.py`, Erststand ignoriert `wortlaut`), dies steht in der Antwort. Restrisiko Erststand laut DEC-010. Tests: `tests/test_aufbewahrung_verlauf.py` (7 neue).
- 2026-12-20 (SEC-F-46): Nach „Lösche den Verlauf von heute/gestern“ wird der Gesprächsspeicher des Orchestrators verworfen, sofern er Inhalt dieses Tages hält (der Orchestrator führt die Tage des Inhalts mit; ein Tag lässt sich nicht herauslösen, es wird der ganze Speicher verworfen). Offene Arbeiter-Aufträge des Tages werden verworfen und als erledigt markiert (`Auftragsordner.verwirf_tag`). Danach stimmt „endgültig weg“ für Zusammenfassung, Profil und Modellkontext. Grenze: Hat ein Arbeiter einen Auftrag bereits geschrieben, bevor gelöscht wird, löscht der Befehl dieses Ergebnis wie jede Tageszusammenfassung; liefert er danach noch, wird das Ergebnis verworfen (`liefere` nur bei gehaltenem Auftrag). Siehe Review: `docs/reviews/SECURITY-2026-12-20-task-140-141-143.md` SEC-F-46.
- SEC-F-47 (Erststand beim ersten Lauf enthält die gelöschte Alt-Zusammenfassung): geprüft, nicht geändert. Die Antwort nennt den Erststand nicht und „danach ist er endgültig weg“ stimmt in diesem Randfall nicht; eine saubere Korrektur braucht Eingriff in den Schreiber (Folgeticket).
- 2026-12-20 (PO, DEC-010 Ergänzung, Variante 2): Das Löschen betrifft Tagesnotiz, Wortlaut, Gesprächsspeicher und offene Aufträge, nicht das Profil; die Antwort nennt „Vergiss …“. Test `test_sec_f_50c…` prüft deshalb Tagesnotiz (außerhalb des Papierkorbs) und Modellkontext; die Antwort enthält den Profil-Hinweis.
- 2026-12-20 (PO, K-08): Nach „Lösche den Verlauf von gestern“ bleibt die Notiz von heute unangetastet; die Antwort sagt: „Was davon in die Notiz von heute eingeflossen ist, bleibt dort.“ Test `test_antwort_zu_gestern_nennt_die_notiz_von_heute_zu_heute_nicht` (zuerst rot).
