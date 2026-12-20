---
id: TASK-154
type: TASK
title: "Stufe 1a: Härtung Tags.md und Register: Einschleusung über Thema/Synonyme, Symlinks, Rotation, Bereinigung (SEC-F-41..45, N-03, F-04, F-05)"
level: C
parent: EPIC-181
depends_on: []
sprint: null
release: "0.1.0"
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Befunde 2026-12-20 (Kritiker, Security-Audit)"
  summary: "docs/reviews/SECURITY-2026-12-20-task-140-141-143.md SEC-F-41..45; docs/reviews/REVIEW-2026-12-20-task-140-141-143.md F-04, F-05, N-03"
history:
  - { ts: 2026-12-20T05:00:00Z, by: R4, event: created, to: backlog, note: "aus den Berichten vom 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Stufe 1a: Härtung Tags.md und Register: Einschleusung über Thema/Synonyme, Symlinks, Rotation, Bereinigung (SEC-F-41..45, N-03, F-04, F-05)
- **Quelle:** docs/reviews/SECURITY-2026-12-20-task-140-141-143.md SEC-F-41..45; docs/reviews/REVIEW-2026-12-20-task-140-141-143.md F-04, F-05, N-03
- **Abgrenzung:** nur Härtung bestehender Funktion, kein neues Nutzerverhalten.

## Akzeptanzkriterien
- [ ] Zeilen, Überschriften und Links lassen sich über Thema, Synonyme und Bereiche nicht mehr in `Tags.md` einschleusen (SEC-F-43); Synonyme führen nicht auf ungeprüfte Registernamen (N-03)
- [ ] Ist `sperre` ein Symlink, meldet der Schreiber „belegt“ statt OSError; ist `memory/` ein Symlink, kopiert der Erststand dessen Ziel nicht mit (SEC-F-44)
- [ ] Die Sicherungsrotation löscht nur eigene Ordner im Ziel (SEC-F-45)
- [ ] Anweisungsartige Tag-Namen und Umschreibungen am Auffälligkeitsfilter (Belegsätze A7 im Bericht) sowie nackte IP-Adressen werden erkannt (SEC-F-41, SEC-F-42)
- [ ] `TagRegister.schreibe_uebersicht` ist entfernt oder ruft den Schreiber-Weg (F-04); `test_tags_md_schreiben_nimmt_die_schreibsperre` ruft `schreibe_tags_uebersicht` auf (F-05)
- [ ] `ci/local` grün; Security-Auditor gibt frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt (Entwurf der Kriterien, Freigabe durch den PO steht aus).
