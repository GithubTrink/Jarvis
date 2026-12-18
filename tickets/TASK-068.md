---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-068
type: TASK
title: "Steuerblock: Zeitzone zur Zeile „Jetzt“ ergänzen"
parent: STORY-012
depends_on: []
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
  trigger: "Review TASK-042 (docs/reviews/REVIEW-2026-12-17-task-042.md)"
  summary: "Steuerblock: Zeitzone zur Zeile „Jetzt“ ergänzen"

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
  tests: [tests/test_prompt.py]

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
  - { ts: 2026-12-18T18:00:00Z, by: R4, event: status, from: ready, to: done, note: "Kritiker G4/G7 bestanden; Commit 8182bda" }
---

## Beschreibung
- **Ziel:** Das Modell soll bei Zeitzonenfragen (z. B. s09 Tokio) die eigene Zone nicht raten.
- **Ausgangslage:** Die Zeile „Jetzt: …“ im Steuerblock (`src/jarvis/core/prompt.py`, ca. Z. 264) nennt keine Zone (Review F-03).
- **Technischer Inhalt:** Zone (z. B. Europe/Berlin, MEZ/MESZ) über die vorhandene Uhr (`jarvis.core.uhr`) in den Steuerblock; deterministisch testbar mit Fake-Uhr.
- **Abgrenzung:** Keine Werkzeuge, keine Änderung der Regeln.

## Akzeptanzkriterien
- [x] Steuerblock enthält Datum, Uhrzeit und Zeitzone (Test mit Fake-Uhr, Sommer- und Winterzeit)

## Notizen & Entscheidungen
- 2026-12-17: aus Review TASK-042 angelegt.
- 2026-12-18: umgesetzt (src/jarvis/core/prompt.py `_zone`, Tests `test_task068_*`, Test zuerst rot). Kritiker bestanden (docs/reviews/REVIEW-2026-12-18-task-068.md). Format der Zeile: „Jetzt: … (Europe/Berlin, MEZ, UTC+01:00)“. Folgeticket TASK-081 (niedrige Funde F-01/F-02).
