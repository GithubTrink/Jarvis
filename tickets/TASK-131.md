---
id: TASK-131
type: TASK
title: "Stufe 1a: Mensch ↔ KI: Prüfsummen, `gesperrt`, „Mensch gewinnt“, `.obsidian` unberührt; Obsidian-Prüfer"
level: B
parent: EPIC-110
depends_on: [TASK-121, TASK-122]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-21 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-21)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Rot zuerst (16 von 36 rot, Prüfer-Modul fehlte); Umsetzung Schreiber, Prüfer, CLI; ein Bestandstest nur an der Handänderungs-Stelle angepasst (DEC-008); ruff grün; schnelle Regression 2069 passed ohne Strang-B-Tests; ci/local nicht gelaufen; Kritiker steht aus" }
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker bestanden, Security-Audit G8 bestanden; ci/local grün (2233 passed) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Mensch ↔ KI: Prüfsummen, `gesperrt`, „Mensch gewinnt“, `.obsidian` unberührt; Obsidian-Prüfer
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-21), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** SIC-22
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Handänderung nach Konzept §10.4: Ist die Prüfsumme einer vom Schreiber verwalteten Datei in `.gk/stand.json` ≠ Prüfsumme der Datei, wird die geplante Operation für diese Datei **nicht** ausgeführt; die Datei gilt als neue Grundlage (Prüfsumme wird übernommen), Journalzeile `mensch_geaendert`, die Operation wird im nächsten Lauf neu geplant (Test: zwei Läufe, Handänderung dazwischen, zweiter Lauf wirkt auf der geänderten Datei, Handtext bleibt). **Hinweis zur Änderung des Bestands:** TASK-116/121 legen bei Handänderung heute einen Vorschlag in `_eingang/` ab; die zugehörigen Tests werden nur angepasst, soweit der PO diese Änderung ausdrücklich bestätigt (offene Entscheidung, siehe `docs/discovery/welle4-uebersicht.md`)
- [x] `gesperrt: true`, `verwaltet: mensch` und Dateien ohne Kopf werden nie geändert; Verweise **auf** solche Dateien sind erlaubt; Dateien des Menschen werden nie verschoben oder umbenannt (Tests je Fall, auch für `fakt_hinzufuegen`, `kurz_setzen`, die Operationen aus TASK-125 und `MEMORY.md`)
- [x] Eigene Abschnitte des Menschen bleiben immer erhalten: `## Notizen` und jeder unbekannte Abschnitt (`## Eigenes`) sind nach 10 beliebigen Operationen byte-gleich; der Schreiber ersetzt nur seine eigenen Abschnitte (Test mit gemischtem Dateiinhalt, Vergleich der Abschnittstexte)
- [x] Vom Menschen entfernte Fakten: Fehlt ein bekannter Faktanker (`^f-…`) in einer Datei, wird der Anker in `stand.json` unter „vom Menschen entfernt“ vermerkt und derselbe Fakt wird nicht erneut angelegt (`fakt_hinzufuegen` mit gleichem Anker → Journal `vom_menschen_entfernt`, keine Wirkung) (Test)
- [x] Vom Menschen gelöschte Themendatei: gilt als entfernt, kein Neuanlegen unter demselben Namen (`thema_anlegen` → Journal `vom_menschen_entfernt`), Verweise in `## Verwandt` und `## Unterthemen` anderer Dateien werden beim nächsten Lauf bereinigt (nur diese Zeilen, nichts sonst) (Tests)
- [x] Umbenennen oder Verschieben durch den Menschen: Die Datei wird am Kopf (`titel` und `erstellt`) wiedererkannt, der neue Ort ersetzt den alten in `stand.json`; es entsteht keine Doppelanlage, Verweise rührt der Schreiber nicht an (Obsidian passt sie an) (Test mit umbenannter und verschobener Datei)
- [x] Der Schreiber lehnt jeden Pfad ab, dessen Teil mit `.` beginnt, außer `.gk` für seine eigenen Zwecke (heute nur `brain/.obsidian` und `brain/.gk` an zweiter Stelle geprüft): auch `brain/memory/.versteckt.md`, `brain/memory/.obsidian/x`, Symlink-Pfade nach `.obsidian` und absolute Pfade (Tests); ein Test belegt über alle Schreiber-Testläufe, dass eine Prüfsumme des Ordners `brain/.obsidian/` (von der der Test eine Beispielstruktur anlegt) vorher und nachher gleich ist (Konzept §16)
- [x] Obsidian-Prüfer als Modul `jarvis.gk.vaultpruefer` und Aufruf `python -m jarvis.gk --pruefe-vault` (nur lesend, ohne Netz, ohne Schlüssel): prüft Kopfdaten gegen das Schema (nur einfache Typen, Datum `JJJJ-MM-TT`, Verweise in Anführungszeichen), Wikilinks (Ziel vorhanden, Dateiname im Vault eindeutig, keine Markdown-Verweise auf Pfade), Tags (Normalform nach TASK-114), Blockanker (nur Buchstaben, Ziffern, Bindestrich) und dass keine `.canvas`-Dateien entstehen; Ausgabe: Liste der Befunde mit Datei und Regel, **ohne Textinhalte**; Exit-Code 0/1 (Tests mit gutem und schlechtem Beispielvault)
- [x] Eigenschaftstest: Nach einer Folge von mindestens 20 Operationen aller bisher umgesetzten Arten (TASK-121, 122, später 125) meldet der Prüfer keine Befunde; so bleibt die Obsidian-Tauglichkeit gegen künftige Änderungen abgesichert (Test)
- [x] Anforderung SIC-22 (Mensch hat Vorrang, `.obsidian` unberührt) und MEM-16 (Obsidian-taugliche Ablage) sind in `docs/requirements.md` mit Prüfung und Nachweis verknüpft; die einmalige Sichtprüfung in Obsidian durch den PO liegt in TASK-137 (nicht hier doppelt)
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün  _(ci/local grün 2026-12-20: 2233 passed, 13 skipped)_

