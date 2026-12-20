---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-104
type: SPIKE
title: "Spike Arbeitsspur: Agent SDK mit eigener Konfiguration messen"
level: C
parent: STORY-108
depends_on: []
sprint: null
release: "0.2.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: ready
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "PO 2026-12-18: Weg C (DEC-004); Messung vor Stufe 2"
  summary: "Spike Arbeitsspur: Agent SDK mit eigener Konfiguration messen"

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
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO: geplant, Durchführung erst in Stufe 2 (nicht Stufe 1/1a)" }
  - { ts: 2026-12-20T20:30:00Z, by: R4, event: moved, note: "PO-Delegation 2026-12-20: umgehängt von STORY-008 nach STORY-108 (Stufe 2); blockiert die Abnahme von STORY-008 nicht (Abnahmeübersicht) (Zeit geschätzt)" }
---
# SPIKE-104

## Beschreibung
- **Ziel:** Belegen, dass die Arbeitsspur (ARCH-010) trägt, bevor Stufe 2 gebaut wird. Timebox 1–2 Tage.
- **Aufbau:** Agent SDK mit eigener, getrennter Konfiguration; ein MCP-Server (vorhandener Thunderbird-Server); Aufträge „Was ist heute an Mails gekommen?“ und „Verschiebe die Mail von X“.
- **Gemessen wird:** Zeit bis zum ersten verwertbaren Text und bis zum Ergebnis (Haiku, Sonnet); Kosten je Auftrag; trägt der Rechte-Rückruf die Frage per Stimme und die gespeicherte Regel; wirkt wirklich nichts aus `~/.claude` hinein; sauberer Abbruch per „Stopp“; Streaming von Teilantworten; Abrechnung per Abo (`claude -p` ohne `--bare`) und ihre Zulässigkeit für ein privates Dauerwerkzeug; Start der vorhandenen MCP-Server aus der eigenen Laufzeit.
- **Regeln:** echte Modellaufrufe nur mit Kostenprotokoll (AGENTS.md); keine Geheimnisse in Prompts; die Mails sind fremde Inhalte (Daten, nie Anweisungen). Messlauf braucht PO-Freigabe je Lauf.
- **Ergebnis:** Bericht `docs/spikes/SPIKE-104-arbeitsspur.md`; der PO bestätigt Weg C oder entscheidet auf Basis der Werte neu (Rückfall Weg A).

## Akzeptanzkriterien
- [ ] Bericht mit allen Messwerten und der Empfehlung liegt vor
- [ ] Abschottung gegen `~/.claude` belegt (Test oder Messprotokoll)
- 2026-12-19 PO: SPIKE-104 wird erst in Stufe 2 durchgeführt (nicht in Stufe 1 und nicht in Stufe 1a). Status bleibt backlog.
- 2026-12-19 PO: ready = geplant; Durchführung erst in Stufe 2, nicht vorher starten (auch nicht in Stufe 1a). Ohne PO-Freigabe je Messlauf keine echten Modellaufrufe.

- 2026-12-20: PO-Delegation 2026-12-20: nach STORY-108 (Stufe 2) umgehängt.
