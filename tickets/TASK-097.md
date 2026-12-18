---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-097
type: TASK
title: "Startmodell wählbar (--modell haiku|sonnet|opus) zum Latenzvergleich"
level: A
parent: STORY-008
depends_on: [TASK-096]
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
  trigger: "PO 2026-12-18: Sonnet oder Opus wählen, um die Latenz zu sehen"
  summary: "Startmodell wählbar (--modell haiku|sonnet|opus) zum Latenzvergleich"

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
# TASK-097 – Startmodell wählbar

## Beschreibung
- `python -m jarvis --modell haiku|sonnet|opus`: die gewählte Ebene der Konfiguration wird für diesen Lauf zur ersten (Standard bleibt Haiku). Kostengrenze je Lauf bleibt 1 USD.
- Latenz: im Log stehen die Messpunkte `satzende`, `erster_satz`, `sprechbeginn`, `antwort_fertig` (logs/).

## Akzeptanzkriterien
- [x] Option wählt die Modell-ID der ersten Ebene (Test), ohne Option bleibt Haiku
