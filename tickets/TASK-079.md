---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-079
type: TASK
title: "IPC-Server: Herunterfahren darf bei eingefrorener Anzeige nicht blockieren"
level: B
parent: STORY-008
depends_on: [TASK-032]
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
  reason: review_finding
  trigger: "Review und Security-Audit TASK-032 (docs/reviews/*2026-12-18-task-032*.md)"
  summary: "AnzeigeServer.stop() kann bei hängender Anzeige blockieren (F-05 aus TASK-032)"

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
  tests: []

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: medium
  safety_relevant: false
  security_relevant: false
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
  - { ts: 2026-12-18T15:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-032" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Bewertung der offenen Tickets durch PO 2026-12-18: jetzt sinnvoll, Ebene B" }
---

## Beschreibung
- **Ziel:** Herunterfahren des Kerns darf nie von einer eingefrorenen Anzeige abhängen.
- **Ausgangslage:** server.py (writer.close() plus wait_closed(), ca. Zeilen 173 und 387) kann blockieren, wenn der Client nicht liest; in einem Test mit verbundener Qt-Anzeige hing stop().
- **Inhalt:** abort() oder Frist beim Schließen; Test mit nicht lesendem Client.

## Akzeptanzkriterien
- [x] stop() kehrt mit nicht lesendem Client innerhalb einer Frist zurück (Test).
- [x] Kein Verlust bei normalem Herunterfahren (bestehende Tests grün).
- 2026-12-18 PO: ready – Bewertung der offenen Tickets durch PO 2026-12-18: jetzt sinnvoll, Ebene B
- 2026-12-19 erledigt: `stop()` bricht die Verbindung mit `transport.abort()` ab und wartet höchstens 2 s auf `wait_closed()`. Der Hänger aus dem Ticket ließ sich mit Python-Streams ohne Qt nicht nachstellen (stop() kehrt auch vorher sofort zurück); der Test sichert das Verhalten ab, die Härtung ist vorsorglich.
