---
# ── Identifikation ─────────────────────────────────────────────
id: STORY-007
type: STORY                  # EPIC | STORY | TASK | BUG | SPIKE
title: "Jarvis per Befehl steuern"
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
  trigger: "requirements/system.yaml SYS-REQ-DLG-003"
  summary: "Sprachbefehle"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-003]
  swr: [SWR-CORE-007, SWR-CORE-008, SWR-CORE-009, SWR-CORE-010, SWR-CORE-011]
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
- **Story:** Als Creator möchte ich Jarvis mit festen Sprachbefehlen steuern (Mute, Stopp, Hilfe …), damit ich ihn sofort und ohne Modellkosten kontrollieren kann.
- **Ziel:** Jarvis versteht feste Befehle (Mute, Jarvis weiter, Stopp, Wiederholen, Lauter, Leiser, Zurück, Anzeige schließen, Debug an/aus, Hilfe sowie die Schrittbefehle) und führt sie ohne Sprachmodell aus.
- **Ausgangslage:** Anforderungen abgestimmt (`docs/requirements.md`), Spracherkennung entschieden (ARCH-001); Architektur folgt (G2).
- **Technischer Inhalt:** Softwareanforderungen SWR-CORE-007, SWR-CORE-008, SWR-CORE-009, SWR-CORE-010, SWR-CORE-011 (`requirements/software.yaml`); Zerlegung in Tasks (P4, 2026-12-16): TASK-024.
- **Abgrenzung:** nur Ausbaustufe 1, keine Werkzeuge.
- **Abhängigkeiten / Risiken:** G1 und G2 freigegeben (2026-12-16); Reihenfolge über `depends_on` der Tasks.

## Akzeptanzkriterien
- [ ] SWR-CORE-007: Alle Befehle der Befehlsliste funktionieren mit getrenntem Netz und ohne Modellaufruf; Wirkung ≤ 0,5 s nachdem die Erkennung den Befehl geliefert hat (Bezugspunkt ist das Erkennungsergebnis, nicht das Satzende).
- [ ] SWR-CORE-008: Im Mute werden 10 andere Äußerungen ignoriert und keine Audiodaten an Modell oder Cloud gegeben; „Jarvis weiter“ wird in ≥ 19 von 20 Aufnahmen erkannt; Statusleiste zeigt „Mute“.
- [ ] SWR-CORE-009: Nach „Jarvis stopp“ endet die Ausgabe ≤ 0,5 s; eine laufende Anfrage an das Fake-Modell wird abgebrochen, ihre Antwort nicht mehr ausgegeben; „Stopp“ allein oder „Wann muss ich stoppen?“ löst den Befehl nicht aus; eine kurze Äußerung aus der konfigurierbaren Liste („Stopp“, „Halt“, „Moment“) direkt nach einer Unterbrechung führt zu keinem Modellaufruf.
- [ ] SWR-CORE-010: Je Befehl ein Test mit erwarteter Wirkung; „Hilfe“ zeigt alle Befehle auf der Anzeige; kein Befehl beendet den Prozess.
- [ ] SWR-CORE-011: Je Schrittbefehl ein Test auf einer Anleitung mit 5 Schritten (aktueller Schritt, Ausgabe, Anzeige).

## Auswirkungsanalyse
Teil von EPIC-002 (Stufe 1).

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
