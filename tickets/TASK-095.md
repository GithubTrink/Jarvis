---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-095
type: TASK
title: "„Jarvis stopp“ versetzt in Idle bis „Jarvis weiter“"
level: A
parent: STORY-008
depends_on: [TASK-094]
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
  reason: new_feature
  trigger: "PO 2026-12-18: nach stopp erst wieder reagieren, wenn Jarvis weiter erkannt wird; Anzeige Idle"
  summary: "„Jarvis stopp“ versetzt in Idle bis „Jarvis weiter“"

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
  tests: [tests/test_orchestrator.py]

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
  - { ts: 2026-12-18T17:00:00Z, by: PO, event: created, to: implementation, note: "PO-Wunsch Layout Kernfenster" }
---
# TASK-095 – Stopp = Idle

## Beschreibung
- „Jarvis stopp“ bricht Ausgabe und Anfrage ab und versetzt Jarvis in den Ruhezustand (intern wie Mute); er reagiert erst wieder nach „Jarvis weiter“.
- IPC-Zustand `idle` (Anzeige: „Idle – sag „Jarvis weiter““, Symbol gedimmt); `mute` bleibt getrennt (rot).

## Akzeptanzkriterien
- [x] Nach „Jarvis stopp“ meldet der Dialog `idle`, weitere Äußerungen gehen nur an den Weiter-Erkenner
- [x] „Jarvis weiter“ führt zurück nach `zuhoeren`
