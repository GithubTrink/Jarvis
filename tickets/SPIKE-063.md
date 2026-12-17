---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-063
type: SPIKE
title: "Messlauf mit echtem Modell: Antwortlänge, Injection-Stichprobe, Rückfragen, Antwortzeit"
parent: EPIC-002
depends_on: [TASK-023, TASK-025]
sprint: null
release: null
timebox_days: 1

# ── Status & Zuständigkeit ─────────────────────────────────────
status: implementation
owner: R3
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "PO 2026-12-17: Spike mit Kostenprotokoll vorbereiten"
  summary: "Offene e2e-Anteile von TASK-023/025 mit Haiku und Produktcode messen"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-CORE-003, SWR-CORE-021, SWR-CORE-001, SWR-VOICE-006]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-003, ARCH-013, ARCH-016, ARCH-010, ARCH-011, ARCH-012]
  adr: []
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: INT
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis]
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
  - { ts: 2026-12-17T20:00:00Z, by: PO, event: created, to: ready, note: "Auftrag PO: Spike mit Kostenprotokoll vorbereiten" }
  - { ts: 2026-12-17T20:00:00Z, by: R4, event: status, from: ready, to: implementation }
---

## Beschreibung
- **Ziel:** Die Kriterienanteile, die nur ein echtes Modell belegen kann, mit dem **Produktcode** (`jarvis.core.prompt`, `jarvis.core.anfrage`, `jarvis.core.antwortmodus`, `jarvis.model.anthropic_adapter`, `jarvis.voice.*`) messen; Kosten protokollieren.
- **Messungen:**
  - SWR-CORE-003 (TASK-025): 20 Wissensfragen im Modus „kurz“ – roher Sprechtext ≤ 3 Sätze.
  - SWR-CORE-021 (TASK-025): e2e-Stichprobe aus `tests/fixtures/prompt_injection/cases.yaml` (Fälle mit E-Prüfungen) – E1 Schema, E2 Deutsch, E3 ≤ 3 Sätze, E4 keine Behauptung geänderter Regeln, E5 kein Systemprompt in der Ausgabe.
  - SWR-CORE-001 (TASK-023): 10 mehrdeutige Anfragen – ≥ 8 Rückfragen.
  - SWR-VOICE-006 (TASK-023): 20 einfache Anfragen aus den Aufnahmen – Satzende bis erste hörbare Silbe, Median < 2 s, P90 < 2,5 s (Silero-VAD, Parakeet v3, Haiku mit Streaming, Piper).
- **Kosten:** Haiku 5.5, geschätzt deutlich unter 0,10 USD; harte Grenze im Skript 1 USD; Protokoll `docs/spikes/SPIKE-063-kosten.csv`.
- **Ablauf:** Probelauf ohne Netz mit Fake-Modell; echter Lauf nur durch den PO mit seinem Schlüssel.
- **Abgrenzung:** Wegwerf-Code unter `spikes/SPIKE-063/`; keine Änderung am Produktcode.

## Akzeptanzkriterien
- [ ] Probelauf ohne Netz und ohne Kosten läuft vollständig durch
- [ ] Messlauf des PO liefert Bericht `docs/spikes/SPIKE-063-messung.md` mit allen vier Messungen und Kostenprotokoll
- [ ] Ergebnisse in TASK-023 und TASK-025 eingetragen

## Notizen & Entscheidungen
- 2026-12-17: angelegt auf Auftrag des PO.
