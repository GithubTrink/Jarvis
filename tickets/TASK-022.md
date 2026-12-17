---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-022
type: TASK
title: "Sprachausgabe mit Piper"
parent: STORY-005
depends_on: [TASK-017]
sprint: null
release: null
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: implementation
owner: R4-INT
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Satzweise Synthese, Abbruch, Lautstärke, Pegel"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-005]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-012]
  adr: [ARCH-009]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: INT
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [integration, review]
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
  - { ts: 2026-12-17T19:40:00Z, by: R4, event: status, from: ready, to: implementation, note: "parallel in eigener Worktree" }
---

## Beschreibung
- **Ziel:** Lokale Sprachausgabe mit `de_DE-thorsten-medium`, sofort abbrechbar.
- **Technischer Inhalt:**
  - Port `Sprecher` (sprich Satz, stopp, lauter/leiser, wiederholen); Piper als Unterprozess mit minimaler Umgebung (TASK-017).
  - Wiedergabe mit kleinem Puffer, Abbruch ≤ 0,5 s; Pegel für den Puls der Anzeige.
- **Abgrenzung:** Stimme nur per Konfiguration wählbar.

## Akzeptanzkriterien
- [ ] SWR-VOICE-005: Sprachausgabe funktioniert bei getrennter Netzverbindung; die Stimme ist de_DE-thorsten (Konfiguration).

## Auswirkungsanalyse
Teil von STORY-005 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-16 (SPIKE-041): Anfangsstille der Piper-Ausgabe abschneiden (0,21 s); ersten Satz sofort synthetisieren. Bericht `docs/spikes/SPIKE-041-bericht.md`.
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Umsetzung parallel in eigener Git-Worktree (Wunsch PO); Zusammenführen, Kritiker und Abschluss in der Hauptsitzung.
