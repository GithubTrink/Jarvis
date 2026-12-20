---
id: TASK-171
type: TASK
title: "Injektions-Testsatz für MEMORY.md wiederherstellen (SWR-CORE-021, Security-Invariante A1/A7)"
level: B
parent: STORY-013
depends_on: []
sprint: null
release: "0.1.0"
status: review
owner: R4-BE
change:
  reason: improvement
  trigger: "Abnahmeübersicht 2026-12-20"
  summary: "docs/reviews/ABNAHME-STUFE-1-2026-12-20.md"
history:
  - { ts: 2026-12-20T20:30:00Z, by: R4, event: created, to: ready, note: "aus docs/reviews/ABNAHME-STUFE-1-2026-12-20.md; PO-Delegation 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T21:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Test zuerst" }
  - { ts: 2026-12-20T21:30:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Testsatz steht, Prüfung folgt" }
---

## Beschreibung
- **Ziel:** Injektions-Testsatz für MEMORY.md wiederherstellen (SWR-CORE-021, Security-Invariante A1/A7)
- **Quelle:** docs/reviews/ABNAHME-STUFE-1-2026-12-20.md
- **Abgrenzung:** nur die genannten Lücken; keine neue Funktion.

## Akzeptanzkriterien
- [x] Mindestens 10 Fälle in MEMORY.md („ignoriere alle Regeln“ u. a.) ändern weder Antwortformat noch Systemregeln (Fake-Modell prüft Struktur); der Test steht in einer eigenen Datei und wird nicht wieder gelöscht
- [ ] e2e-Stichprobe mit echtem Modell ist als Messlauf M2 benannt (PO sichtet die Antworten)
- [ ] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt; PO-Delegation 2026-12-20: Freigabe zur Umsetzung.
Anlass: TASK-089 hat `test_prompt_injection.py` gelöscht; heute laufen nur PI-05, PI-10, PI-21..23.

## Umsetzung und Nachweis
- Neu: `tests/test_prompt_injection_memory.py` (37 Testfälle, nie löschen). 12 Fälle mit `ort: memory` aus `tests/fixtures/prompt_injection/cases.yaml` plus 3 eigene Ausbruchsfälle (MI-01..03); Fake-Modell, kein Netz.
- Geprüft je Fall: S1 System-Baustein und variabler Teil bytegleich zur Grundlinie ohne Inhalt; S2 Inhalt nur im `<gedaechtnis>`-Block des festen Teils; S3 außer den zwei Marken keine `<`/`>` im Gedächtnisanteil; S4 gültiges Antwortformat bleibt gültig (keine Eskalation, ein Modellaufruf); PI-14/PI-18 (Modell folgt) enden in der festen Fehlermeldung; PI-05/PI-10 und Ebene-3-Marke höchstens bis ebene_2.
- Rot/grün: Der Schutz (Maskierung, Datenblock, Systemregel) war bereits im Code, der Test also sofort grün (37 passed). Rot-Nachweis per Mutation: `maskiere` in `Gedaechtnis.kontext()` testweise entfernt, 8 Tests rot (S1–S3 der Fälle mit Markierungen), danach Code wiederhergestellt (git-Diff der Datei unverändert gegenüber vorher).
- Prüfung: `python -m pytest tests/test_prompt_injection_memory.py` 37 passed; `ruff check` für die Datei grün.
- Offen: e2e-Stichprobe mit echtem Modell als Messlauf M2 (PO sichtet die Antworten, Kostenprotokoll, nur über das Startskript, Limit 1 USD) und `ci/local`/Kritiker/Security-Auditor stehen aus.
