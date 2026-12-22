---
# ── Identifikation ─────────────────────────────────────────────
id: STORY-011
type: STORY                  # EPIC | STORY | TASK | BUG | SPIKE
title: "Jarvis erinnert sich"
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
  trigger: "requirements/system.yaml SYS-REQ-MEM-001"
  summary: "Gedächtnis und Verlauf"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-MEM-001]
  swr: [SWR-MEM-001, SWR-MEM-002, SWR-MEM-003, SWR-MEM-004, SWR-MEM-005, SWR-MEM-006]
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
- **Story:** Als Creator möchte ich dass Jarvis sich an Gespräche und an mich erinnert, damit ich Dinge nicht wiederholen muss und frühere Gespräche abrufen kann.
- **Ziel:** Jarvis kennt den Dialogverlauf, führt ein lesbares Langzeitgedächtnis und Nutzerprofil, räumt nach 10 Minuten Pause auf, bildet Tageszusammenfassungen, bewahrt den Wortlaut 7 Tage auf und sichert nachts.
- **Ausgangslage:** Anforderungen abgestimmt (`docs/requirements.md`), Spracherkennung entschieden (ARCH-001); Architektur folgt (G2).
- **Technischer Inhalt:** Softwareanforderungen SWR-MEM-001, SWR-MEM-002, SWR-MEM-003, SWR-MEM-004, SWR-MEM-005, SWR-MEM-006 (`requirements/software.yaml`); Zerlegung in Tasks (P4, 2026-12-16): TASK-029, TASK-030, TASK-031.
- **Abgrenzung:** nur Ausbaustufe 1, keine Werkzeuge.
- **Abhängigkeiten / Risiken:** G1 und G2 freigegeben (2026-12-16); Reihenfolge über `depends_on` der Tasks.

## Akzeptanzkriterien
- [ ] SWR-MEM-001: Die zweite Anfrage an das Fake-Modell enthält Frage und Antwort der ersten; bei Überschreiten der Grenze wird verdichtet, danach liegt der Kontext unter dem Token-Budget und die letzten 4 Beiträge sind wörtlich enthalten.
- [ ] SWR-MEM-002: Eine von Hand in MEMORY.md eingetragene Tatsache ist in der nächsten Anfrage im Kontext; MEMORY.md liegt im Obsidian-Vault unter ~/.jarvis/brain/memory/ (DEC-006, PO 2026-12-19, MEM-16), das Nutzerprofil von Hand änderbar unter ~/.jarvis/memory/users/<user>.md (außerhalb des Vaults, die Gedächtnis-KI schreibt es nicht um; DEC-013).
- [ ] SWR-MEM-003: Mit simulierter Uhr läuft das Aufräumen genau einmal nach 10:00 min Pause; danach ist der Kontext kleiner, die Zusammenfassung gespeichert, der Dialog geht weiter.
- [ ] SWR-MEM-004: Mit simulierter Uhr ist der Wortlaut nach Tag 8 gelöscht, die Tageszusammenfassung vorhanden; „gestern“ liefert die Zusammenfassung des Vortags.
- [ ] SWR-MEM-005: Der Sicherungslauf kopiert memory/, die Tageszusammenfassungen (verlauf/*.md) und kosten.json (statt zustand.sqlite; Rückbau TASK-089, PO 2026-12-18; TASK-031) in ein Zielverzeichnis; die Sicherung enthält keine Datei unter verlauf/wortlaut/; Fehler stehen im Protokoll; ein fehlendes Ziel bricht Jarvis nicht ab.
- [ ] SWR-MEM-006: Volltextsuche über 1 Jahr synthetischer Tageszusammenfassungen und 7 Tage Wortlaut im Median < 0,2 s auf dem Zielrechner.

## Auswirkungsanalyse
Teil von EPIC-002 (Stufe 1).

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
