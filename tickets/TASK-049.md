---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-049
type: TASK
title: "Konfigurationsschema an ARCH-008 und Architektur angleichen, Preise belegen"
level: B
parent: STORY-012
depends_on: [TASK-016]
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
  trigger: "Kritiker-Review TASK-016 (docs/reviews/REVIEW-2026-12-17-task-016.md)"
  summary: "Funde F-05, F-06 aus dem Review TASK-016"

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
  - { ts: 2026-12-17T16:40:00Z, by: R4, event: created, to: backlog, note: "Fund Kritiker TASK-016" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Schema und Standarddateien decken alle in ARCH-008, `docs/model-setup.md` und `docs/architecture.md` genannten Schlüssel ab; Schlüsselnamen einheitlich.
- **Technischer Inhalt:** fehlende Schlüssel (Sprechrate, `ausweich.ebenen`, `max_tokens` fürs Aufräumen, Ansagetexte je Befehl, Aufbewahrung), Abgleich der Namen mit `docs/architecture.md:239`; `preise.yaml` gegen die Preisseite des Anbieters prüfen und Quelle/Datum belegen (F-06).
- **Abgrenzung:** Schlüssel, die erst ein späteres Ticket nutzt, kann auch dieses Ticket ergänzen – dann hier abhaken.

## Akzeptanzkriterien
- [ ] Jeder in ARCH-008/model-setup.md genannte Stufe-1-Schlüssel ist im Schema oder begründet ausgelassen (Liste im Ticket)
- [ ] Preise in `preise.yaml` mit geprüfter Quelle und Datum; Abweichungen zum Kostenprotokoll der Spikes erklärt

## Notizen & Entscheidungen
- 2026-12-17: aus Review TASK-016 angelegt.
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
