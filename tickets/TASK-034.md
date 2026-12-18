---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-034
type: TASK
title: "Anzeige: Reaktor-Ring, Puls und „Bewegung reduzieren“"
level: B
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
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Animierter Ring mit begrenzter Grafiklast"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-UI-001]
  swr: [SWR-UI-004]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-026, ARCH-027]
  adr: [ARCH-004]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: FE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [review, unit]
  tests: []

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: low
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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: Ring und Puls sind mit TASK-090 umgesetzt; offen nur „Bewegung reduzieren“ (bei Bedarf neues C-Ticket)" }
---

## Beschreibung
- **Ziel:** Der Ring zeigt den Zustand, der Puls folgt der Stimme, ohne Lichtblitze und ohne den Laptop zu belasten.
- **Technischer Inhalt:** vorgerenderte Grafik, nur Drehung/Deckkraft, höchstens zwei Animationen; Puls aus Pegel 10 Hz, geglättet, ≤ 3 Wechsel/s; Ruhemodus nach 5 min; Einstellung `anzeige.bewegung_reduzieren`.
- **Messung:** CPU-/GPU-Last auf Intel UHD 620 neben der Spracherkennung (R-02, ARCH-004 #3); Ergebnis an den PO für Zielwerte.

## Akzeptanzkriterien
- [ ] SWR-UI-004: Helligkeitsänderung ≤ 3 Wechsel pro Sekunde mit weichem Übergang (Prüfung gegen WCAG 2.3.1); Pulsieren nur während der Ausgabe.
- [ ] CPU-/GPU-Last bei laufender Animation ist gemessen und im Ticket dokumentiert (R-02)

## Auswirkungsanalyse
Teil von STORY-008 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: Ring und Puls sind mit TASK-090 umgesetzt; offen nur „Bewegung reduzieren“ (bei Bedarf neues C-Ticket)