## Umsetzung und Nachweis
- Rot zuerst: `tests/test_mensch_ki.py` (16 von 36 rot) und `tests/test_vaultpruefer.py` (Sammelfehler, Modul fehlte); danach grün.
- Handänderung (DEC-008 Punkt 4): `HandGeaendert` → Ergebnis `mensch_geaendert`, Prüfsumme übernommen, Journalstatus `mensch_geaendert`, kein Vorschlag. Bestand angepasst: `tests/test_gedaechtnis_schreiber.py::test_vom_menschen_geaenderte_datei_wird_nicht_ueberschrieben` (Erwartung `vorschlag` → `mensch_geaendert`, kein `_eingang/`), nur an dieser Stelle.
- `gesperrt` (auch `"true"`/`yes`), `verwaltet: mensch`, Dateien ohne Kopf: nie ändern, nie verschieben (`entferne` auf Themendateien); Verweise auf sie erlaubt. Eigene Abschnitte: Abschnittsgrenzen jetzt zeilenanfangsgenau (`\n## Name\n`), `kurz_setzen` ersetzt nur bis zur nächsten Überschrift (vorher hätte ein eingeschobener Abschnitt `## Eigenes` zwischen Kurzfassung und Fakten überschrieben werden können).
- `stand.json` neu: `anker`, `themen`, `vom_menschen_entfernt`, `entfernte_themen`; Erkennung gelöschter, umbenannter, verschobener Themendateien am Kopf (`titel`, `erstellt`) zu Beginn von `fuehre_aus`; Verweiszeilen in `## Verwandt`/`## Unterthemen` werden bereinigt.
- Punkt-Pfad-Sperre und Symlink-Ablehnung in `Lauf._ziel`; `.obsidian`-Prüfsumme in Test belegt.
- `jarvis.gk.vaultpruefer`, `python -m jarvis.gk --pruefe-vault`; Eigenschaftstest mit 25 Operationen plus Themenliste und Tagesnotiz ohne Befund.
- `docs/requirements.md`: SIC-22 und MEM-16 verknüpft.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Grundlage im Code: `gesperrt`/`verwaltet: mensch` und der Prüfsummenvergleich (`_pruefe_mensch`, `stand.json` → `dateien`) bestehen seit TASK-116/121; neu sind Neuplanung, Listen „vom Menschen entfernt“, Wiedererkennung, die vollständige Punkt-Pfad-Sperre und der Prüfer. Die Empfehlung gegen Sync-Erweiterungen im Vault (Konzept §10.3, Frage F-9) wird in TASK-137 dokumentiert.
- 2026-12-19: Akzeptanzkriterien Welle 4 ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`).
- PO-Entscheidung 2026-12-19 (DEC-008): Handänderung = neue Grundlage, im nächsten Lauf neu planen (Konzept §10.4), kein Vorschlag mehr; Tests entsprechend anpassen.
