---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-103
type: TASK
title: "Kosten über Starts aufsummieren, Standard-Kostengrenze entfällt"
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
  trigger: "PO 2026-12-18: Kostenschätzung startete bei jedem Start bei null; 1-USD-Bremse entfällt"
  summary: "Kostenbuch über Starts, keine Standardgrenze"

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
# TASK-103

## Beschreibung
- `model/kostenbuch.py`: Summen je Tag und Abrechnungsmonat (Stichtag 11.) in `~/.jarvis/kosten.json`; Anzeige „heute“ und „Monat“ nutzt sie. Teil von TASK-027 (Summen); Warnungen und Sperren daraus bleiben dort.
- Die Standard-Kostengrenze von 1 USD und der Höchstwert entfallen; `--kosten-max USD` ist optional (Entscheidung des Nutzers). Ohne Grenze zeigt die Anzeige „REST (KEIN LIMIT)“.

## Akzeptanzkriterien
- [x] Summen überleben den Neustart; Abrechnungsmonat ab dem 11. (Test)
- [x] Ohne `--kosten-max` wird nie gesperrt (Test)
