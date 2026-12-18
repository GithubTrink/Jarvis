---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-101
type: TASK
title: "Datenverzeichnis ~/.jarvis statt ~/.local/share/jarvis"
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
  trigger: "PO 2026-12-18: Daten gebündelt unter ~/.jarvis"
  summary: "Datenverzeichnis ~/.jarvis"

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
# TASK-101

## Beschreibung
- Neues Modul `jarvis/pfade.py`: Datenwurzel `~/.jarvis` (überschreibbar mit `JARVIS_HOME`); Modelle, Gedächtnis (`memory/`, `verlauf/`) und Debug-Audio liegen darunter. Schlüssel/Konfiguration bleiben unter `~/.config/jarvis`.
- Testleitplanke schützt `~/.jarvis` und den früheren Ort. Die Dokumente nennen den neuen Ort.
- Umzug vorhandener Daten: `mv ~/.local/share/jarvis ~/.jarvis` (macht der PO; bei Auto-Modus gesperrt).

## Akzeptanzkriterien
- [x] Alle Pfade (Piper, Silero, Parakeet, Debug-Audio, Gedächtnis) folgen `jarvis_home()` (Tests)
- [x] Tests berühren nie das echte `~/.jarvis` (Wächter)
