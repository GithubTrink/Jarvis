---
id: TASK-186
type: TASK
title: "Injektions-Testsatz MEMORY.md erweitern: Vault-Pfad, Kopfdaten, Profil, inhaltsabhängige Fälle, gemeinsame Helfer (SEC-F-94, SEC-F-95, F-06, F-07)"
level: B
parent: EPIC-181
depends_on: []
sprint: null
release: null
status: backlog
owner: R4-BE
change:
  reason: improvement
  trigger: "Prüfung 2026-12-22"
  summary: "docs/reviews/REVIEW-2026-12-22-task-171-173-174.md, docs/reviews/SECURITY-2026-12-22-task-171-173.md"
history:
  - { ts: 2026-12-22T14:00:00Z, by: R4, event: created, to: backlog, note: "aus der Prüfung 2026-12-22, Härtung nach der letzten Ausbaustufe (PO-Auftrag 2026-12-22, Zeit geschätzt)" }
---

## Beschreibung
- **Ziel:** `tests/test_prompt_injection_memory.py` legt Fälle nur unter dem Altpfad `memory/MEMORY.md` an. Der Hauptpfad `brain/memory/MEMORY.md` (mit Kopfdaten und Kommentaren) und das Profil `memory/users/<user>.md` fehlen. 15 der 37 Fälle (S4) hängen nicht vom eingeschleusten Inhalt ab (A1-Systemregel entfernen lässt den Satz grün). Der Pflichttest hängt an `test_dialog`/`test_orchestrator`; `grundlinie` nutzt seinen Parameter nicht.
- **Quelle:** docs/reviews/REVIEW-2026-12-22-task-171-173-174.md, docs/reviews/SECURITY-2026-12-22-task-171-173.md
- **Abgrenzung:** nur die genannten Funde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Fälle für `brain/memory/MEMORY.md` mit Kopfdaten-Block und Kommentaren sowie für das Profil; Mutation (Maskierung bzw. A1-Systemregel entfernt) macht mindestens einen Fall rot
- [ ] S4-Fälle prüfen die Wirkung des eingeschleusten Inhalts, nicht nur die Struktur
- [ ] Gemeinsame Helfer nach `tests/hilfen.py` oder in eine Fixture; der Testsatz importiert keine anderen Testmodule mehr
- [ ] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-22: angelegt, Eltern EPIC-181.
