---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-043
type: SPIKE
title: "Erkennungsgüte auf 50 Aufnahmen: Fenstergröße und Grenze für SWR-VOICE-002"
parent: EPIC-002
depends_on: [SPIKE-041]
sprint: null
release: null
timebox_days: 2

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
  trigger: "PO 2026-12-16: Fenster einstellbar mit 10 s, 30 weitere Sätze aufnehmen (Option C)"
  summary: "Referenzsatz auf 50 Aufnahmen erweitern, Wortfehler je Fenster 10/20/30 s messen"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-006, SWR-VOICE-003]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-010, ARCH-011, ARCH-012, ARCH-017]
  adr: [ARCH-001, ARCH-002, ARCH-003]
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
  - { ts: 2026-12-16T21:17:38Z, by: PO, event: created, to: ready, note: "Option C" }
  - { ts: 2026-12-16T21:17:38Z, by: R4, event: status, from: ready, to: implementation }
---

## Beschreibung
- **Ziel:** Belastbare Grundlage für Fenstergröße und Grenze von SWR-VOICE-002 (bisher ≈ 125 Wörter, 1 Wort ≈ 0,8 Prozentpunkte).
- **Ausgangslage (SPIKE-041):** Wortfehler ohne Zahlensätze 10 s 16,8 %, 20 s 14,4 %, 30 s 13,6 %; Grenze 15 %.
- **Technischer Inhalt:** 30 neue Sätze `spikes/SPIKE-003/saetze-2.txt` (21–25 Befehle, 26–45 Fragen, 46–48 Zahlensätze, 49–50 länger als 10 s); Aufnahme mit `aufnahme.py saetze --datei saetze-2.txt` (PO, Aufnahmen bleiben lokal); Auswertung offline `spikes/SPIKE-014/guete.py` (Fenster 10/20/30 s).
- **Abgrenzung:** Keine Modellaufrufe, keine Kosten.

## Akzeptanzkriterien
- [ ] 30 weitere Aufnahmen des PO liegen vor (s21–s50, nur lokal)
- [ ] Wortfehler ohne Zahlensätze und Fachbegriffe je Fenster 10/20/30 s auf 01–20 und auf allen 50 gemessen (`docs/spikes/SPIKE-043-guete.md`)
- [ ] Empfehlung für Fenster und Grenze von SWR-VOICE-002 liegt dem PO vor

## Notizen & Entscheidungen
- 2026-12-16: Entscheidung PO: Fenster einstellbar, Start 10 s; 30 weitere Sätze. Auswerteskript auf den 20 vorhandenen Aufnahmen geprüft (10 s: 16,8 %, wie SPIKE-041).
