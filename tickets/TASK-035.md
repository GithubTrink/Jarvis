---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-035
type: TASK
title: "Prozessaufsicht mit systemd und Installation"
level: C
parent: STORY-012
depends_on: [TASK-023, TASK-032, TASK-031]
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
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "User-Units für Kern, Anzeige und Sicherung"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-CORE-017]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-029]
  adr: [ARCH-007]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [integration]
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
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: backlog, note: "Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)" }
---

## Beschreibung
- **Ziel:** Jarvis startet mit der Sitzung und kommt nach einem Absturz von selbst wieder.
- **Technischer Inhalt:** `deploy/systemd/` mit `jarvis-kern.service` (Watchdog, `Restart=always`, `EnvironmentFile`), `jarvis-anzeige.service`, `jarvis-sicherung.timer` (03:00, `Persistent=true`); Installationsskript ohne Root; Prüfung `ss -ltnup` (kein Port) und `ss -lx` (Socket).
- **Abgrenzung:** kein Autostart von Echo-Unterdrückung außerhalb PipeWire-Konfiguration (wird dokumentiert).

## Akzeptanzkriterien
- [ ] SWR-CORE-017: Wird der Kernprozess beendet, läuft er ≤ 10 s später wieder mit dem Kontext der letzten Äußerung; Beenden der Anzeige ändert den Kernzustand nicht.

## Auswirkungsanalyse
Teil von STORY-012 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-18 PO: backlog – Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)
