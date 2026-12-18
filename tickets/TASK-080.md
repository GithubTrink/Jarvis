---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-080
type: TASK
title: "Sprachausgabe Rest: strengere Tests, finally-Robustheit, Test zum verwaisten Stopp über öffentlichen Ablauf"
level: C
parent: STORY-008
depends_on: [TASK-056]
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
  trigger: "Review TASK-056 (docs/reviews/*2026-12-18-task-056*.md)"
  summary: "Niedrige Funde F-01..F-03 und R2-03 aus TASK-056"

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
  - { ts: 2026-12-18T15:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-056" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Niedrige Review-Funde zu TASK-056 schließen.
- **Inhalt:** F-01 strengere Tests Fehlerpfad; F-02 Robustheit von `finally` in `sprich`; F-03 Nachweis Test-zuerst; R2-03 Test zum verwaisten Stopp über den öffentlichen Ablauf (Unterbrechen, Sprachende, neue Äußerung) statt privater Felder (`_verworfen`).

## Akzeptanzkriterien
- [ ] Test zum verwaisten Stopp läuft ohne Zugriff auf private Felder und wird ohne Generationszähler rot.
- [ ] Fehlerpfad-Tests prüfen Senke und Ausnahme strenger (F-01).
- [ ] `finally` in `sprich` übersteht eine Ausnahme in `leere()`/`ende()` (F-02).
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
