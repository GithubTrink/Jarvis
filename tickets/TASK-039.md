---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-039
type: TASK
title: "CI: Testberichte als Artefakt aufbewahren"
parent: EPIC-002
depends_on: [TASK-015]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R4
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: technik
  trigger: "msdp ci: Baustein reports, Zustimmung PO 2026-12-16"
  summary: "reports/ nach ci/local als Artefakt hochladen; Baustein release abgelehnt"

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
  domain: SEC
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [unit]
  tests: []

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: low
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
  - { ts: 2026-12-16T20:31:17Z, by: PO, event: created, to: ready, note: "Zustimmung PO: reports rein, release ablehnen" }
  - { ts: 2026-12-16T20:31:17Z, by: R4, event: status, from: ready, to: done }
---

## Beschreibung
- **Ziel:** Testberichte (Abdeckung `reports/coverage/cobertura.xml`) jedes CI-Laufs 30 Tage als Artefakt aufbewahren (Nachweis G3).
- **Technischer Inhalt:** Job `verify` in `.github/workflows/ci.yml`: Schritt `actions/upload-artifact@v4` nach `ci/local`, `if: always()`, Pfad `reports/`.
- **Abgrenzung:** Baustein `release` vom PO abgelehnt (noch kein Build-Artefakt), `msdp ci decline release`. Anheften per SHA folgt in TASK-038.

## Akzeptanzkriterien
- [x] Job `verify` lädt `reports/` als Artefakt `reports` hoch, auch wenn `ci/local` scheitert
- [x] `msdp ci` meldet reports vorhanden, release abgelehnt

## Notizen & Entscheidungen
- 2026-12-16: Zustimmung des PO im Dialog („ja, reports rein, release ablehnen“).
