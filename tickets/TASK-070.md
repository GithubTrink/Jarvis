---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-070
type: TASK
title: "IPC-Härtung Rest: Schemagrenzen, NaN/große Zahlen, Warnungsdrosselung, Kürzung der Schrittanzeige"
level: B
parent: STORY-012
depends_on: [TASK-054]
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
  trigger: "Review und Security-Audit TASK-054 (docs/reviews/*2026-12-18-task-054.md)"
  summary: "Restfunde aus TASK-054, vor TASK-032 bzw. TASK-035"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-CORE-022]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-001]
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
  - { ts: 2026-12-18T09:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde TASK-054" }
  - { ts: 2026-12-18T09:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: Backlog-Tickets freigegeben" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Restfunde aus Review und Security-Audit zu TASK-054 beheben, vor TASK-032 (Anzeige-Client) bzw. TASK-035.
- **Technischer Inhalt:**
  - N-1/F-03: `additionalProperties: false` in `zustand_voll.fenster.items` (beide Schemakopien) – Größe sonst nicht begrenzt.
  - N-2: `allow_nan=False`, Prüfung und Serialisierung in `try`; NaN/±Inf und sehr große ganze Zahlen werden verworfen und protokolliert (`server.py` `_einreihen`/`sende`).
  - N-3: Regressionstest Reihenfolge Filter → Schwärzung (`sk-\x01ant-…` → `[GESCHWÄRZT]`).
  - F-02: gültige `anzeige_fehler`-Nachrichten drosseln (Protokoll).
  - F-01: Abbildung Modellantwort → `schritte` kürzt `anzeige` auf 1000 Zeichen (`modell-antwort.schema.json` erlaubt 4000), sonst verwirft der Kern das ganze `zustand_voll`.
  - Nicht hier: N-4 (unsichtbare Formatzeichen im Schwärzer, bestand vorher, gehört zu TASK-050/-060).
- **Abgrenzung:** Systemtest `ss` bleibt bei TASK-035.

## Akzeptanzkriterien
- [ ] Zusatzfelder in `zustand_voll.fenster.items` werden vom Schema abgelehnt (Test, beide Kopien gleich)
- [ ] NaN, ±Inf und übergroße Ganzzahlen in IPC-Nachrichten werden verworfen und protokolliert, `sende()` wirft nicht (Test)
- [ ] `sk-\x01ant-…` wird als `[GESCHWÄRZT]` gesendet (Test)
- [ ] Gültige `anzeige_fehler`-Nachrichten erzeugen höchstens eine begrenzte Zahl Warnungen (Test)
- [ ] Schrittanzeige über 1000 Zeichen wird auf 1000 gekürzt, `zustand_voll` bleibt gültig (Test)

## Notizen & Entscheidungen
- 2026-12-18: aus Review/Audit TASK-054 angelegt.
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
