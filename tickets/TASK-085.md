---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-085
type: TASK
title: "Orchestrator Rest: Dokumentation und Verdrahtungsprüfung"
level: C
parent: STORY-012
depends_on: [TASK-026]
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
  trigger: "Review TASK-026 (docs/reviews/*2026-12-18-task-026*.md)"
  summary: "Niedrige Funde R2-02, R2-04, R2-05 aus TASK-026"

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
  - { ts: 2026-12-18T15:00:00Z, by: R4, event: created, to: backlog, note: "Funde aus TASK-026" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Kleine Restpunkte zu TASK-026.
- **Inhalt:** R2-02 `docs/model-setup.md` Z. 22 korrigieren (Ausfall nach der Marke ergibt Fehler- bzw. Offline-Meldung statt „Antwort von Ebene 1“); R2-04 Verdrahtungstest, dass die Produktverdrahtung `Modell` mit Schwärzer übergibt, nie den Adapter (gehört zur Verdrahtung in TASK-062); R2-05 ARCH-003 („Kriterien im Systemprompt aus modelle.yaml“) mit `prompt.py` abgleichen (Regel steht fest im Code).

## Akzeptanzkriterien
- [ ] model-setup.md Z. 22 stimmt mit dem Verhalten überein.
- [ ] Wortlaut ARCH-003 und Code stimmen überein oder die Abweichung ist vermerkt.
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
