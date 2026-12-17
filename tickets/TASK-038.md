---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-038
type: TASK
title: "CI-Lieferkette absichern"
parent: EPIC-002
depends_on: [TASK-015]
sprint: null
release: null
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: implementation
owner: R4-SEC
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: security
  trigger: "docs/reviews/REVIEW-2026-12-16-task-015.md, docs/security/security-audit-report-2026-12-16-task-015.md"
  summary: "Actions per SHA anheften, Entwicklungswerkzeuge festlegen, pip-audit"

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
  - { ts: 2026-12-16T20:28:12Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-17T18:00:00Z, by: R4, event: status, from: ready, to: implementation, note: "parallel in eigener Worktree" }
---

## Beschreibung
- **Ziel:** Die Pipeline lädt nur festgelegte, geprüfte Versionen.
- **Befunde:** Security N-5, Security-Review G2 H-2.
- **Technischer Inhalt:** `actions/checkout`, `actions/setup-python` und `gitleaks-action` per Commit-SHA anheften; Versionen der Entwicklungswerkzeuge über eine Constraints-Datei mit Hashes festlegen; `pip-audit` als Schritt in `ci/local` bzw. als CI-Baustein (neue Entwicklungsabhängigkeit, Zustimmung des PO).
- **Hinweis:** Änderungen an der Pipeline nur mit Zustimmung des PO (process/docs/10 §3a).

## Akzeptanzkriterien
- [ ] Alle `uses:` in `.github/workflows/ci.yml` verweisen auf einen Commit-SHA
- [ ] `pip install` in der CI nutzt eine Constraints-Datei mit Hashes (`--require-hashes`)
- [ ] pip-audit läuft und ist grün

## Auswirkungsanalyse
Folgeticket aus docs/reviews/REVIEW-2026-12-16-task-015.md, docs/security/security-audit-report-2026-12-16-task-015.md.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Umsetzung parallel in eigener Git-Worktree (Wunsch PO); Zusammenführen, Kritiker und Abschluss in der Hauptsitzung.
