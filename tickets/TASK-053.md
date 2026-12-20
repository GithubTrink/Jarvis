---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-053
type: TASK
title: "CI-Lieferkette: srt ohne ungehashten Build, pip-audit-Pflicht in der CI"
level: C
parent: EPIC-181
depends_on: [TASK-038]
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
  trigger: "Kritiker-Review TASK-038 (docs/reviews/REVIEW-2026-12-17-task-038.md)"
  summary: "Funde F-01, F-03"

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
  - { ts: 2026-12-17T19:00:00Z, by: R4, event: created, to: backlog, note: "Funde Kritiker TASK-038" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: backlog, note: "Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Restlücken der gehashten Installation schließen.
- **Technischer Inhalt:**
  - F-01 (mittel): `srt==3.5.3` (Abhängigkeit von piper-tts) gibt es nur als Quellpaket; beim Bauen lädt pip das Bau-Backend ohne Hash nach. Abhilfe: Bau-Backend gehasht vorinstallieren und `--no-build-isolation` für alle Pakete, oder ein gehashtes, selbst gebautes Wheel.
  - F-03 (niedrig): Fehlt pip-audit, überspringt `ci/local` den Schritt still; bei `CI=true` muss das ein Fehler sein.
  - Restlücken in TASK-038 dokumentieren.

## Akzeptanzkriterien
- [ ] Installation aus `ci/requirements-ci.txt` in frischer venv ohne Netzzugriff außer auf die gehashten Dateien (Nachweis: pip-Protokoll ohne ungehashten Download)
- [ ] `CI=true ci/local` ohne pip-audit endet rot (Test bzw. Nachweis)

## Notizen & Entscheidungen
- 2026-12-17: aus Review TASK-038 angelegt. F-02 (pip-audit im Pre-Commit-Hook braucht Netz) liegt beim PO.
- 2026-12-18 PO: backlog – Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)
