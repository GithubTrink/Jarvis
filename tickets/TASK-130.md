---
id: TASK-130
type: TASK
title: "Stufe 1a: Rücknahme (Befehl und Kommandozeile), Prüflauf nach dem Schreiben, Notbremse"
level: B
parent: EPIC-110
depends_on: [TASK-116, TASK-121]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-20 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-20)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Rot zuerst (test_ruecknahme.py, Sammelfehler Import); Umsetzung Schreiber, Notbremse, Prüflauf, Kommandozeile, Sprachbefehl; ruff grün; schnelle Regression grün bis auf test_wortlaut::test_tags_sind_nicht_suchbar (TASK-132 Strang B); ci/local nicht gelaufen; Kritiker steht aus" }
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker F-02 (Notbremse in Auftragsgruppe) behoben, Security-Audit G8 bestanden; ci/local grün. Reste als Folgetickets TASK-157, TASK-159, TASK-161 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Rücknahme (Befehl und Kommandozeile), Prüflauf nach dem Schreiben, Notbremse
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-20), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** SIC-19
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Rücknahme eines Laufs (`Schreiber.zuruecknehmen(lauf)`, unter der Schreibsperre): Dateien mit Vorzustand unter `brain/.gk/versionen/<lauf>/` werden atomar wiederhergestellt; Dateien, die der Lauf neu angelegt hat (Journal: `vorher_sha` leer), werden nach `.gk/papierkorb/<lauf>/` verschoben, **nie gelöscht**; jede Rücknahme schreibt eigene Journalzeilen (`op: zuruecknehmen`, Ursprungslauf, Status) (Tests: geänderte, neue, entfernte (aus dem Papierkorb zurück) und verschobene Datei; Baum danach byte-gleich dem Stand vor dem Lauf)
- [x] Mensch gewinnt auch bei der Rücknahme: Wurde eine Datei seit dem Lauf geändert (Prüfsumme ≠ `nachher_sha` des Laufs), wird sie **nicht** überschrieben; sie bleibt, ein Eintrag im Vorschlagsordner `_eingang/` nennt Datei und Grund, der Rest des Laufs wird trotzdem zurückgenommen (Test mit Handänderung zwischen Lauf und Rücknahme)
- [x] Rücknahme ist idempotent und prüft vorher vollständig: ein zweiter Aufruf für denselben Lauf ändert nichts (Journalvermerk `schon_zurueckgenommen`); ein unbekannter Lauf oder ein Lauf, dessen Vorzustände schon aufbewahrt gelöscht sind, endet mit klarer Meldung und **ohne Teilwirkung** (Tests); die Laufkennung wird gegen das Muster `JJJJMMTTThhmmss-…` geprüft, Pfadzeichen werden abgelehnt (Test mit `../`)
- [x] Kommandozeile `python -m jarvis.gk --zuruecknehmen <lauf>` und `--laeufe` (listet die jüngsten Läufe mit Zeit, Modell, Zahl der Dateien und Status, ohne Inhalte); Exit-Code 0 bei Erfolg, 1 bei Fehler, 2 bei unbekanntem Lauf; die Kommandozeile nimmt die Schreibsperre und läuft ohne Netz und ohne Schlüssel (Tests mit `main([...])` und temporärem `JARVIS_HOME`)
- [x] Sprachbefehl „Gedächtnis zurücknehmen“ (lokal, ohne Modellaufruf, in der Befehlskonfiguration `befehle`): nimmt den jüngsten noch nicht zurückgenommenen Lauf der Gedächtnis-KI zurück (nicht die „Merk dir“-Läufe des Kerns, außer der PO sagt „… alles“ – nicht Teil dieses Tickets); die Antwort nennt Zahl der Dateien und den Papierkorb; ohne rücknehmbaren Lauf eine freundliche Meldung (Tests: Befehlserkennung, Wirkung, Antworttext, kein Modellaufruf)
- [x] Prüflauf nach dem Schreiben: Nach jedem Lauf der Gedächtnis-KI wird jede geschriebene Datei neu gelesen und gegen das Kopfschema (`SchemaVerletzt` aus TASK-121; für `MEMORY.md` die Hub-Prüfung aus TASK-122) geprüft; bei einem Fehler wird der **ganze Lauf** sofort zurückgenommen, das Journal trägt Status `pruefung_fehlgeschlagen`, die Anzeige erhält einen Hinweis (`hinweis_schreiben`) (Test mit einem absichtlich fehlerhaften Schreibweg)
- [x] Notbremse: Mehr als 2 zurückgenommene Läufe an einem Tag (Rücknahme durch Prüflauf **oder** durch den Menschen, Tag nach Datenwurzel-Uhr) schalten den Arbeiter bis zum nächsten Tag ab: Zustand in `~/.jarvis/gk/notbremse.json` (atomar, überlebt Neustart), der Arbeiter nimmt keine Aufträge mehr an, offene Aufträge gehen über die Frist in den Rückfall auf das bisherige Verfahren, einmalige Meldung an die Anzeige; am nächsten Tag läuft er von selbst wieder an (Tests mit Fake-Uhr: Schwelle genau bei 2/3, Neustart mittendrin, Tageswechsel, Meldung nur einmal)
- [x] Anforderung SIC-19 (Rücknehmbarkeit) ist in `docs/requirements.md` mit Prüfung und Nachweis verknüpft; die Aufbewahrungsdauer der Vorzustände (30 Tage / 200 Läufe, Papierkorb 30 Tage) bleibt wie in `gedaechtnis_schreiber.py`, die Entscheidung zu „Verlauf gelöscht“ liegt bei TASK-143
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün  _(ci/local grün 2026-12-20: 2233 passed, 13 skipped)_

