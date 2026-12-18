---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-078
type: TASK
title: "Anzeige Statusleiste: Thema nicht abschneiden, Banner-Reihenfolge, 200-ms-Messung über Socket, Rest-Ringanzeige"
level: C
parent: STORY-008
depends_on: [TASK-032]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: cancelled
owner: R4-FE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Review und Security-Audit TASK-032 (docs/reviews/*2026-12-18-task-032*.md)"
  summary: "Restfunde Darstellung/Messung aus TASK-032 (F-03, F-04, F-06, F-08, F-09)"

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
  domain: FE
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
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Darstellungsmängel und fehlende Messung der Statusleiste beheben.
- **Inhalt:**
  - Bei voller Statusleiste (Schritte, offline, geschätzt) Thema auf 1920 px nicht abschneiden: Mindestbreite für das Zustandssegment, Test auf truncated (F-03).
  - 200-ms-Messung über den echten Socket mit KernThread (F-04).
  - Banner: Reihenfolge nach Spezifikation, offline-Banner nicht ohne Kernverbindung, MAX_BANNER verdrängt keine dauerhaften Fehlerbanner (F-08).
  - Rest-Ringanzeige, 48-px-Raster, Eckmarken, gestrichelter Mini-Ring bei getrennt klären (F-06; Kern-Ring, Panel, Debugzeile liegen in TASK-033/-034).
  - Platzhalter-Darstellung vereinheitlichen (F-09).

## Akzeptanzkriterien
- [ ] Thema bei voller Statusleiste vollständig oder bewusst elidiert, Test auf truncated.
- [ ] Messung Kern-Zustandswechsel → Anzeige über Socket ≤ 200 ms.
- [ ] Banner-Reihenfolge und Verdrängungsregel getestet.
- [ ] Entscheidung zu Rest-Ringanzeige/Raster/Eckmarken (Ticket oder Verwurf) dokumentiert.
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
