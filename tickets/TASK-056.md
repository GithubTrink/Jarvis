---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-056
type: TASK
title: "Sprachausgabe: Fehlerpfad, Pegel-Ende, Stopp vor Start, Satzpause"
parent: STORY-012
depends_on: [TASK-022]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: ready
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Kritiker TASK-022 (docs/reviews/REVIEW-2026-12-17-task-022.md)"
  summary: "Kritiker F-02..F-05"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-CORE-019]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-023, ARCH-028]
  adr: [ARCH-008]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [unit]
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
  - { ts: 2026-12-17T20:30:00Z, by: R4, event: created, to: backlog, note: "Funde Kritiker TASK-022" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
---

## Beschreibung
- **Ziel:** Sprachausgabe (`src/jarvis/voice/tts.py`) robust bei Fehlern und sauber im Zusammenspiel mit Anzeige und Unterbrechen.
- **Technischer Inhalt:**
  - F-02: Wirft Synthese oder `senke.schreibe`, `leere()`/`ende()` trotzdem aufrufen (`try/finally`), Audiostrom schließen; Test für den Fehlerpfad.
  - F-03: Am Ende `bei_pegel(0)` melden, damit der Puls der Anzeige nicht stehen bleibt.
  - F-05: `stopp` vor Beginn von `sprich` nicht verlieren (Testfall mit ARCH-013/SWR-VOICE-004).
  - F-04: „Erster Satz ≤ 0,3 s“ messen; bei hörbaren Pausen zwischen Sätzen den nächsten Satz vorausschauend synthetisieren.
- **Abgrenzung:** Messung F-04 kann im Durchstich-/Latenzticket erfolgen.

## Akzeptanzkriterien
- [ ] Ausnahme in Synthese oder Senke: Senke wird beendet, Ausnahme kommt beim Aufrufer an (Test)
- [ ] Nach dem letzten Satz wird Pegel 0 gemeldet (Test)
- [ ] `stopp` vor `sprich` verhindert die Ausgabe (Test)
- [ ] Zeit bis zum ersten Audioblock für einen kurzen Satz gemessen und im Ticket notiert

## Notizen & Entscheidungen
- 2026-12-17: aus Kritiker-Review TASK-022 angelegt.
- 2026-12-17: Auflage Kritiker TASK-023 (R2-01): `dialog.py` fasst den Stopp alle 50 ms nach, solange `sprich` läuft. Nach der Korrektur in `tts.py` das Nachfassen entfernen oder ausdrücklich als zweite Sicherung behalten.
