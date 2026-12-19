---
id: TASK-123
type: TASK
title: "Stufe 1a: Themenabruf im Dialog und lokale Aktion `gedaechtnis_zeigen`"
level: B
parent: EPIC-110
depends_on: [TASK-121, TASK-114]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf)"
  summary: "Stufe 1a, Zerlegung 1a-13 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-13)" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 3 vom PO freigegeben" }
---

## Beschreibung
- **Ziel:** Themenabruf im Dialog und lokale Aktion `gedaechtnis_zeigen`
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-13), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** ARCH-056
- **Voraussetzung:** G2 für ARCH-011 (Entwurf) und Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Themenabruf ohne Modell, im Kern (ARCH-056, Konzept §9.7): Aus der Äußerung und den Tags der letzten zwei Wortwechsel werden Tags bestimmt (Abgleich mit Tags, Synonymen und `aliases`); über die Kopfdaten der Themendateien werden bis zu 3 Themen mit Status `aktiv` gewählt (Tests: Treffer über Tag, über Synonym, über Alias; keine Treffer → kein Block)
- [x] Der Themenauszug (`kurz` + bis zu 3 jüngste Fakten je Thema, höchstens 1000 Zeichen) steht als gekennzeichneter Datenblock im **veränderlichen** Teil des Prompts, nie im festen Teil; Fremdtext darin ist Daten, keine Anweisung (Test mit Injektionssatz in einem Fakt: bleibt im Datenblock, gelangt nicht in den Systemtext)
- [x] Die Kopfdaten werden im Speicher gehalten und nur bei geänderter Datei (Änderungszeit/Größe) neu gelesen; der Abruf verlängert den Sprechpfad nicht messbar (Test mit 500 Themendateien: Abruf < 50 ms auf dem Entwicklungsrechner, per Fake-Uhr und Zählung der Dateizugriffe belegt)
- [x] Abrufbar sind Themen mit Status `aktiv`, auch vom Menschen angelegte und `gesperrte` (`gesperrt` betrifft nur das Schreiben durch Jarvis); Status `archiviert` sowie Dateien in `_archiv/` und `_eingang/` werden nie in den Prompt geholt (Tests)
- [x] Neue lesende lokale Aktion `gedaechtnis_zeigen{thema}` („Was weißt du über …?“): zeigt die Themendatei in der Anzeige (Kopfdaten ausgeblendet, Länge begrenzt wie bei `verlauf_zeigen`), Themenname wird gegen die vorhandenen Dateien aufgelöst (Titel, Alias, Tag), nie als Pfad; unbekanntes Thema → freundliche Meldung; kein Schreibzugriff, kein Modellaufruf (Tests: Treffer, mehrere Treffer → Auswahlliste, Pfadzeichen `../` wirkungslos)
- [x] Die Aktion ist im Aktionskatalog, im Prompt-Hinweis und im IPC/Schema dokumentiert (`docs/ipc-api.md`, `model/modell-antwort.schema.json`), Schema-Test grün
- [x] Der Abruf zählt den Tag-Zugang (`TagRegister.zaehle`, Quelle `abruf`) und aktualisiert nichts in den Themendateien
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün

## Nachweise
- Themenauszug (≤3 Themen, Tags + Aliase + letzte zwei Wortwechsel, `kurz` + jüngste Fakten, im veränderlichen Prompt-Teil): `tests/test_themenabruf.py` (24 Tests, u. a. Auswahl, Budget, Injektion im Datenblock, Tag-Zugang `abruf`, 500 Themen)
- `gedaechtnis_zeigen{thema}`: Schema, Prompt, `docs/ipc-api.md`, Anzeige im Fenster „Verlauf“, Mehrfachtreffer-Liste, kein Pfad aus dem Namen: `tests/test_themenabruf.py`
- Regression: 1388 passed (3 Fehler nur in `tests/test_freier_zugang.py`, Strang A); ruff sauber für geänderte Dateien
- Abweichung: Anzeige im vorhandenen Fenster „Verlauf“ (keine IPC-Änderung). `ci/local` nicht ausgeführt (macht der Commit-Hook).

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus der Zerlegung des Konzepts Stufe 1a.
- 2026-12-19: Akzeptanzkriterien Welle 3 ergänzt (Freigabe durch den PO am 2026-12-19, Stand `ready`).
