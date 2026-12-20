---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-106
type: TASK
title: "Port Arbeitsspur (ARCH-050) mit Fake: Auftrag, Fortschritt, Rückfrage, Ergebnis, Abbruch"
level: B
parent: STORY-108
depends_on: [SPIKE-104]
sprint: null
release: "0.2.0"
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
  trigger: "DEC-004; Stufe 2"
  summary: "Port Arbeitsspur (ARCH-050) mit Fake: Auftrag, Fortschritt, Rückfrage, Ergebnis, Abbruch"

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
  tests: [tests/test_orchestrator.py]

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
  - { ts: 2026-12-18T17:00:00Z, by: PO, event: created, to: implementation, note: "PO-Wunsch Layout Kernfenster" }
  - { ts: 2026-12-20T18:30:00Z, by: PO, event: moved, note: "umgehängt von STORY-008 (Stufe 1) nach STORY-108 (Stufe 2): Arbeitsspur gehört zu Stufe 2 (Zeit geschätzt)" }
---
# TASK-106

## Beschreibung
- Neues Paket `jarvis.arbeit`: Port `Arbeitsspur` und Fake-Implementierung (Drehbuch); Übergabe aus der schnellen Spur (Antwortformat/lokale Aktion `arbeit_starten`), Ansage „Ich kümmere mich darum“, Fortschritt und Ergebnis an die Anzeige, Kurzfassung gesprochen, „Stopp“ bricht ab.
- Der Agent-SDK-Adapter folgt nach SPIKE-104 in einem eigenen Ticket; Anbieter-SDK nur im Adapter.

## Akzeptanzkriterien
- [ ] Anfrage mit Werkzeugbedarf geht als Auftrag an die Arbeitsspur und wird in unter 2 s bestätigt (Fake-Test)
- [ ] Auftragsbuch: Auftrag mit Ziel, Prüfkriterium, Stand; „erledigt“ erst nach bestandener Prüfung; bei Fehlschlag höchstens 2 Folgeaufträge, dann Rückfrage (Test mit Fake)
- [ ] Fortschritt, Ergebnis und Abbruch durch „Stopp“ erreichen Dialog und Anzeige (Test)

- 2026-12-20: **PO-Entscheidung:** nach STORY-108 (Stufe 2) umgehängt; blockiert die Abnahme von STORY-008 nicht mehr.
