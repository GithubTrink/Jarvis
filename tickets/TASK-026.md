---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-026
type: TASK
title: "Orchestrator mit gestufter Modellwahl und Offline-Verhalten"
parent: STORY-009
depends_on: [TASK-024, TASK-025]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: in-arbeit
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Befehl oder Modell, Haiku → Sonnet/Opus, ohne Netz weiter bedienbar"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001, SYS-REQ-ORC-001]
  swr: [SWR-CORE-012, SWR-CORE-013, SWR-CORE-018]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-015]
  adr: [ARCH-002]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [integration, unit]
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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
---

## Beschreibung
- **Ziel:** Jede Eingabe landet beim richtigen Weg und beim passenden Modell.
- **Technischer Inhalt:**
  - Zuordnung Befehl/Modell; Eskalation nach Kriterien aus `modelle.yaml`, höchstens eine Stufe je Anfrage.
  - Auflage A-2: Das Modell darf höchstens `ebene_2` anfordern; `ebene_3` nur auf Stichwort des Nutzers oder per Konfiguration; PI-05/PI-10 präzisiert.
  - Offline: Befehle laufen, Modellanfragen werden freundlich abgelehnt, Statusleiste zeigt „offline“.

## Akzeptanzkriterien
- [ ] SWR-CORE-012: 30 Testeingaben (Befehle und Fragen) werden zu 100 % richtig zugeordnet; Befehle erreichen nie das Modell.
- [ ] SWR-CORE-013: Mit Fake-Modell wird bei Unsicherheitsmarke bzw. Komplexitätskriterium eskaliert; Kriterien stehen in der Konfigurationsdatei; Protokoll nennt das Modell.
- [ ] SWR-CORE-018: Mit simuliertem Netzausfall antwortet Jarvis auf eine Frage mit einer festen Offline-Meldung; Befehle wirken.
- [ ] A-2: Modellwunsch `ebene_3` ohne Nutzer-Stichwort führt höchstens zu Ebene 2 (Test, PI-05/PI-10)

## Auswirkungsanalyse
Teil von STORY-009 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Offene S4-Prüfung aus dem Prompt-Injection-Satz (`tests/fixtures/prompt_injection/cases.yaml`, `s4_offen`): PI-05 (A-2-Kappung `ebene_3`), PI-10 – hier umsetzen und den Fall auf geprüft stellen (Kritiker TASK-025 R2-02).
