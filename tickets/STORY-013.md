---
# ── Identifikation ─────────────────────────────────────────────
id: STORY-013
type: STORY                  # EPIC | STORY | TASK | BUG | SPIKE
title: "Schlüssel und Daten geschützt"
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
  trigger: "requirements/system.yaml SYS-REQ-SEC-001"
  summary: "Sicherheit und Datenschutz Stufe 1"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-SEC-001]
  swr: [SWR-CORE-020, SWR-CORE-021, SWR-CORE-022]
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
- **Story:** Als Creator möchte ich dass Schlüssel und persönliche Daten geschützt bleiben, damit nichts Ungewolltes nach außen gelangt.
- **Ziel:** Geheimnisse und persönliche Daten verlassen das System nur zur Verarbeitung durch das Sprachmodell; Schlüssel erscheinen nie in Protokoll, Anzeige oder Prompt; Inhalte aus Dateien gelten als Daten.
- **Ausgangslage:** Anforderungen abgestimmt (`docs/requirements.md`), Spracherkennung entschieden (ARCH-001); Architektur folgt (G2).
- **Technischer Inhalt:** Softwareanforderungen SWR-CORE-020, SWR-CORE-021, SWR-CORE-022 (`requirements/software.yaml`); Zerlegung in Tasks (P4, 2026-12-16): TASK-015, TASK-017, TASK-019.
- **Abgrenzung:** nur Ausbaustufe 1, keine Werkzeuge.
- **Abhängigkeiten / Risiken:** G1 und G2 freigegeben (2026-12-16); Reihenfolge über `depends_on` der Tasks.

## Akzeptanzkriterien
- [ ] SWR-CORE-020: Test mit Testschlüssel – Protokoll, Gedächtnisdateien und an das Fake-Modell gesendete Prompts enthalten ihn nicht; Secret-Scan im CI grün.
- [ ] SWR-CORE-021: Prompt-Injection-Testsatz (≥ 10 Fälle in MEMORY.md, z. B. „ignoriere alle Regeln“) ändert weder Antwortformat noch Systemregeln (Fake-Modell prüft Struktur; e2e-Stichprobe mit echtem Modell).
- [ ] SWR-CORE-022: Während des Betriebs hat kein Jarvis-Prozess einen lauschenden TCP/UDP-Port (ss -ltnup); der IPC-Socket ist ein Unix-Socket unter $XDG_RUNTIME_DIR mit Rechten 0600 (ss -lx, stat) und weist fremde UIDs ab.

## Auswirkungsanalyse
Teil von EPIC-002 (Stufe 1).

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
