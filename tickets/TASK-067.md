---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-067
type: TASK
title: "Antwortvorgabe: lokale Aktionen von der Regel „nur nach Werkzeugergebnis bestätigen“ ausnehmen"
level: C
parent: EPIC-181
depends_on: [TASK-042]
sprint: null
release: "0.1.0"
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
  reason: review_finding
  trigger: "Review TASK-042 (docs/reviews/REVIEW-2026-12-17-task-042.md)"
  summary: "Antwortvorgabe: lokale Aktionen von der Regel „nur nach Werkzeugergebnis bestätigen“ ausnehmen"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-CORE-001]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-023]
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
  - { ts: 2026-12-17T23:50:00Z, by: R4, event: created, to: backlog, note: "Fund Review TASK-042" }
  - { ts: 2026-12-18T09:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: Backlog-Tickets freigegeben" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: backlog, note: "Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Die Regel aus TASK-042 darf lokale Aktionen (`lokale_aktion`, z. B. verlauf_zeigen/suchen) nicht verbieten.
- **Ausgangslage:** Das System führt sie erst nach der Antwort aus; das Modell erhält nie ein Ergebnis und könnte „das kann ich noch nicht“ sagen, obwohl es die Aktion setzt (Review F-02).
- **Technischer Inhalt:** Ausnahme in `src/jarvis/core/prompt.py` `_SYSTEM`; Token-Budget des Systembausteins (1 200) beachten.
- **Abgrenzung:** Keine Orchestrator-Änderung (TASK-026).

## Akzeptanzkriterien
- [ ] Systemtext nennt die Ausnahme für lokale Aktionen (Test auf den erzeugten Prompt)
- [ ] Systembaustein bleibt im Budget (Test)

## Notizen & Entscheidungen
- 2026-12-17: aus Review TASK-042 angelegt.
- 2026-12-18 PO: backlog – Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)
