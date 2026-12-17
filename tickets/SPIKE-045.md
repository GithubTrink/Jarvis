---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-045
type: SPIKE
title: "Messlauf Stufe 2 je Spracherkenner: whisper-base gegen Parakeet TDT"
parent: EPIC-002
depends_on: [SPIKE-041, SPIKE-044]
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
  trigger: "PO 2026-12-17: Parakeet in die Stufe-2-Messung einbauen"
  summary: "Gesamtantwortzeit mit Parakeet echt messen (Haiku, kurzer Einstiegssatz), gleicher Lauf wie whisper-base"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-006, SWR-VOICE-003]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-010, ARCH-011, ARCH-012, ARCH-017]
  adr: [ARCH-001]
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
  - { ts: 2026-12-17T06:50:00Z, by: PO, event: created, to: ready, note: "Auftrag PO" }
  - { ts: 2026-12-17T06:50:00Z, by: R4, event: status, from: ready, to: implementation }
---

## Beschreibung
- **Ziel:** Gesamtantwortzeit (Satzende → erste Silbe) mit Parakeet TDT messen, als Grundlage für die Entscheidung zu ARCH-001 (SPIKE-044 schätzt ≈ 1,7 s Median, ≈ 2,0 s P90).
- **Ausgangslage:** SPIKE-041 haiku-kurz mit whisper-base: 1,54 / 1,78 s.
- **Technischer Inhalt:** `spikes/SPIKE-014/durchstich.py messen-erkenner` – Erkenner base, parakeet-v3, parakeet-de (aus `alternativen.py`), verschränkt je Äußerung; Claude Haiku 5.5 mit kurzem Einstiegssatz, Cache, warme Verbindung; Piper erster Satz. 3 × 20 Anfragen + 1, ≈ 0,02 USD, Grenze 1 USD; Kostenprotokoll `docs/spikes/SPIKE-045-kosten.csv`.
- **Abgrenzung:** Echter Modellaufruf nur durch den PO mit seinem Schlüssel; Probelauf `probe-erkenner` ohne Kosten.

## Akzeptanzkriterien
- [x] Messlauf je Erkenner im Skript, Probelauf ohne Kosten geprüft
- [ ] Echter Lauf des PO liegt vor (`docs/spikes/SPIKE-045-messung.md`, Kosten protokolliert)
- [ ] Auswertung: Gesamtzeit je Erkenner (Median, P90, Anteil < 2 s), Empfehlung zu ARCH-001

## Notizen & Entscheidungen
- 2026-12-17: Probelauf (Fake-Modell, Last 3,6): base 1,28 s, parakeet-v3 1,40 s, parakeet-de 1,42 s Median (N = 3).
