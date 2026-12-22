---
id: TASK-187
type: TASK
title: "IPC: Socket-Verzeichnis prüfen (Rechte, Symlink) und Betriebsprüfung härten (SEC-F-96, F-08)"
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
- **Ziel:** `ipc/server.py` (ca. Z. 93) übernimmt ein vorhandenes Socket-Verzeichnis ungeprüft: Rechte 0755 bleiben stehen, ein Symlink wird verfolgt. `ipc/betriebspruefung.py` nutzt `os.stat` ohne `S_ISSOCK`-Prüfung und meldet bei einem Symlink „OK“; sie erfasst nur Prozesse mit `-m jarvis…` (ca. Z. 55), keine anderen Kindprozesse.
- **Quelle:** docs/reviews/REVIEW-2026-12-22-task-171-173-174.md, docs/reviews/SECURITY-2026-12-22-task-171-173.md
- **Abgrenzung:** nur die genannten Funde; keine neue Funktion.

## Akzeptanzkriterien
- [ ] Test zuerst: vorhandenes Verzeichnis mit falschen Rechten oder als Symlink wird abgewiesen bzw. korrigiert (Entscheidung im Ticket), die Betriebsprüfung meldet es als Fehler; gegen den alten Stand rot
- [ ] Betriebsprüfung prüft `S_ISSOCK` und `lstat`; Kindprozesse des Jarvis-Prozesses sind in der Portprüfung erfasst
- [ ] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-22: angelegt, Eltern EPIC-181.
