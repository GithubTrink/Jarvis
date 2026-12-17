---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-042
type: TASK
title: "Antwortvorgabe: keine Aktion ohne Werkzeugergebnis bestätigen, keine geratenen Zeitangaben"
parent: STORY-009
depends_on: [TASK-018]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: implementation
owner: R4
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: befund
  trigger: "SPIKE-041 Messlauf: s14 und s09"
  summary: "Modell behauptet ausgeführte Aktionen und rät Uhrzeiten"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
  adr: [ARCH-008, ARCH-009]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: CORE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [unit]
  tests: []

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
  - { ts: 2026-12-16T21:12:11Z, by: R4, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
---

## Beschreibung
- **Ziel:** Jarvis bestätigt nur, was wirklich ausgeführt wurde, und rät keine Zeit- oder Datumsangaben.
- **Ausgangslage (SPIKE-041, echter Haiku-Lauf):** s14 „Ich möchte morgen früh um sieben Uhr … erinnert werden“ → „Erinnerung für morgen, 7 Uhr, gesetzt.“ – es gab kein Werkzeug, nichts wurde gesetzt. s09 „Wie spät ist es in Tokio, wenn es bei uns halb neun ist?“ → „8:30 Uhr“ (richtig: 4:30 Uhr am Folgetag).
- **Technischer Inhalt:** Regel in der Antwortvorgabe (Modell-Gateway, TASK-018): Aktionen nur nach erfolgreichem Werkzeugergebnis bestätigen, sonst sagen, dass es das (noch) nicht kann; aktuelle Ortszeit und Datum im Kontext mitgeben; Rechen- und Zeitfragen ohne Werkzeug mit Vorbehalt beantworten.
- **Abgrenzung:** Erinnerungsfunktion selbst gehört nicht dazu.

## Akzeptanzkriterien
- [ ] Mit Fake-Modell: Der Orchestrator gibt eine Bestätigung einer Aktion ohne zugehöriges Werkzeugergebnis nicht unverändert aus (Test)
- [ ] Die Antwortvorgabe enthält die Regel „nur ausgeführte Aktionen bestätigen“ und Datum/Uhrzeit im Kontext (Test auf den erzeugten Prompt)

## Auswirkungsanalyse
Folgeticket aus docs/spikes/SPIKE-041-bericht.md.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
