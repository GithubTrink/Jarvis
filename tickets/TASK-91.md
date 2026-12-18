---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-91
type: TASK
title: "Anzeige: Formelsatz, Schließen-Kreuz, Fenster verschiebbar, Hinweis auf Anzeige nur einmal"
level: A
parent: STORY-008
depends_on: [TASK-90]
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
  trigger: "PO 2026-12-18: Formeln rendern, Kreuz, verschiebbar, Hinweis nicht immer"
  summary: "Anzeige: Formelsatz, Schließen-Kreuz, Fenster verschiebbar, Hinweis auf Anzeige nur einmal"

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

## Beschreibung
- **Ziel:** Formeln ($$…$$) in der Langfassung als Bild setzen (matplotlib-Mathtext, neue Abhängigkeit auf PO-Wunsch), Kreuz zum Schließen am Inhaltsfenster, Fenster mit der Maus verschieben, den gesprochenen Hinweis auf die Anzeige nur beim ersten Mal sprechen.

## Akzeptanzkriterien
- [x] Formel als Bild, bei Fehler der Formeltext
- [x] Kreuz und Esc schließen die Langfassung
- [x] Kernfenster und Inhaltsfenster lassen sich ziehen
- [x] Hinweis „Mehr dazu steht in der Anzeige“ nur einmal je Lauf

## Notizen & Entscheidungen
