---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-064
type: BUG
title: "Antwortzeit und Antwortlänge: Thinking aus, Effort low, kurzer Einstiegssatz, Langfassungs-Hinweis lokal"
parent: STORY-012
depends_on: [TASK-018, TASK-025]
sprint: null
release: null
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
  trigger: "SPIKE-063 (docs/spikes/SPIKE-063-bericht.md)"
  summary: "Maßnahmen aus SPIKE-014/041 fehlen im Produktcode"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-CORE-019]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-023, ARCH-028]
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
  - { ts: 2026-12-17T21:00:00Z, by: R4, event: created, to: backlog, note: "Befund SPIKE-063" }
---

## Beschreibung
- **Ziel:** SWR-VOICE-006 (Median < 2 s, P90 < 2,5 s) und SWR-CORE-003 (≤ 3 Sätze) mit dem Produktcode erreichen, wie in SPIKE-045 mit Spike-Code gemessen (1,41 s).
- **Reproduktion:** Messlauf nach `spikes/SPIKE-063/README.md` mit `messen --nur wissen,latenz` → Median 4,29 s, P90 6,23 s; Wissensfragen 17/20 ≤ 3 Sätze, W07 ungültig (an `max_tokens` abgeschnitten).
- **Ursachen (SPIKE-063-bericht.md):**
  - U1: `src/jarvis/model/anthropic_adapter.py` sendet weder `thinking: {type: disabled}` noch `output_config: {effort: low}`; Haiku 5.5 denkt standardmäßig → erstes Token 2,18 s statt 0,73 s, 12/62 Aufrufe an `max_tokens` 1200.
  - U2: Regel „kurzer Einstiegssatz (≤ 6 Wörter, Kernaussage)“ aus SPIKE-041 fehlt im festen Systemprompt (`src/jarvis/core/prompt.py`).
  - U3: Modell spricht den Hinweis auf die Langfassung als zusätzlichen Satz.
- **Technischer Inhalt:** Thinking/Effort je Ebene in `config/default/modelle.yaml` + Schema, Adapter reicht es durch (Test mit nachgebautem SDK-Aufruf); Einstiegssatz-Regel und „Hinweis auf Langfassung spricht der Kern“ in den Systemprompt; Hinweis lokal anhängen (überschneidet TASK-060 F-06 – hier erledigen); ARCH-002/model-setup ergänzen; E4-Heuristik im Spike schärfen.
- **Abgrenzung:** Eskalationsebenen 2/3 (Sonnet/Opus) bleiben bei Thinking adaptiv, sofern nicht anders entschieden.

## Akzeptanzkriterien
- [ ] Adapter sendet für ebene_1 `thinking` deaktiviert und `effort: low` aus der Konfiguration (Test)
- [ ] Systemprompt enthält die Einstiegssatz-Regel und die Regel zum Langfassungs-Hinweis (Test)
- [ ] Gekürzter Sprechtext endet mit dem lokalen Hinweis auf die Langfassung (Test)
- [ ] Wiederholter Messlauf SPIKE-063 `wissen,latenz` durch den PO: Median < 2 s, P90 < 2,5 s; 20/20 Wissensfragen ≤ 3 Sätze

## Notizen & Entscheidungen
- 2026-12-17: aus SPIKE-063 angelegt; Kosten des Wiederholungslaufs ≈ 0,02 USD.
