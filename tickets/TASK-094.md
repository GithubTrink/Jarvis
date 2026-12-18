---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-094
type: TASK
title: "Befehle „Jarvis stopp“ und „Jarvis weiter“ trotz Hörfehlern am Rufnamen erkennen"
level: A
parent: STORY-008
depends_on: [TASK-093]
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
  trigger: "PO 2026-12-18: stopp/weiter müssen funktionieren; Log zeigt Davis Stop, Javis Stopp"
  summary: "Befehle „Jarvis stopp“ und „Jarvis weiter“ trotz Hörfehlern am Rufnamen erkennen"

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
# TASK-094 – Stopp/Weiter bei Hörfehlern

## Beschreibung
- Befehle waren im Kern vorhanden, wurden aber nicht ausgelöst: die Erkennung lieferte „Davis Stop“, „Javis Stopp.“.
- `core/text.kanonisch` glättet zweiteilige Äußerungen aus ähnlichem Rufnamen (Ähnlichkeit ≥ 0,7) und stopp/stop/weiter/mute; gilt für Befehle und „Jarvis weiter“ im Mute.
- Grenze: stärkere Fehler („Salut Stock“) bleiben Nicht-Befehle.

## Akzeptanzkriterien
- [x] „Davis Stop“, „Javis Stopp“, „Jarvis, stop!“, „Charvis weiter“ werden erkannt
- [x] „Stopp“ allein, „Haus stopp“ bleiben kein Befehl
- [x] „Javis weiter“ beendet den Mute
