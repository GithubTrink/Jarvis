---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-090
type: TASK
title: "Anzeige: kleines Kernfenster mit Ring, Modus und Kosten; Inhalte in eigenen Fenstern"
level: A
parent: STORY-008
depends_on: [TASK-089]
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
  trigger: "PO 2026-12-18: Jarvis als Ring-Symbol, darunter Modus und Kosten im selben Fenster; Zusatzinhalte in eigenem Fenster"
  summary: "Vollbild-Anzeige durch kompaktes Fenster ersetzen"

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
- **Ziel:** Das Hauptfenster ist ein kleines Fenster (Ring-Symbol wie in `docs/ux-designs/final`), darunter Zustand, Modus und Kosten. Langfassung/Schritte und Zusatzfenster (Verlauf, Hilfe) öffnen sich bei Bedarf in eigenen Fenstern links davon.
- **Abgrenzung:** keine neuen Inhalte, keine Änderung am IPC.

## Akzeptanzkriterien
- [x] Hauptfenster rahmenlos, klein, am rechten oberen Bildschirmrand; deckt den Desktop nicht mehr ab.
- [x] Ring zeigt hört zu / arbeitet / spricht / Mute / getrennt.
- [x] Unter dem Ring: Zustandstext, Modus, Kosten (heute, Monat, Rest), Modell/offline, Banner.
- [x] Langfassung und Schrittansicht erscheinen in eigenem Fenster, nur wenn Inhalt da ist.

## Notizen & Entscheidungen
