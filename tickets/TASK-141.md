---
id: TASK-141
type: TASK
title: "Stufe 1a: Härtung Gedächtnis-Schreiber und Sicherung: Rechte, Sperrfrist, Symlinks, Verweise, Erststand"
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
  summary: "Security SEC-F-02, 03, 05, 08, 10; Kritiker TASK-116/117 F-07..F-09"
history:
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus Kritiker- und Security-Review Welle 2" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Welle 4 / Härtung vom PO freigegeben ('ist so freigegeben')" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Test zuerst: tests/test_haertung_schreiber.py" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Umsetzung fertig; Regression 1978 passed, ruff sauber" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: review, to: in-arbeit, note: "Nachbesserung Review F-01/F-06, SEC-F-36/38; Test zuerst" }
  - { ts: 2026-12-20T00:00:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Nachbesserung fertig; Regression 2001 passed, ruff sauber" }
  - { ts: 2026-12-20T05:00:00Z, by: R4, event: status, from: review, to: done, note: "Kritiker (Nachtest) und Security-Audit bestanden; Folgetickets TASK-153, TASK-154 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Gedächtnis-Schreiber und Sicherung: Rechte, Sperrfrist, Symlinks, Verweise, Erststand
- **Quelle:** Security SEC-F-02, 03, 05, 08, 10; Kritiker TASK-116/117 F-07..F-09; Berichte unter `docs/reviews/` (2026-12-19)
- **Abgrenzung:** nur die genannten Funde.

## Akzeptanzkriterien
- [x] Datenwurzel 0700, Dateien unter `brain/.gk` 0600 (Test mit umask 022)
- [x] Dialogpfad nimmt die Schreibsperre mit Frist (ca. 2 s) und antwortet definiert; Sicherung hält die Sperre nicht während der Netzkopie
- [x] Sicherung folgt keinen Symlinks und kopiert `memory/`/`verlauf/` unter der Sperre
- [x] Markdown-Verweise `[x](y)` und gefälschte Faktanker in Fakten abgelehnt oder maskiert; Auffälligkeitsfilter um englische Muster erweitert
- [x] `Tags.md` wird über den Schreiber geschrieben (Sperre, Journal, Schwärzer); Erststand-Kopie wird nach Abbruch nachgeholt

## Notizen & Entscheidungen
- 2026-12-19: angelegt aus den Reviews zu Welle 2.

- 2026-12-20: Test zuerst: `tests/test_haertung_schreiber.py` (28 Fälle) lief rot (zuerst ImportError `SperreBelegt`, danach 22 failed / 6 passed). Nach der Umsetzung 28 passed; Gesamtlauf `-m "not langsam and not zeit"`: 1978 passed; `ruff check src tests` sauber.
- Umsetzung: `haerte_rechte` (Wurzel 0700, `.gk` Ordner 0700/Dateien 0600, bei Sperre und nach jedem Lauf); `schreibsperre(frist)` und `Schreiber.lauf(frist=)` werfen `SperreBelegt`; `Gedaechtnis.merke_status` -> "belegt", `vergiss` -> -2 (Frist `DIALOG_FRIST_S` = 2 s), Antworten im Orchestrator; Sicherung kopiert unter der Sperre lokal und danach ohne Sperre aufs Ziel, Symlinks werden übersprungen; `_text` lehnt `](` und gefälschte Anker ab, Auffälligkeitsfilter um englische Muster erweitert; `Lauf.schreibe_tags_uebersicht(register)` schreibt `Tags.md` über den Schreiber; Erststand über `.erststand.tmp` mit Umbenennen.
- Offen/Abgrenzung: `TagRegister.schreibe_uebersicht` (tags.py, TASK-140) bleibt unverändert und ist weiterhin ohne Aufrufer; Aufrufer (TASK-126) müssen `Lauf.schreibe_tags_uebersicht` nutzen. Die "Weiteren Funde (2. Prüfrunde)" sind nicht Teil der Kriterien und nicht umgesetzt.

- 2026-12-20 Nachbesserung (Review F-01, F-06; Security SEC-F-36, SEC-F-38 = F-01): Test zuerst rot: `test_verlauf_loeschen_bei_belegter_sperre_loescht_nichts` und der Orchestratortest hingen ohne Frist an der gehaltenen Sperre (Abbruch per Zeitlimit), 4 Anker-Fälle plus der Ende-zu-Ende-Test (gefälschter Anker, danach „allergisch gegen Penizillin“) schlugen fehl (5 failed). Umsetzung: `verlauf_loeschen` mit `frist=DIALOG_FRIST_S`, `SperreBelegt` -> `None` (nichts gelöscht); Orchestrator antwortet fest „Das Gedächtnis ist gerade belegt, ich habe nichts gelöscht …“ ohne Papierkorb-Zusage; `_FALSCHER_ANKER` lehnt jedes `^x-` im Modelltext ab („5 m^2“ bleibt erlaubt); Idempotenz in `_zeile_einfuegen` und `uebernehme` zeilengenau. Neue Tests in `tests/test_haertung_schreiber.py` (u. a. Orchestrator-Antworten „belegt“ für merke, vergiss, Verlauf löschen = F-06). Danach 35 passed in der Datei, Gesamtlauf 2001 passed, ruff sauber. Nicht angefasst: F-02..F-05, F-07, SEC-F-40..45.

## Weitere Funde (2. Prüfrunde)
- "Vergiss" bei gesperrtem Profil: Antwort im Orchestrator ungetestet.
- Telefonprüfung: Fehlalarm bei Datum/Uhrzeit ("Termin 2026-12-17 um 10.30").
- Anker ^g-<id> als Teilzeichenkette (-01 in -010) bei mehr als 100 Abschnitten am Tag; irreführender Eintrag quelle: rueckfall nach spätem Rückholen.
