---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-041
type: SPIKE
title: "Messlauf Stufe 2: neue Erkennung und kurzer Einstiegssatz"
parent: EPIC-002
depends_on: [SPIKE-040]
sprint: null
release: "0.1.0"
timebox_days: 2

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R3
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "PO 2026-12-16: Messskript um kurzen Einstiegssatz erweitern (Maßnahme M3)"
  summary: "Echter Messlauf mit inkrementeller Erkennung, Nachlauf 300 ms, Stille abgeschnitten; Haiku lang gegen kurzen Einstiegssatz"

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
  - { ts: 2026-12-16T20:59:49Z, by: PO, event: created, to: ready, note: "PO: erweitere das Messskript mit kurzem Einstiegssatz" }
  - { ts: 2026-12-16T20:59:49Z, by: R4, event: status, from: ready, to: implementation }
  - { ts: 2026-12-16T21:11:55Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Belegen, ob Antwortbeginn < 2 s (Median) / < 2,5 s (P90) mit allen Maßnahmen erreicht wird (SWR-VOICE-006).
- **Ausgangslage:** SPIKE-040 offline ≈ 2,09 / 2,45 s mit Haiku- und Piper-Zeiten aus SPIKE-014 (erster Satz 0,95 s, Piper 0,44 s; lange erste Sätze).
- **Technischer Inhalt:** `spikes/SPIKE-014/durchstich.py messen-stufe2` (Spike-venv): Erkennung `inkrementell.py` (10-s-Fenster, Teildurchläufe, Schluss ab Pausenbeginn), Nachlauf 300 ms, Piper ohne Anfangsstille; zwei Varianten warm+cache im selben Lauf: `haiku-lang` (bisherige Vorgabe) und `haiku-kurz` (Einstiegssatz ≤ 6 Wörter, `SYSTEM_KURZ`).
- **Kosten:** 42 Anfragen ≈ 0,03 USD, Grenze 1 USD. Der Messlauf mit echtem Schlüssel läuft nur durch den PO.

## Akzeptanzkriterien
- [x] `probe-stufe2` läuft mit Fake-Modell ohne Netz und Kosten
- [x] Messlauf des PO liegt vor (`docs/spikes/SPIKE-041-messung.md`, Kostenprotokoll ≤ 1 USD)
- [x] Bericht: Gesamtzeit je Variante (Median, P90, Anteil < 2 s), Länge und Brauchbarkeit der Einstiegssätze; Empfehlung für SWR-VOICE-006 an den PO

## Notizen & Entscheidungen
- 2026-12-16: Freigabe durch den PO im Dialog. Probelauf grün (Fake: 1,41 s gesamt bei kurzem Einstieg).
- 2026-12-16: Messlauf ausgewertet: haiku-kurz 1,54 / 1,78 s, 20/20 < 2 s. Zielkonflikt mit SWR-VOICE-002 (10-s-Fenster 16,8 % > 15 %) – Optionen A/B/C beim PO. Bericht `docs/spikes/SPIKE-041-bericht.md`.
