---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-081
type: TASK
title: "Steuerblock-Zone Rest: Zeit ohne Zone, doppelte Versatzangabe"
level: C
parent: STORY-012
depends_on: [TASK-068]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: cancelled
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Review TASK-068 (docs/reviews/REVIEW-2026-12-18-task-068.md)"
  summary: "Niedrige Funde F-01/F-02 aus TASK-068"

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
  - { ts: 2026-12-18T15:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-068" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Zwei niedrige Randfälle der Zonenangabe in `_zone` (src/jarvis/core/prompt.py) schließen.
- **Inhalt:** F-01 Zeit ohne Zone ergibt „UTC:“ (heute nicht erreichbar) → Versatz weglassen oder „Zone unbekannt“. F-02 Doppelte Angabe bei festen Versätzen und Zahlen-Kürzeln („UTC+05:30, UTC+05:30“, „-03“) → Kürzel weglassen, wenn es mit UTC, + oder − beginnt.

## Akzeptanzkriterien
- [ ] Feste Versätze und Zahlen-Kürzel erscheinen nur einmal (Test).
- [ ] Zeit ohne Zone erzeugt keine irreführende „UTC“-Angabe (Test).
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
