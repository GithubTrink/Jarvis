---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-107
type: TASK
title: "Arbeitsspur: Rechte-Rückruf an die Rechteprüfung (SIC-04, SIC-08) und Modul-Loader"
level: B
parent: STORY-108
depends_on: [TASK-106, TASK-105]
sprint: null
release: "0.2.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: backlog
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "DEC-004; Stufe 2"
  summary: "Arbeitsspur: Rechte-Rückruf an die Rechteprüfung (SIC-04, SIC-08) und Modul-Loader"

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
  - { ts: 2026-12-20T18:30:00Z, by: PO, event: moved, note: "umgehängt von STORY-008 (Stufe 1) nach STORY-108 (Stufe 2): Arbeitsspur gehört zu Stufe 2 (Zeit geschätzt)" }
---
# TASK-107

## Beschreibung
- Rechte-Rückruf der Laufzeit ruft Jarvis' Rechteprüfung; Regeln erlauben/fragen/verweigern aus `config/rechte/`; Verweigern gilt immer; Fragen per Stimme/Klick (TASK-105).
- Modul-Loader erzeugt aus `module.yaml` die MCP-Serverliste und Rechte-Regeln für die Laufzeit.

## Akzeptanzkriterien
- [ ] Unbekannte Aktion löst genau eine Frage aus; die Antwort wird als Regel gespeichert (Test mit Fake)
- [ ] Verweigerte Aktion wird nie ausgeführt (Test)

- 2026-12-20: **PO-Entscheidung:** nach STORY-108 (Stufe 2) umgehängt; blockiert die Abnahme von STORY-008 nicht mehr.
