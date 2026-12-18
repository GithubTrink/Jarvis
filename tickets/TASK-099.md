---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-099
type: TASK
title: "Keine Eskalation auf dasselbe Modell (Start mit --modell sonnet)"
level: A
parent: STORY-008
depends_on: [TASK-097]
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
  trigger: "Log 2026-12-18: Sonnet eskalierte auf ebene_2 = Sonnet, 3 s doppelt"
  summary: "Keine Eskalation auf dasselbe Modell (Start mit --modell sonnet)"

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
# TASK-099

## Beschreibung
- `Orchestrator._ziel` eskaliert nicht, wenn die Zielebene dasselbe Modell hat wie die aktuelle (Fund aus dem Latenzvergleich).

## Akzeptanzkriterien
- [x] Marke auf eine Ebene mit gleicher Modell-ID führt zu genau einem Aufruf (Test)
