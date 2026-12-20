---
id: TASK-126
type: TASK
title: "Stufe 1a: Tag-Pflege: Synonyme, Hierarchie, `Tags.md`"
level: B
parent: EPIC-110
depends_on: [TASK-124, TASK-140, TASK-141, TASK-145]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-16 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-16); nachträglich angelegt auf Wunsch des PO" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Task-Zyklus gestartet (Test zuerst)" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung fertig, Nachweise im Ticket; ci/local nicht gelaufen" }
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker F-04/F-05 und SEC-F-53/54 behoben (Korrekturrunde 1), Security-Audit bestanden; ci/local grün. Reste als Folgeticket TASK-162; PO-Frage Tags.md-Handänderungen offen (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Tag-Pflege: Synonyme, Hierarchie, `Tags.md`
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-16), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §8.4 und Auftrag `tagpflege` (§7.1); Härtung der Register-Datei liegt in TASK-140/141
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Register-Schreibweg: `Schreiber` bekommt eine Methode für `brain/.gk/tags.json` und `Tags.md` mit Schreibsperre, Journal (`op: tag_synonym`/`tag_bereich`), Vorzustand unter `versionen/` und Schwärzer; der Pfadschutz gegen `.gk` bleibt für Modellpläne bestehen (Test: ein Plan kann `tags.json` nicht über Pfade ändern, nur über die beiden Operationen)
- [x] Operation `tag_synonym{von, nach}`: beide Tags werden mit `normalisiere_tag` geprüft (TASK-114/140), `von` erhält Status `ersetzt` mit Verweis, Zähler und Themenzuordnung von `von` gehen auf `nach` über; Tags mit Status `fest` und Zyklen (A→B→A) werden abgelehnt; ein Synonym wird beim **Lesen** aufgelöst, bestehende Zeilen des Wortlauts und der Tagesnotizen werden nicht umgeschrieben (Tests, auch mit Altbestand)
- [x] Operation `tag_bereich{tag, bereich}`: ordnet einen Tag einem **vorhandenen** Bereich zu (`TagRegister.bereiche()`); ein noch nicht bestätigter oder unbekannter Bereich wird abgelehnt – neue Bereiche entstehen nur über `bereich_vorschlagen` und deine Bestätigung (Test)
- [x] Die Statusübergänge aus Konzept §8.4 (`kandidat → aktiv` nach 3 Vorkommen an 2 Tagen, `aktiv → ruhend` nach 90 Tagen, `ruhend → aktiv` bei Wiederverwendung) bestehen seit TASK-114 und bleiben unverändert (bestehende Tests grün); neu: Tags mit Status `fest` (vom Menschen in `Tags.md` festgelegt) ändert die KI nie (Test)
- [x] `Tags.md` wird aus dem Register erzeugt (Tag, Bereich, Status, Synonyme, Anzahl, zuletzt) und über den Schreiber geschrieben (damit erfüllt TASK-141 sein Kriterium zu `Tags.md`; Doppelarbeit vermeiden); Zellen sind maskiert; Handänderungen in einer Spalte „Notiz“ und das Festlegen eines Tags auf `fest` durch den Menschen bleiben erhalten (Tests; „Mensch gewinnt“ nach TASK-131)
- [x] Auftrag `tagpflege` (täglich, Konzept §7.1): Prompt nur aus dem Register (Datenklasse K1, `tags`), Registernamen stehen im gekennzeichneten Datenblock (TASK-140); der Planer darf nur `tag_synonym` und `tag_bereich` liefern (Erlaubnis je Auftragsart, TASK-145); seltene Tags (≥ 60 Tage ohne Vorkommen) werden nur als Vorschlag markiert, nie gelöscht (Tests)
- [x] Rangfolge bei knappem Kontingent (Konzept §6.7): `tagpflege` steht hinter `themenpflege` und vor Proben; bei erreichtem Tageszähler wird zurückgestellt, nicht verworfen (Test mit Fake-Zähler)
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün  _(ci/local grün 2026-12-20: 2233 passed, 13 skipped)_

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`; Welle 4).
- 2026-12-19: Im Code vorhanden: `TagRegister` (`lese`, `zaehle`, `vorrat`, `uebersicht`, `schreibe_uebersicht`, Statuslogik `pflege_status`). Offene Befunde SEC-F-10 (Tags.md am Schreiber vorbei) und SEC-F-11 (Vorrat im festen Systemtext) liegen in TASK-141/140/145.
- 2026-12-19: Akzeptanzkriterien Welle 4 ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`).
- 2026-12-20 Umsetzung (R4-BE): `core/gedaechtnis_schreiber.py` (Register-Schreibweg `_schreibe_register`, `tag_synonym`, `tag_bereich`, `tag_fest`, `schreibe_tags_uebersicht` übernimmt Notiz und `fest`; `REGISTER_REL` in Prüf- und Rücknahmeweg erlaubt), `core/tags.py` (`uebersicht(notizen)` mit Spalten Tag/Bereich/Status/Thema/Synonyme/Anzahl/zuletzt/Notiz, `lese_handaenderungen`), `gk/tagpflege.py` (Auftrag `tagpflege`, seltene Tags nur als Vorschlag), `gk/planer.py`, `gk/arbeiter.py`, `gk/datenklassen.py`, `core/gk_auftrag.py` (Nummern ab 950 = hinter Themenpflege), `core/gedaechtnis.py` (Rückfall ignoriert `tagpflege`), neue Tests `tests/test_tagpflege.py` (44).
- 2026-12-20 Test zuerst: erster Lauf von `tests/test_tagpflege.py` vor der Umsetzung: 39 rot, 5 grün; danach 44 grün.
- 2026-12-20 Regression: `pytest -m "not langsam und not zeit"` 2155 passed, 13 skipped; `ruff check` für die eigenen Dateien sauber (offen sind Zeilen in `gedaechtnis_schreiber.py` 609/1242 und `tests/test_mensch_ki.py` von Strang A).
- 2026-12-20 `Lauf.schreibe_tags_uebersicht` (TASK-141) wird genutzt, `TagRegister.schreibe_uebersicht` (am Schreiber vorbei) wird im Arbeiter nicht verwendet; die Methode bleibt wegen bestehender Tests (`test_tags.py`).
- 2026-12-20 Berührung von Strang-A-Code (je eine Zeile, bitte beim Zusammenführen beachten): `Lauf._pruefe_datei` und `Lauf._ruecknahme_ziel` lassen `brain/.gk/tags.json` (`REGISTER_REL`) zu, sonst würde der Prüflauf (TASK-130) Registeränderungen als „nicht lesbar“ zurücknehmen; `_ziel` bleibt für alle anderen Wege gesperrt.
- OFFEN (PO): (1) „Tags.md“-Spalten und die Möglichkeit, `fest` über die Spalte „Status“ zu setzen, sind Auslegung von Kriterium 5. (2) Eine Handänderung der Spalten Bereich/Synonyme/Anzahl wird überschrieben (nur Notiz und `fest` bleiben). (3) Rangfolge „vor Proben“ ist nicht testbar, solange es keine Proben gibt (TASK-125). (4) `ci/local` nicht gelaufen, deshalb Kriterium 7 nicht abgehakt.
