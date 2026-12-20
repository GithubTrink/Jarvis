---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-105
type: TASK
title: "Zweiter Kanal für kritische Aktionen (SIC-12): Bestätigung per Klick/Taste"
level: B
parent: STORY-108
depends_on: [SPIKE-104]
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
  trigger: "Bewertung 5.6, DEC-004"
  summary: "Zweiter Kanal für kritische Aktionen (SIC-12): Bestätigung per Klick/Taste"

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
# TASK-105

## Beschreibung
- Senden, Löschen, Bestellen, Shell/Programmstart brauchen eine Bestätigung auf der Anzeige (Klick/Taste), nicht per Stimme, solange jede Stimme als Creator gilt (SIC-09).
- Anzeige zeigt die Rückfrage mit Aktion und Ziel; IPC-Nachricht Frage/Antwort; Zeitlimit, dann gilt „nein“.
- Baut die Rückfrageschnittstelle, die die Rechteprüfung der Arbeitsspur (ARCH-050) nutzt; vorab mit Fake testbar.

## Akzeptanzkriterien
- [ ] Ohne Klick/Taste wird eine kritische Aktion nicht ausgeführt, auch bei gespeicherter Regel „immer erlauben“ (Test)
- [ ] Zeitüberschreitung ergibt „nein“ (Test)

- 2026-12-20: **PO-Entscheidung:** nach STORY-108 (Stufe 2) umgehängt; blockiert die Abnahme von STORY-008 nicht mehr.
