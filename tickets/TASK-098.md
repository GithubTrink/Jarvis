---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-098
type: TASK
title: "CI-Pipeline: Qt-Systembibliotheken installieren (libEGL fehlte, alle Läufe seit TASK-032 rot)"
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
  trigger: "PO 2026-12-18: GitHub meldet ständig Fehler; Log: ImportError libEGL.so.1 in 5 Anzeige-Testmodulen"
  summary: "CI-Pipeline: Qt-Systembibliotheken installieren (libEGL fehlte, alle Läufe seit TASK-032 rot)"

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
# TASK-098 – CI grün

## Beschreibung
- Ursache (Log von Lauf 50347119149): `ImportError: libEGL.so.1` beim Import von PySide6 in test_anzeige_*; die Läufe sind seit TASK-032 (erste Anzeige) rot.
- Schritt „Qt-Systembibliotheken“ im Workflow (apt: libegl1, libgl1, libxkbcommon0, libfontconfig1, libdbus-1-3).
- Zusatzfund: zwei Quantisierungstests brauchen das optionale Paket `onnx` (Extra „einrichtung“) und überspringen jetzt ohne.
- Beobachtung (kein Fehler in der CI):  Zeittests unter Abdeckungsmessung (absaetze_2000, listenfortsetzung, viele-kleiner-als) – lokal mit `CI=1 ci/local` rot.

## Akzeptanzkriterien
- [x] GitHub-Lauf CI ist grün (Lauf nach c626823: success, inkl. pip-audit)
