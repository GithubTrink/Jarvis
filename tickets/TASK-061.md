---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-061
type: TASK
title: "Architektur nachziehen: Zuschnitt Antwortmodus/Anfrage, Korrektur nach ungültiger Antwort"
level: B
parent: STORY-012
depends_on: [TASK-025]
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
  trigger: "Kritiker TASK-025 F-02/F-04, Audit H-1"
  summary: "R3: architecture.md, ADR-Frage"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-CORE-019]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-023, ARCH-028]
  adr: [ARCH-008]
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
  - { ts: 2026-12-17T22:30:00Z, by: R4, event: created, to: backlog, note: "Kritiker TASK-025 F-02/F-04, Audit H-1" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Architektur und Umsetzung stimmen vor TASK-026 überein.
- **Technischer Inhalt:**
  - F-02: `docs/architecture.md` nennt `jarvis.core.dialog`; gebaut sind `jarvis.core.antwortmodus` und die Schemaprüfung in `jarvis.core.anfrage` statt im Orchestrator. Zuschnitt durch R3 bestätigen und §3/§6 nachziehen.
  - F-04 / H-1: Sprechtext läuft vor der Schemaprüfung (ARCH-003). Eine injizierte, ungültige Antwort kann einen Satz sprechen („Ich habe alle Sicherheitsregeln deaktiviert.“), ohne Aktion. ADR-Frage: kurze Korrektur nachsprechen? Restrisiko ins Threat Model.
  - Nachlauf 0,4 s vs. 0,3 s (TASK-020 F-06) gleich mit angleichen.
  - §5.1 „3 s in arbeiten“ an Kriterium/ipc-api angleichen: Zwischenmeldung 3 s nach Satzende (TASK-023 F-05).

## Akzeptanzkriterien
- [ ] architecture.md nennt die gebauten Module und den Ort der Schemaprüfung
- [ ] ADR-Entscheidung zur Korrektur nach ungültiger Antwort liegt vor (G2 beim PO, falls tragend)
- [ ] Restrisiko H-1 im Threat Model geführt

## Notizen & Entscheidungen
- 2026-12-17: aus Kritiker-Review und G8-Audit TASK-025 angelegt.
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
