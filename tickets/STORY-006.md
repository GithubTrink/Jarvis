---
# ── Identifikation ─────────────────────────────────────────────
id: STORY-006
type: STORY                  # EPIC | STORY | TASK | BUG | SPIKE
title: "Antworten im passenden Umfang"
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
  trigger: "requirements/system.yaml SYS-REQ-DLG-002"
  summary: "Antwortmodi kurz, Schritt für Schritt, Gespräch"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-002]
  swr: [SWR-CORE-002, SWR-CORE-003, SWR-CORE-004, SWR-CORE-005, SWR-CORE-006]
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
- **Story:** Als Creator möchte ich Antworten kurz, schrittweise oder als Gespräch bekommen, damit ich nicht mit Monologen überschüttet werde und Details nachlesen kann.
- **Ziel:** Jarvis antwortet im passenden Modus (kurz, Schritt für Schritt, Gespräch), sagt Wechsel an und lässt sich per Zuruf umstellen; jede Antwort hat einen Sprechtext und eine Langfassung für die Anzeige.
- **Ausgangslage:** Anforderungen abgestimmt (`docs/requirements.md`), Spracherkennung entschieden (ARCH-001); Architektur folgt (G2).
- **Technischer Inhalt:** Softwareanforderungen SWR-CORE-002, SWR-CORE-003, SWR-CORE-004, SWR-CORE-005, SWR-CORE-006 (`requirements/software.yaml`); Zerlegung in Tasks (P4, 2026-12-16): TASK-025.
- **Abgrenzung:** nur Ausbaustufe 1, keine Werkzeuge.
- **Abhängigkeiten / Risiken:** G1 und G2 freigegeben (2026-12-16); Reihenfolge über `depends_on` der Tasks.

## Akzeptanzkriterien
- [ ] SWR-CORE-002: Das Antwortformat wird gegen ein Schema geprüft; eine Antwort ohne einen der Teile wird verworfen und neu angefordert bzw. mit Fehlermeldung beantwortet (Fake-Modell).
- [ ] SWR-CORE-003: Sprechtexte mit mehr als 3 Sätzen werden gekürzt bzw. abgelehnt (unit); bei 20 Wissensfragen hat der Sprechtext ≤ 3 Sätze (e2e mit echtem Modell).
- [ ] SWR-CORE-004: Eine Anleitung mit 5 Schritten (Fake-Modell) wird in 5 Beiträgen gesprochen; ohne Befehl spricht Jarvis keinen weiteren Schritt.
- [ ] SWR-CORE-005: Sprechtexte über 30 s geschätzter Sprechdauer (Wörter/Rate) werden an einer Satzgrenze geteilt; nach Themenende steht der Modus wieder auf „kurz“ (Fake-Modell).
- [ ] SWR-CORE-006: Jeder Moduswechsel erzeugt eine Ansage; die drei Zurufe setzen den Modus für die nächste Antwort (unit); Statusleiste zeigt den Modus.

## Auswirkungsanalyse
Teil von EPIC-002 (Stufe 1).

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
