---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-084
type: TASK
title: "Orchestrator streamt Sprechtext: Sätze ab dem ersten Satz sprechen (SWR-VOICE-006)"
level: B
parent: STORY-012
depends_on: [TASK-026]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Review TASK-026 (docs/reviews/*2026-12-18-task-026*.md)"
  summary: "Streaming im Orchestrator (R2-01 aus TASK-026)"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
  adr: []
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
  security_relevant: true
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
  - { ts: 2026-12-18T15:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus TASK-026" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Bewertung der offenen Tickets durch PO 2026-12-18: jetzt sinnvoll, Ebene B" }
---

## Beschreibung
- **Ziel:** Der Orchestrator gibt Sätze sofort über `bei_sprechtext` weiter, damit die Latenzvorgabe SWR-VOICE-006 (Median < 2 s) im Produktpfad erreicht wird.
- **Ausgangslage:** Der Orchestrator ruft `frage_geprueft` ohne `bei_sprechtext` auf und spricht erst nach der Schemaprüfung der ganzen Antwort (gemessen mit Streaming 1,98 s). `Antwortmodus.verarbeite` braucht `meta` für Modus, Kürzung und Schritte.
- **Inhalt:** `bei_sprechtext` in einen Generator/Satzpuffer umsetzen; Regel festlegen, wie `meta` nachträglich wirkt (Kürzung, Schritte); Eskalation nur über die Marke am Stromanfang (AUTO-002) bleibt.
- **Risiko:** berührt Antwortmodus und Dialog; ggf. Architekturentscheidung (ARCH-003).

## Akzeptanzkriterien
- [x] Der erste Satz wird gesprochen, bevor die Antwort vollständig ist (Test mit Fake-Modell und Strom).
- [x] Eskalation über die Marke weiterhin vor dem ersten gesprochenen Satz (Test).
- [x] Kürzung und Schritte funktionieren mit nachträglichem `meta` (Test).
- 2026-12-18 PO: ready – Bewertung der offenen Tickets durch PO 2026-12-18: jetzt sinnvoll, Ebene B
- 2026-12-18 erledigt: Orchestrator fragt im Thread, gibt den ersten vollständigen Satz sofort weiter; Rest folgt nach meta (ohne Doppelung); Tests test_orchestrator
