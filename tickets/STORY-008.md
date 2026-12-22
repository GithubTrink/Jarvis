---
# ── Identifikation ─────────────────────────────────────────────
id: STORY-008
type: STORY                  # EPIC | STORY | TASK | BUG | SPIKE
title: "Anzeige mit Statusleiste und Langfassung"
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
  trigger: "requirements/system.yaml SYS-REQ-UI-001"
  summary: "Anzeige mit Statusleiste"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-UI-001]
  swr: [SWR-UI-001, SWR-UI-002, SWR-UI-003, SWR-UI-004, SWR-UI-005, SWR-UI-006, SWR-UI-007, SWR-UI-008, SWR-UI-009]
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
- **Story:** Als Creator möchte ich sehen, was Jarvis tut, und Ausführliches aufbereitet lesen, damit ich den Überblick behalte und Details nachlesen kann.
- **Ziel:** Eine rahmenlose Desktop-Anzeige zeigt dauerhaft eine Statusleiste und stellt Langfassungen, Schrittansicht und Verlauf aufbereitet dar; während Jarvis spricht, pulsiert der Ring blau (Ring statt Hintergrund, PO 2026-12-18; feste Periode, DEC-012).
- **Ausgangslage:** Anforderungen abgestimmt (`docs/requirements.md`), Spracherkennung entschieden (ARCH-001); Architektur folgt (G2).
- **Technischer Inhalt:** Softwareanforderungen SWR-UI-001, SWR-UI-002, SWR-UI-003, SWR-UI-004, SWR-UI-005, SWR-UI-006, SWR-UI-007 (`requirements/software.yaml`); Zerlegung in Tasks (P4, 2026-12-16): TASK-032, TASK-033, TASK-034.
- **Abgrenzung:** nur Ausbaustufe 1, keine Werkzeuge.
- **Abhängigkeiten / Risiken:** G1 und G2 freigegeben (2026-12-16); Reihenfolge über `depends_on` der Tasks.

## Akzeptanzkriterien
- [ ] SWR-UI-001: Fenster hat das Flag FramelessWindowHint, keine Menü- oder Werkzeugleiste, ist ein kleines Kernfenster (Ring, Zustand, Modus, Kosten; Entscheidung PO 2026-12-18, TASK-090) oben rechts auf dem per Konfiguration (anzeige.monitor) gewählten Monitor, ohne Angabe auf dem primären; Langfassung, Schritte und Zusatzinhalte öffnen in eigenen Fenstern; Absturz der Anzeige beendet den Kern nicht.
- [ ] SWR-UI-002: Jeder Zustandswechsel des Kerns erscheint ≤ 200 ms später in der Statusleiste; alle sechs Angaben sichtbar (Screenshot auf virtuellem Desktop).
- [ ] SWR-UI-003: Markdown mit allen vier Elementen wird korrekt gerendert (Screenshot-Vergleich auf virtuellem Desktop).
- [ ] SWR-UI-004: Der Ring pulsiert nur während der Sprachausgabe (Entscheidung Ring-Symbol, TASK-090); Helligkeitsänderung ≤ 3 Wechsel pro Sekunde mit weichem Übergang (Prüfung gegen WCAG 2.3.1); Pulsieren nur während der Ausgabe.
- [ ] SWR-UI-005: Bei 5 Schritten und aktuellem Schritt 3 sind 1–2 als erledigt, 3 als aktuell markiert (Screenshot).
- [ ] SWR-UI-006: „Was haben wir heute besprochen?“ öffnet den Verlauf von heute; „Zeig den Verlauf“ ohne Zeitraum löst eine Rückfrage aus.
- [ ] SWR-UI-007: Mit Debug an erscheint der erkannte Text ≤ 200 ms nach Erkennung; mit Debug aus nicht.
- [ ] SWR-UI-008: Bei einer Langfassung von drei Bildschirmseiten verschiebt „weiter runter“ um eine Seite, am Ende bleibt die Position stehen; das Fake-Modell zählt 0 Aufrufe.
- [ ] SWR-UI-009: Ein Banner erscheint ≤ 200 ms nach der Meldung des Kerns und verschwindet nach 60 s (simulierte Uhr); die Statusleiste zeigt den Zustand weiter.

## Auswirkungsanalyse
Teil von EPIC-002 (Stufe 1).

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
