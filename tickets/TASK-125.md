---
id: TASK-125
type: TASK
title: "Stufe 1a: Operationen Teil 2: veraltet, verschieben, teilen, zusammenführen, archivieren; Betriebsart `probe`/`auto`"
level: B
parent: EPIC-110
depends_on: [TASK-121, TASK-124, TASK-130, TASK-145]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-15 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-15); nachträglich angelegt auf Wunsch des PO" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung fertig, Tests grün; ci/local nicht gelaufen" }
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker F-01 (thema_teilen: gelöschte/archivierte Namen) behoben, Security-Audit G8 bestanden; ci/local grün (2233 passed). Reste als Folgetickets TASK-158, TASK-160, TASK-161 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Operationen Teil 2: veraltet, verschieben, teilen, zusammenführen, archivieren; Betriebsart `probe`/`auto`
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-15), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §9.8 bis §9.10; Betriebsart nach DEC-006 (Vorgabe `auto`)
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Der Schreiber kennt fünf strukturelle Operationen mit geschlossenen Feldlisten (`_FELDER`): `fakt_veraltet{thema, fakt, grund, ersetzt_durch_text?}`, `fakt_verschieben{von, nach, fakt}`, `thema_teilen{thema, unterthemen[{titel, kurz, fakten[]}]}`, `themen_zusammenfuehren{von, nach}`, `thema_archivieren{thema, grund}`; `fakt` ist immer der Faktanker (`f-…`), nie Text; Längen, Einzeiligkeit, Maskierung, Schwärzer und Titelprüfung wie bei den Operationen aus TASK-121 (Tests je Operation, auch abgelehnte Fälle: unbekannter Anker, unbekanntes Thema, Zielthema = Quellthema)
- [x] `fakt_veraltet`: Die Zeile wandert durchgestrichen mit Enddatum nach `## Veraltet`, der Anker bleibt; mit `ersetzt_durch_text` entsteht der neue Fakt über `fakt_hinzufuegen` (Quelle aus dem Auftrag); Zeilen ohne Faktanker gelten als vom Menschen geschrieben und werden **nie** als veraltet markiert, höchstens als Widerspruch gemeldet (Konzept §9.10) (Tests)
- [x] `fakt_verschieben`: Anker und Text bleiben, die Zeile steht danach nur im Zielthema; beide Dateien werden in **einem** Lauf geändert und der Lauf ist alles-oder-nichts (scheitert die zweite Datei, ist die erste zurückgenommen) (Test mit gesperrtem Zielthema)
- [x] `thema_teilen`: neue Unterthemen entstehen nach den Namensregeln aus TASK-121 (Tiefe, Länge, Positivliste), die genannten Fakten wandern dorthin, das Ursprungsthema verweist unter `## Unterthemen`; **kein Fakt geht verloren** (Zahl der Fakten vorher = nachher, Test), nicht genannte Fakten bleiben im Ursprungsthema
- [x] `themen_zusammenfuehren`: Fakten wandern ins Zielthema (gleicher Anker nur einmal), das Quellthema geht nach `brain/memory/_archiv/` mit `ersetzt_durch` und Status `archiviert`; Verweise auf das Quellthema bleiben auflösbar (Dateiname im Vault bleibt eindeutig); Themen mit `fest: true` oder `gesperrt: true` werden nie zusammengeführt (Tests)
- [x] `thema_archivieren`: Status `archiviert`, Datei nach `_archiv/`; wird nie ausgeführt für `fest`-Themen; archivierte Themen erscheinen nicht in `MEMORY.md` (TASK-122) und nicht im Themenabruf (TASK-123), bleiben aber durchsuchbar (Test mit der Suche aus TASK-132, sobald vorhanden, sonst Dateitest)
- [x] Betriebsart aus `gedaechtnis_ki.yaml` (`probe`/`auto`, Vorgabe `auto`; Parameter `betriebsart` des Schreibers besteht): bei `probe` werden die fünf strukturellen Operationen **nur** als Vorschlag in `_eingang/vorschlaege.md` abgelegt (Datei bleibt byte-gleich, Test), bei `auto` direkt ausgeführt; hinzufügende Operationen, `kurz_setzen`, `verweis_setzen`, `thema_anlegen` bleiben in beiden Arten direkt; `bereich_vorschlagen` bleibt in beiden Arten ein Vorschlag; derselbe Vorschlag wird nicht doppelt abgelegt (Test: Plan zweimal ausführen → eine Zeile)
- [x] Die Auslöser der Regeln aus Konzept §9.9 werden rechnerisch ermittelt und dem Planer des Auftrags `themenpflege` (TASK-124) als Hinweis mitgegeben, nur mit Titeln und Zahlen: Teilen ab > 6000 Zeichen oder > 40 Fakten **und** Teilgruppe ≥ 8 Fakten; Zusammenführen bei Tag-Ähnlichkeit ≥ 0,6 und beiden Themen < 10 Fakten oder überschneidenden Titeln/`aliases`; Archivieren nach 180 Tagen ohne neue Quelle und Abruf; Zwischenebene bei > 12 Themen je Bereich (Tests genau an den Grenzen; Hinweise enthalten keine Faktentexte)
- [x] Erlaubnis je Auftragsart (Mechanismus aus TASK-145): `themenpflege` darf die fünf Operationen liefern, `abschnitt` nicht; ein `abschnitt`-Plan mit `thema_teilen` wird einzeln abgelehnt und im Journal vermerkt (Test); die Bemerkung in TASK-124 „strukturelle Operationen werden als unbekannt abgelehnt“ wird dafür gezielt angepasst – der zugehörige Test wird nur an dieser Stelle geändert
- [x] Rücknehmbarkeit (TASK-130): Ein Lauf aus `thema_teilen` und `themen_zusammenfuehren` lässt sich vollständig zurücknehmen; der Baum ist danach byte-gleich dem Stand davor, auch bei nach `_archiv/` verschobenen Dateien (Test); Idempotenz: eine bereits wirksame Operation ändert nichts und steht als `schon_wirksam` im Journal
- [x] Grenzen: Operationen und Zeichen je Lauf wie bisher (`Grenzen`), **keine** Grenze für neue Themen oder Unterthemen (PO 2026-12-19); Mensch gewinnt (TASK-131) gilt für alle fünf Operationen (Test mit gesperrtem und handgeänderten Ziel)
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün  _(ci/local grün 2026-12-20: 2233 passed, 13 skipped)_

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`; Welle 4).
- 2026-12-19: Im Code vorhanden: Betriebsart im Schreiber und `bereich_vorschlagen` (TASK-121), Hinweisdatei/Vorschlagsordner `_eingang/`, Grenzen je Lauf. Überschneidungen: Entdoppeln von Vorschlägen für `MEMORY.md` (TASK-147 F-03), Mensch-Regeln (TASK-131) – nicht doppelt umsetzen.
- 2026-12-19: Akzeptanzkriterien Welle 4 ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`).

## Umsetzung und Nachweis
- Test zuerst: `tests/test_operationen_teil2.py` rot (Sammelfehler, `jarvis.gk.pflegehinweise` fehlte); danach 70 Tests grün.
- Geändert: `gedaechtnis_schreiber.py` (fünf Operationen, all-or-nothing, probe als Vorschlag), neu `gk/pflegehinweise.py`, `themenpflege.py`, `planer.py`, `arbeiter.py`, `__main__.py` (Betriebsart).
- Bestandstests nur an der TASK-124-Stelle angepasst (`tests/test_themenpflege.py`, 2 Tests).
- Regression schnell: 2138 passed, 13 skipped; ruff grün in meinen Dateien.
- Annahmen: Teilgruppe = größte Statistik-Gruppe mit Teilmenge der Tags; 180 Tage über `aktualisiert`; `fest: true` als Kopffeld; `ersetzt_durch_text` braucht Quelle (Themenpflege hat keine).
