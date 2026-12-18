---
# ── Identifikation ─────────────────────────────────────────────
id: STORY-010
type: STORY                  # EPIC | STORY | TASK | BUG | SPIKE
title: "Kosten im Blick und gedeckelt"
level: B
parent: EPIC-002               # übergeordnetes Ticket
depends_on: []                 # Voraussetzungen [ID, …]: msdp next wählt das Ticket erst, wenn alle done/cancelled sind
sprint: null                   # leer bei Kanban
release: "0.1.0"                  # "X.Y.Z" – Release, dem das Ticket zugeordnet ist (Bug: beim Abschluss automatisch, docs/02 P8)
timebox_days: null             # nur SPIKE

# ── Status & Zuständigkeit ─────────────────────────────────────
status: ready                # Spalten-ID (docs/05 §2 „Board-Spalten“; Stufe L: tickets/_config/board.yaml)
owner: R1                      # aktuell zuständige Rolle oder Person
priority: null                 # 1 = höchste, gesetzt durch PO
estimate: null                 # Einheit laut workflow.estimation
blocked: null                  # { reason: "...", waiting_for: PO } oder null
loop_count: 0                  # Rückweisungen am aktuellen Gate

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature          # new_feature | defect | improvement | refactoring |
                               # technical_debt | security | regulatory | process
  trigger: "requirements/system.yaml SYS-REQ-COST-001"
  summary: "Kostenkontrolle"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-COST-001]
  swr: [SWR-CORE-015, SWR-CORE-016]
  swr_new: []                  # im Rahmen des Tickets neu anzulegen (Entwurf)

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
  adr: []
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: null                 # UX | FE | BE | EMB | ALG | DATA | INT | SEC
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: []                  # unit | integration | e2e | review | analysis
  tests: []

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: low                    # low | medium | high
  safety_relevant: false
  security_relevant: false     # true → G2 mit R10, Threat-Model-Update prüfen
  compatibility: ""
  affected_tickets: []

# ── Gate-Ergebnisse ────────────────────────────────────────────
gates:                         # je Gate: { result: passed|failed|skipped, date, by, ref }
  G1: null
  G2: null
  G3: null
  G4: null
  G5: null
  G6: null
  G7: null                     # nur STORY (Abnahme durch den Kritiker)
  G8: null                     # nur Release-Ticket (TASK „Release X.Y.Z“ mit gesetztem release, bereitet G8/G9 vor)
  G9: null                     # nur Release-Ticket

# ── Verknüpfungen ──────────────────────────────────────────────
links:
  branch: null
  merge_request: null
  handover: null               # .agents/handover/<ID>/ (nur M/L)
  decisions: []
  origin: null                 # nur Bestand: RM-/FND-ID der Roadmap bzw. Analyse

# ── Verlauf (nur anhängen, nie ändern) ─────────────────────────
history:
  - { ts: 2026-12-16T17:08:37Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
---

## Beschreibung
- **Story:** Als Creator möchte ich Verbrauch und Restguthaben sehen und vor dem Aufbrauchen gewarnt werden, damit nie mehr als das Monatsguthaben verbraucht wird.
- **Ziel:** Jarvis erfasst die Kosten jeder Anfrage, zeigt Verbrauch und Restguthaben, warnt ab 80 % und stoppt Modellaufrufe bei aufgebrauchtem Monatsguthaben; es wird nichts zugekauft.
- **Ausgangslage:** Anforderungen abgestimmt (`docs/requirements.md`), Spracherkennung entschieden (ARCH-001); Architektur folgt (G2).
- **Technischer Inhalt:** Softwareanforderungen SWR-CORE-015, SWR-CORE-016 (`requirements/software.yaml`); Zerlegung in Tasks (P4, 2026-12-16): TASK-027.
- **Abgrenzung:** nur Ausbaustufe 1, keine Werkzeuge.
- **Abhängigkeiten / Risiken:** G1 und G2 freigegeben (2026-12-16); Reihenfolge über `depends_on` der Tasks.

## Akzeptanzkriterien
- [ ] SWR-CORE-015: Mit Fake-Modell wird je Anfrage aus Tokenverbrauch und Preistabelle berechnet (Abweichung ≤ 1 % vom Sollwert) und als Schätzung markiert; in Stufe 1 ist kein Admin- oder Organisationsschlüssel nötig; Summen stimmen nach Tages- und Monatswechsel.
- [ ] SWR-CORE-016: Bei 80 % genau eine Warnung je Monat; bei 10,01 USD Tageskosten genau eine Tageswarnung als Banner, weitere Aufrufe gehen durch; bei 100 % mit konfigurierter Alternative gehen Aufrufe an den Alternativ-Adapter (Fake) und die Statusleiste zeigt ihn; ohne Alternative zählt der Fake-Adapter 0 Aufrufe; Befehle funktionieren; ab dem Stichtag wieder Claude.

## Auswirkungsanalyse
Teil von EPIC-002 (Stufe 1).

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
