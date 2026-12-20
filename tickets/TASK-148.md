---
id: TASK-148
type: TASK
title: "Stufe 1a: CSV-Ausgabe über das csv-Modul entschärfen (F-19, F-20, SEC-F-30..32 des CSV-Nachtests)"
level: B
parent: EPIC-110
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-19, F-20; docs/reviews/SECURITY-2026-12-20-haertung.md (Nachprüfung 3: Trennzeichenwechsel, T"
history:
  - { ts: 2026-12-20T02:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** Stufe 1a: CSV-Ausgabe über das csv-Modul entschärfen (F-19, F-20, SEC-F-30..32 des CSV-Nachtests)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-haertung-144-145-146.md F-19, F-20; docs/reviews/SECURITY-2026-12-20-haertung.md (Nachprüfung 3: Trennzeichenwechsel, Tabulator, leeres Zitat); DEC-009
- Hinweis: Hat Vorrang; `csv` steht seit DEC-009 auf der Positivliste, das Restrisiko hat der PO angenommen.
- Abgrenzung: nur `entschaerfe_csv` in `core/ausgabe.py`; keine neuen Formate.

## Akzeptanzkriterien
- [ ] `entschaerfe_csv` zerlegt die Zellen mit dem csv-Modul (ohne Handparser) und setzt `'` vor jedes Formelzeichen `= + - @` (auch nach Leerraum, BOM, NBSP, Tabulator, leerem Zitat)
- [ ] Die Ausgabe ist für jedes Trennzeichen `, ; Tab |` mit und ohne `skipinitialspace` geprüft: keine Zelle beginnt mit einem Formelzeichen (Test mit Fuzz-Korpus, mindestens die Belege F-19, F-20, SEC-F-30..32)
- [ ] Normale Zellen bleiben byte-gleich; Tests aus TASK-144 bleiben grün
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).
