---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-102
type: TASK
title: "Gedächtnis: „Merk dir …“, Profil schreiben, Aufräumen beim Beenden"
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
  trigger: "PO 2026-12-18: Nutzerdaten werden noch nicht gespeichert"
  summary: "Nutzerdaten sofort speichern"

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
# TASK-102

## Beschreibung
- „Merk dir …“ schreibt sofort ins Profil `memory/users/stefan.md` (Journal, kein Modellaufruf).
- Übernahmen aus dem Aufräumen gehen ins Profil statt in `MEMORY.md` (das bleibt von Hand gepflegt).
- Beim Beenden wird der offene Dialog aufgeräumt (höchstens 20 s), damit ohne 10 min Pause nichts verloren geht.

## Akzeptanzkriterien
- [x] „Merk dir, dass …“ legt das Profil an, ohne Modellaufruf (Test)
- [x] Aufräumen ohne Pause erzwingbar (Test)
- 2026-12-18 ergänzt (PO: Jarvis soll Memory, Profil und Verlauf ändern können): „Vergiss …“ entfernt Merkpunkte aus Profil und MEMORY.md, „Lösche den Verlauf von heute/gestern“ löscht die Tageszusammenfassung; alles protokolliert im Journal. Freie Bearbeitung durch das Modell (Werkzeug mit Rechteprüfung) folgt mit TASK-030.
