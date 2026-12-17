---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-023
type: TASK
title: "Dialogsteuerung: Zustandsautomat, Unterbrechen, Zwischenmeldung"
parent: STORY-005
depends_on: [TASK-018, TASK-020, TASK-021, TASK-022]
sprint: null
release: null
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: implementation
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Kern-Ablauf zuhören → erkennen → arbeiten → sprechen"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-004, SWR-VOICE-006, SWR-VOICE-007, SWR-CORE-001]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-013]
  adr: [ARCH-009]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis, e2e, integration, review, unit]
  tests: []

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: medium
  safety_relevant: false
  security_relevant: false
  compatibility: ""
  affected_tickets: []

# ── Gate-Ergebnisse ────────────────────────────────────────────
gates:
  G1: null
  G2: null
  G3: null
  G4: null
  G5: null
  G6: null
  G7: null
  G8: null
  G9: null

# ── Verknüpfungen ──────────────────────────────────────────────
links:
  branch: null
  merge_request: null
  handover: null
  decisions: []
  origin: null

# ── Verlauf (nur anhängen, nie ändern) ─────────────────────────
history:
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
---

## Beschreibung
- **Ziel:** Der Ablauf des Dialogs nach architecture.md §4, unterbrechbar durch Sprechen.
- **Technischer Inhalt:**
  - asyncio-Zustandsautomat: startet, zuhören, erkennen, arbeiten, sprechen, mute; Ereignisse an IPC.
  - Unterbrechen: VAD während der Ausgabe stoppt die Ausgabe; laufende Anfrage wird erst bei nicht leerem Text abgebrochen.
  - Zwischenmeldung „Ich denke …“ nach 3 s nur in der Anzeige.
  - Nachfragen statt raten (Prompt-Regel, mit TASK-025 abgestimmt).
  - SWR-VOICE-006: Zielwert nach SPIKE-014 durch den PO; bis dahin wird die Kette instrumentiert (Zeitstempel im Protokoll).

## Akzeptanzkriterien
- [ ] SWR-VOICE-004: Beginnt in einer Aufnahme während der Ausgabe Sprache des Users, stoppt die Ausgabe ≤ 0,5 s nach Sprachbeginn (Echo-Test-Aufnahmen, 10 Läufe).
- [ ] SWR-VOICE-006: Satzende bis erste hörbare Silbe im Median < 2 s, P90 < 2,5 s über 20 einfache Anfragen (Messung mit echtem Modell, Kostenprotokoll). Vorläufiger Zielwert (Risiko R-01); der PO legt ihn nach der Messung im Durchstich endgültig fest.
- [ ] SWR-VOICE-007: Mit Fake-Modell (Verzögerung 5 s) erscheint zwischen 3,0 und 3,5 s nach Satzende die Meldung in der Anzeige; es erfolgt keine Sprachausgabe; mit der Antwort verschwindet die Meldung.
- [ ] SWR-CORE-001: Bei 10 mehrdeutigen Testanfragen (Testsatz) stellt Jarvis in ≥ 8 Fällen eine Rückfrage (Messung mit echtem Modell); Systemprompt enthält die Regel (Review).

## Auswirkungsanalyse
Teil von STORY-005 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
