---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-027
type: TASK
title: "Kosten und Budget"
level: B
parent: STORY-010
depends_on: [TASK-026]
sprint: null
release: "0.1.0"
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
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Schätzung je Anfrage, Summen, Warnungen, Sperre"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-COST-001]
  swr: [SWR-CORE-015, SWR-CORE-016]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-018]
  adr: [ARCH-002]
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
  decisions: [DEC-002]
  origin: null

# ── Verlauf (nur anhängen, nie ändern) ─────────────────────────
history:
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: ready, note: "Bewertung der offenen Tickets durch PO 2026-12-18: verkleinern auf Tages- und Monatssummen für die Anzeige" }
---

## Beschreibung
- **Ziel:** Kosten sofort sichtbar und hart gedeckelt.
- **Technischer Inhalt:**
  - Schätzung Tokens × `preise.yaml`, gekennzeichnet; fehlender Preis → kein Modellaufruf (fail-closed).
  - Summen je Tag und Abrechnungsmonat (Stichtag 11.) in `zustand.sqlite`; Kategorie `hintergrund` (DEC-002).
  - Warnung 80 % einmal je Monat, Tageswarnung ab 10 USD (nur Anzeige), Sperre bei 100 % (kein Ausweichzugang in Stufe 1).
  - Kostenquelle austauschbar für den Anbieter-Abgleich in Stufe 2.

## Akzeptanzkriterien
- [ ] SWR-CORE-015: Mit Fake-Modell wird je Anfrage aus Tokenverbrauch und Preistabelle berechnet (Abweichung ≤ 1 % vom Sollwert) und als Schätzung markiert; in Stufe 1 ist kein Admin- oder Organisationsschlüssel nötig; Summen stimmen nach Tages- und Monatswechsel.
- [ ] SWR-CORE-016: Bei 80 % genau eine Warnung je Monat; bei 10,01 USD Tageskosten genau eine Tageswarnung als Banner, weitere Aufrufe gehen durch; bei 100 % mit konfigurierter Alternative gehen Aufrufe an den Alternativ-Adapter (Fake) und die Statusleiste zeigt ihn; ohne Alternative zählt der Fake-Adapter 0 Aufrufe; Befehle funktionieren; ab dem Stichtag wieder Claude.

## Auswirkungsanalyse
Teil von STORY-010 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Offene S4-Prüfung aus dem Prompt-Injection-Satz (`tests/fixtures/prompt_injection/cases.yaml`, `s4_offen`): PI-11 – hier umsetzen und den Fall auf geprüft stellen (Kritiker TASK-025 R2-02).
- 2026-12-18 PO: ready – Bewertung der offenen Tickets durch PO 2026-12-18: verkleinern auf Tages- und Monatssummen für die Anzeige
