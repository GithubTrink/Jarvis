---
# ── Identifikation ─────────────────────────────────────────────
id: STORY-005
type: STORY                  # EPIC | STORY | TASK | BUG | SPIKE
title: "Mit Jarvis sprechen und ihn jederzeit unterbrechen"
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
  trigger: "requirements/system.yaml SYS-REQ-DLG-001"
  summary: "Sprachdialog ohne Aktivierungswort"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-001, SWR-VOICE-002, SWR-VOICE-003, SWR-VOICE-004, SWR-VOICE-005, SWR-VOICE-006, SWR-VOICE-007, SWR-VOICE-008, SWR-CORE-001]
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
- **Story:** Als Creator möchte ich dauerhaft mit Jarvis sprechen und ihn unterbrechen können, damit ich ohne Aktivierungswort und ohne Echo-Störungen arbeiten kann.
- **Ziel:** Nach dem Start führt Jarvis einen fortlaufenden, jederzeit unterbrechbaren Sprachdialog auf Deutsch mit englischen Fachbegriffen über Raummikrofon und Monitorlautsprecher, ohne seine eigene Stimme für eine Eingabe zu halten.
- **Ausgangslage:** Anforderungen abgestimmt (`docs/requirements.md`), Spracherkennung entschieden (ARCH-001); Architektur folgt (G2).
- **Technischer Inhalt:** Softwareanforderungen SWR-VOICE-001, SWR-VOICE-002, SWR-VOICE-003, SWR-VOICE-004, SWR-VOICE-005, SWR-VOICE-006, SWR-VOICE-007, SWR-VOICE-008, SWR-CORE-001 (`requirements/software.yaml`); Zerlegung in Tasks (P4, 2026-12-16): TASK-020, TASK-021, TASK-022, TASK-023.
- **Abgrenzung:** nur Ausbaustufe 1, keine Werkzeuge.
- **Abhängigkeiten / Risiken:** G1 und G2 freigegeben (2026-12-16); Reihenfolge über `depends_on` der Tasks.

## Akzeptanzkriterien
- [ ] SWR-VOICE-001: Nach dem Start wird eine aufgezeichnete Äußerung ohne vorheriges Schlüsselwort als Eingabe an den Orchestrator übergeben (10/10 Testdateien).
- [ ] SWR-VOICE-002: Auf dem Referenzsatz SPIKE-003/043 (50 Aufnahmen) Wortfehlerrate ohne Zahlensätze ≤ 8 % (Grenze vom PO am 2026-12-17 festgelegt; gemessen 4,1 %) und ≥ 24 von 33 Fachbegriffen erkannt.
- [ ] SWR-VOICE-003: Im Echo-Test (Jarvis spricht 13 s, User still) nach der Einschwingzeit von 2 s weder eine erkannte Äußerung noch eine Auslösung der Sprachaktivitätserkennung (keine Selbstunterbrechung) in ≥ 9 von 10 Läufen.
- [ ] SWR-VOICE-004: Beginnt in einer Aufnahme während der Ausgabe Sprache des Users, stoppt die Ausgabe ≤ 0,5 s nach Sprachbeginn (Echo-Test-Aufnahmen, 10 Läufe).
- [ ] SWR-VOICE-005: Sprachausgabe funktioniert bei getrennter Netzverbindung; die Stimme ist de_DE-thorsten (Konfiguration).
- [ ] SWR-VOICE-006: Satzende bis erste hörbare Silbe im Median < 2 s, P90 < 2,5 s über 20 einfache Anfragen (Messung mit echtem Modell, Kostenprotokoll). Zielwert vom PO am 2026-12-17 endgültig festgelegt (SPIKE-044, gemessen in SPIKE-045 – 1,41–1,45 s Median, P90 1,58 s).
- [ ] SWR-VOICE-007: Mit Fake-Modell (Verzögerung 5 s) erscheint zwischen 3,0 und 3,5 s nach Satzende die Meldung in der Anzeige; es erfolgt keine Sprachausgabe; mit der Antwort verschwindet die Meldung.
- [ ] SWR-VOICE-008: Nach einem Dialog von 10 Äußerungen ohne Debugmodus existiert unter dem Datenverzeichnis keine Audiodatei; mit Debugmodus schon, außer für Äußerungen im Mute; mit simulierter Uhr sind Debug-Dateien nach 24 h und nach „Debug aus“ gelöscht.
- [ ] SWR-CORE-001: Bei 10 mehrdeutigen Testanfragen (Testsatz) stellt Jarvis in ≥ 8 Fällen eine Rückfrage (Messung mit echtem Modell); Systemprompt enthält die Regel (Review).

## Auswirkungsanalyse
Teil von EPIC-002 (Stufe 1).

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
