---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-096
type: TASK
title: "Anzeige: Inhaltsfenster in der Größe änderbar, kleinere Schrift, Formeln im Fließtext"
level: A
parent: STORY-008
depends_on: [TASK-095]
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
  trigger: "PO 2026-12-18: Größe änderbar, Schrift kleiner, $…$ erscheint roh"
  summary: "Anzeige: Inhaltsfenster in der Größe änderbar, kleinere Schrift, Formeln im Fließtext"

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
# TASK-096 – Inhaltsfenster

## Beschreibung
- Kanten und Ecken des Inhaltsfensters ziehen die Größe (`startSystemResize`), Mindestgröße 320 × 240; Lage und Größe werden nur beim Erscheinen gesetzt.
- Schrift und Abstände im Inhalt auf 80 %.
- `anzeige/mathe_inline.py`: `$…$` im Fließtext wird als Unicode gesetzt (Hoch-/Tiefstellung, Brüche, Wurzel, Symbole); Anzeigeformeln bleiben Bilder.

## Akzeptanzkriterien
- [x] Acht Größengriffe, Größe bleibt bei neuem Inhalt erhalten (Test)
- [x] Inline-Formeln ohne rohes `$` (Tests); Preise wie „5 $ und 6 $“ bleiben unverändert
