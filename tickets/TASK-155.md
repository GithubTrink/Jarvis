---
id: TASK-155
type: TASK
title: "Stufe 1a: Härtung „Verlauf löschen“: Erststand-Randfall, Ordnerlinks, Suchindex, Kennungen, Sperrfrist (K-02..K-07, N-04, N-05, SEC-F-47/48)"
level: C
parent: EPIC-181
depends_on: [TASK-143]
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/REVIEW-2026-12-20-task-140-141-143.md K-02..K-07, N-04, N-05; docs/reviews/SECURITY-2026-12-20-task-140-141-143.md SEC-F-47, SEC-F-48"
history:
  - { ts: 2026-12-20T06:30:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung „Verlauf löschen“: Erststand-Randfall, Ordnerlinks, Suchindex, Kennungen, Sperrfrist (K-02..K-07, N-04, N-05, SEC-F-47/48)
- **Quelle:** docs/reviews/REVIEW-2026-12-20-task-140-141-143.md K-02..K-07, N-04, N-05; docs/reviews/SECURITY-2026-12-20-task-140-141-143.md SEC-F-47, SEC-F-48
- **Abgrenzung:** nur Härtung bestehender Funktion; Löschumfang bleibt wie DEC-010.

## Akzeptanzkriterien
- [ ] Im Randfall „Löschlauf ist der erste Lauf“ landet die gelöschte Zusammenfassung nicht dauerhaft im Erststand, oder die Antwort nennt das ehrlich (K-02, SEC-F-47)
- [ ] Ist `wortlaut/`, `.gk/papierkorb` oder `ergebnisse/` ein Ordnerlink, bleibt die Löschzusage ehrlich bzw. der Lauf wird abgelehnt (K-03, SEC-F-48, N-05)
- [ ] Nach dem Löschen gleicht der Suchindex sofort ab; Textreste in freien Seiten der `index.sqlite` werden entfernt (`secure_delete`/`optimize`) (K-04)
- [ ] Kennungen beginnen nach einem Neustart nicht wieder bei `-0001`, wenn der Papierkorb zurückgelegt wird (K-05)
- [ ] Tests für den Erststand (prüft tatsächlich etwas), die Sicherung (Wortlaut im Papierkorb) und den Ordnerlink (K-06)
- [ ] `_dialog_tage` und `_letzte` bleiben nach dem Aufräumen korrekt (K-07); der Löschbefehl wartet höchstens 2 s auf `_sperre` und antwortet sonst „belegt“; der Tag wird nur einmal bestimmt (N-04, N-05)
- [ ] `ci/local` grün; Kritiker und Security-Auditor geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).
