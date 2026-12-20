---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-071
type: TASK
title: "Modell-Gateway Rest: Sprechtext-Kappung, RecursionError in pruefe, Fehlergrund kürzen"
level: C
parent: EPIC-181
depends_on: [TASK-055]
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
  trigger: "Review und Security-Audit TASK-055 (docs/reviews/*2026-12-18-task-055.md)"
  summary: "Restfunde aus TASK-055 (SEC-F-01..04, F-05)"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-002]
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
  - { ts: 2026-12-18T11:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-055 (SEC-F-01..04, F-05)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Restfunde aus Review und Security-Audit von TASK-055 (Modell-Gateway) beheben; SEC-F-03 ist Vorgabe für TASK-026.
- **Technischer Inhalt:**
  - SEC-F-01 (`antwort.py` ~213): Bleibt der Sprechtext-Abschnitt offen, wird der Rest ungekappt angehängt (`Ungueltig.sprechtext` bis 4 011 Zeichen) – auf 4000 begrenzen.
  - SEC-F-02 (`antwort.py` ~232): `RecursionError` auch bei `pruefe()` abfangen (Fehlermeldungen mit `repr`); hängt an der Python-Version.
  - SEC-F-03: `Ungueltig.grund` enthält `repr` des Modellinhalts (bis ~15 900 Zeichen) – vor dem Protokollieren kürzen (Vorgabe für TASK-026).
  - SEC-F-04: `__context__` hält die Originalausnahme weiter (`anthropic_adapter.py` ~100, ~131) – Test auf `__context__` ergänzen oder Kontext unterdrücken.
  - F-05 (Kritiker): Test `meta = "[" * MAX_META` ergibt `Ungueltig` in vertretbarer Laufzeit.
- **Abgrenzung:** Keine Änderung an `MAX_META` (500 000) und am Schema.
- **Abhängigkeiten/Risiken:** SEC-F-03 vor oder mit TASK-026.

## Akzeptanzkriterien
- [ ] Sprechtext im offenen Abschnitt wird auf 4000 Zeichen begrenzt (Test)
- [ ] `RecursionError` in `pruefe()` ergibt `Ungueltig`, keine Ausnahme (Test)
- [ ] `Ungueltig.grund` ist auf eine feste Länge begrenzt (Test)
- [ ] Adapterfehler tragen weder `__cause__` noch `__context__` mit Originalinhalt (Test)
- [ ] `meta` aus `MAX_META` öffnenden Klammern ergibt `Ungueltig` in unter 2 s (Test)

## Notizen & Entscheidungen
- 2026-12-18: angelegt aus Prüfbefunden, wartet auf Freigabe PO.