## Umsetzung und Nachweis
- Rot zuerst: `tests/test_ruecknahme.py` (31 Tests) lief vor der Umsetzung rot (Import von `LaufUngueltig`, `Notbremse`, … fehlte, Sammelfehler); danach grün.
- Schreiber: `Schreiber.zuruecknehmen(lauf, frist)`, `Lauf.zuruecknehmen`, `Schreiber.laeufe`, `zuruecknehmen_juengsten`, `Lauf.pruefe_geschriebene`; Journalzeilen `op: zuruecknehmen` mit `ursprung`; Marker `status: ok|teilweise`, Wiederholung `schon_zurueckgenommen`; Prüfung vollständig vor jeder Wirkung (`RuecknahmeUnmoeglich`, `LaufUnbekannt`, `LaufUngueltig`).
- Neue Datei `src/jarvis/core/notbremse.py` (Zustand `gk/notbremse.json`, atomar, Schwelle > 2 je Tag, Meldung einmal); Arbeiter nimmt bei aktiver Notbremse nichts an, Meldung über `hinweis_schreiben`.
- Prüflauf im Arbeiter (Abschnitt und Themenpflege): Fehler → ganzer Lauf zurückgenommen, Journal `pruefung_fehlgeschlagen`, Hinweis, Auftrag geht als `kein_modell` in den Rückfall; `themen.pruefe_hub` für `MEMORY.md`.
- Kommandozeile `--laeufe`, `--zuruecknehmen` (Exit 0/1/2, ohne Konfiguration/Netz/Schlüssel); Sprachbefehl `gedaechtnis_zuruecknehmen` in `befehle.yaml`, Antwort aus `Gedaechtnis.zuruecknehmen_letzten`.
- `docs/requirements.md` SIC-19 verknüpft.

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Grundlage im Code: Journal `brain/.gk/journal/<datum>.jsonl` (lauf, nr, op, datei, vorher_sha, nachher_sha, status) und `versionen/<lauf>/`, `papierkorb/<lauf>/` bestehen seit TASK-116/121; neu ist die Rücknahme selbst. Überschneidung: Härtung der Rechte und Sperrfrist in TASK-141, Aufbewahrung in TASK-136/143.
- 2026-12-19: Akzeptanzkriterien Welle 4 ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`).
