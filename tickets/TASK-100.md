---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-100
type: TASK
title: "Zeittests getrennt ohne Abdeckungsmessung ausführen (Marker zeit)"
level: A
parent: STORY-008
depends_on: [TASK-098]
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
  trigger: "CI: Zeittests flackern unter Abdeckungsmessung und Last"
  summary: "Zeittests getrennt ohne Abdeckungsmessung ausführen (Marker zeit)"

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
# TASK-100

## Beschreibung
- Marker `zeit` für 12 Tests mit Zeitgrenze; `ci/local --voll` führt sie getrennt ohne `--cov` aus. Schwellen unverändert. Der schnelle Lauf (Commit-Hook) bleibt ein einziger Lauf.

## Akzeptanzkriterien
- [x] `pytest -m zeit` läuft für sich grün; der Abdeckungslauf schließt sie aus
- 2026-12-19 PO: Zeittests (Marker zeit) laufen nicht mehr im schnellen Lauf des Commit-Hooks (Rechnerlast machte sie flatterhaft); sie laufen weiter in `ci/local --voll` und in der GitHub-CI. Schwellwerte unverändert.
