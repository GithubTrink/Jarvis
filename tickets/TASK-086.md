---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-086
type: TASK
title: "Anzeige: Inline-Auszeichnung in der Langfassung (Fett, Inline-Code) ohne RichText"
level: C
parent: EPIC-181
depends_on: [TASK-033]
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
  trigger: "Auto-Kritiker AUTO-003 (TASK-033), Review TASK-033 F-05"
  summary: "Inline-Auszeichnung nach UX-Spezifikation 3.6"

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
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Inline-Code und Fett in Absätzen, Listen und Tabellen nach UX-Spezifikation §3.6 sichtbar auszeichnen (Inline-Code mit Hintergrund und Rand).
- **Technischer Inhalt:** Weiter nur mit Blockmodell und `Text.PlainText` (Spannen als eigene Elemente), ohne RichText, HTML, Links oder Bilder (ARCH-004 Nachtrag AUTO-003, SD-02). Bezug: SWR-UI-003, ARCH-026.

## Akzeptanzkriterien
- [ ] Ein Absatz mit `**fett**` und `` `code` `` zeigt Fett in fetter Schrift und Inline-Code mit Hintergrund `code_inline_bg` und Rand; die Auszeichnungszeichen sind nicht sichtbar (Screenshot-Vergleich auf virtuellem Desktop).
- [ ] In `src/jarvis/anzeige/qml/` kommt kein `RichText`, `StyledText`, `AutoText` oder `MarkdownText` vor (Test).
- [ ] Rohes HTML, Links und Bilder in Inline-Spannen bleiben wörtlicher Text bzw. nur sichtbarer Text; die Prompt-Injection-Fälle PI-21..23 bleiben grün.
- [ ] Die Zeitgrenzen-Tests für bösartige Eingaben bleiben grün; 200 000 Zeichen werden in linearer Zeit aufbereitet.
