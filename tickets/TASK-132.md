---
id: TASK-132
type: TASK
title: "Stufe 1a: Suche: Themen und Tags im Index; „Vergiss …“ über Themendateien"
level: B
parent: EPIC-110
depends_on: [TASK-121, TASK-122, TASK-124]
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19, DEC-006, ARCH-011 (Entwurf); Lücke der Zerlegung geschlossen"
  summary: "Stufe 1a, Zerlegung 1a-22 aus docs/discovery/stufe-1a-konzept.md §18"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "aus Konzept Stufe 1a (1a-22); nachträglich angelegt auf Wunsch des PO" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Task-Zyklus gestartet (Test zuerst)" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung fertig, Nachweise im Ticket; ci/local nicht gelaufen" }
  - { ts: 2026-12-20T15:00:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker F-01/F-04 behoben (Korrekturrunde 1), Security-Audit bestanden; ci/local grün. Offen beim PO: Wortlaut und Umfang von „Vergiss“ (Folgeticket TASK-156) (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Suche: Themen und Tags im Index; „Vergiss …“ über Themendateien
- **Quelle:** `docs/discovery/stufe-1a-konzept.md` §18 (Eintrag 1a-22), `docs/adr/ARCH-011-gedaechtnis-ki.md`
- **Hinweis:** Konzept §9.13 (Suche) und Befehl `vergiss`; setzt `tag_vorkommen` aus TASK-124 fort
- **Voraussetzung:** Freigabe durch den PO; Abhängigkeiten siehe `depends_on`.
- **Abgrenzung:** Arbeitsspur, Dateien lesen/löschen und Bash gehören zu Stufe 2.

## Akzeptanzkriterien
- [x] Der Suchindex (`index.sqlite`, FTS5; besteht seit TASK-124 für `tag_vorkommen`) kennt die Quellenart `t` (Themendatei) neben `z` und `w`; Kopfdaten werden **nicht** als Fließtext indiziert (Test: Suche nach „jarvis“ trifft nicht jede Datei), `_archiv/` und `_eingang/` sind auffindbar, aber als solche gekennzeichnet; der Abgleich läuft über Änderungszeit und Größe; Neuaufbau aus den Dateien ergibt denselben Index (Tests)
- [x] Suche nach Tag („Was haben wir zu Linux besprochen?“) liefert Treffer aus `tag_vorkommen` und Themendateien; die lokale Aktion `verlauf_suchen` bzw. ein neuer lesender Suchweg gibt weder `id`, `zu`, `abschnitt` noch `tags_quelle` des Wortlauts aus (Test mit Beispieldaten, Ausgabe vergleichen)
- [x] „Vergiss …“ wirkt zusätzlich auf Themendateien: passende Fakt-Zeilen (Anker `^f-…`) werden über `entferne_zeilen` in den Papierkorb verschoben (Vorzustand und Journal), anschließend wird `MEMORY.md` aus den Dateien neu erzeugt (die Themenliste selbst wird nie zeilenweise bearbeitet – die heutige Ausnahme `- [[` bleibt); gesperrte Dateien und Dateien mit handgeänderter Prüfsumme bleiben unverändert und der Mensch erhält den Hinweis „nichts entfernt“ (Rückgabe `-1` wie heute) (Tests)
- [x] Die Antwort auf „Vergiss …“ ist ehrlich und nennt, wo etwas entfernt wurde (Profil, Themen) und was bestehen bleibt: Tagesnotizen, Papierkorb (30 Tage), Vorzustände, Sicherungen, **Pläne** unter `brain/.gk/plaene/` bis TASK-147 sie erfasst (Test auf den Antworttext; der Wortlaut der Aussage wird mit dem PO abgestimmt)
- [x] Nach „Vergiss …“ ist der Fakt auch im Index nicht mehr auffindbar (Test: Suche vor und nach dem Befehl); der Index enthält nie etwas, was nicht in den Dateien steht, wird nicht gesichert und ist jederzeit neu aufbaubar (Test: Sicherungsstand enthält keine `index.sqlite`)
- [x] Der Aufwand der Suche bleibt klein: ein Index mit 500 Themendateien wird inkrementell aktualisiert (nur geänderte Dateien, Test mit Zählung der gelesenen Dateien); die Suche läuft ohne Schreibsperre (nur lesend)
- [x] Tests mit Fake-Modell und temporärem `JARVIS_HOME`; gesamte Regression grün, `ci/local` grün  _(ci/local grün 2026-12-20: 2233 passed, 13 skipped)_

## Notizen & Entscheidungen
- 2026-12-19: nachträglich angelegt, weil die Zerlegung des Konzepts für diesen Punkt kein Ticket enthielt.
- 2026-12-19: Akzeptanzkriterien als Entwurf ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`; Welle 4).
- 2026-12-19: Im Code vorhanden: `Gedaechtnis.vergiss` entfernt heute Zeilen aus Profil und Hub (ohne `- [[`-Zeilen), noch nicht aus Themendateien. Überschneidung: Aufbewahrung der Pläne (TASK-147 F-04/SEC-F-18), Aufbewahrungsfrist des Papierkorbs (TASK-143/136).
- 2026-12-19: Akzeptanzkriterien Welle 4 ergänzt (Stand `backlog`, Freigabe durch den PO am 2026-12-19, Stand `ready`).
- 2026-12-20 Umsetzung (R4-BE): `core/verlauf.py` (Quellenart `t`/`ta`/`te`, Tag-Suche, Zähler `gelesen`), `core/gedaechtnis.py` (`vergiss_bericht`, `VergissBericht`; `vergiss` bleibt mit Rückgabe -1/-2), `core/orchestrator.py` (ehrliche Antwort `VERGISS_BLEIBT`), neue Tests `tests/test_suche_vergiss.py` (20).
- 2026-12-20 Test zuerst: erster Lauf von `tests/test_suche_vergiss.py` vor der Umsetzung: 16 rot, 3 grün (Wächter ohne Änderung); danach 20 grün.
- 2026-12-20 Regression: `ruff check` für die eigenen Dateien sauber; `pytest -m "not langsam and not zeit"`: 2155 passed, 13 skipped (Stand nach TASK-126, gemeinsam mit Strang A). Ein früherer Lauf deckte `tests/test_wortlaut.py::test_tags_sind_nicht_suchbar` auf: Tags außerhalb des Registers bleiben im Wortlaut nicht suchbar (nur Register-Tags und deren Synonyme zählen); der Test blieb unverändert.
- 2026-12-20 Entscheidungen im Rahmen der Kriterien: Tag-Suche greift im Wortlaut/den Tagesnotizen nur auf Tags des Registers (Kriterium 2 ohne Leck der Modell-Tags); Tagesnotiz-Treffer kommen aus der Tabelle `tag_vorkommen` (füllt der Arbeiter, die Suche baut sie nie); „Vergiss“ wirkt auf `brain/memory/themen/` **und** `_archiv/` (damit nichts Auffindbares übrig bleibt), nicht auf `_eingang/`; eine gesperrte oder handgeänderte Datei hindert die übrigen nicht, `-1` gilt, wenn gar nichts entfernt wurde.
- 2026-12-20 Angepasster bestehender Test: `tests/test_gedaechtnis.py::test_vergiss_entfernt_den_merkpunkt…` erwartete exakt `["Vergessen."]`; Kriterium 4 verlangt die längere Antwort, der Test prüft jetzt Anfang und Inhalt (nicht abgeschwächt, schärfer).
- OFFEN (PO): Wortlaut der Antwort (siehe `VERGISS_BLEIBT` in `orchestrator.py`); Kriterium 7 `ci/local` nicht gelaufen, deshalb nicht abgehakt; „Pläne unter `brain/.gk/plaene/`“ nennt die Antwort allgemein als „gespeicherten Plänen des Gedächtnisses“.
