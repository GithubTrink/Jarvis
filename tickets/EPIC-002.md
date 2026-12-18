---
# ── Identifikation ─────────────────────────────────────────────
id: EPIC-002
type: EPIC                   # EPIC | STORY | TASK | BUG | SPIKE
title: "Ausbaustufe 1 – Unterhaltung"
level: B
parent: null                   # übergeordnetes Ticket
depends_on: []                 # Voraussetzungen [ID, …]: msdp next wählt das Ticket erst, wenn alle done/cancelled sind
sprint: null                   # leer bei Kanban
release: "0.1.0"                  # "X.Y.Z" – Release, dem das Ticket zugeordnet ist (Bug: beim Abschluss automatisch, docs/02 P8)
timebox_days: null             # nur SPIKE

# ── Status & Zuständigkeit ─────────────────────────────────────
status: ready                  # Spalten-ID (docs/05 §2 „Board-Spalten“; Stufe L: tickets/_config/board.yaml)
owner: PO                     # aktuell zuständige Rolle oder Person
priority: null                 # 1 = höchste, gesetzt durch PO
estimate: null                 # Einheit laut workflow.estimation
blocked: null                  # { reason: "...", waiting_for: PO } oder null
loop_count: 0                  # Rückweisungen am aktuellen Gate

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature          # new_feature | defect | improvement | refactoring |
                               # technical_debt | security | regulatory | process
  trigger: "docs/discovery/goal.md"# Auslöser/Quelle (z. B. DEC-007, RM-003, FND-017)
  summary: "Sprachdialog ohne Werkzeuge mit Anzeige, Statusleiste und Antwortmodi"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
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
  security_relevant: true      # true → G2 mit R10, Threat-Model-Update prüfen
  compatibility: ""
  affected_tickets: []

# ── Gate-Ergebnisse ────────────────────────────────────────────
gates:                         # je Gate: { result: passed|failed|skipped, date, by, ref }
  G1: { result: passed, date: 2026-12-16, by: PO, ref: requirements/system.yaml + software.yaml (approved) }
  G2: { result: passed, date: 2026-12-16, by: PO, ref: docs/architecture.md, ARCH-001..009, docs/reviews/REVIEW-2026-12-16-security-g2.md (R10 bestätigt mit Auflagen A-1..A-9) }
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
  - { ts: 2026-12-16T15:31:50Z, by: R1, event: created, to: backlog }
  - { ts: 2026-12-16T16:08:48Z, by: PO, event: status, to: ready }
---

## Beschreibung
- **Ziel:** Jarvis kann sich nach dem Start unterhalten – ohne Werkzeuge – und ist bis 2027-01-31 im täglichen Einsatz.
- **Ausgangslage:** Konzept abgestimmt, Architektur (P3) und Roadmap (P4) stehen noch aus.
- **Technischer Inhalt:** Sprachkette (Echo-Unterdrückung, VAD, STT, TTS), Orchestrator (Haiku) mit Modell-Adapter, drei Antwortmodi, Anzeige-App (PySide6) mit Statusleiste und Kostenanzeige, Gedächtnis (MEMORY.md, Nutzerprofil, Tageszusammenfassung, Sicherung), Aufräumen nach 10 Minuten Pause.
- **Abgrenzung:** keine Werkzeuge, keine Suche nach Bedeutung, keine Rechteprüfung (Stufe 2 ff.).
- **Abhängigkeiten / Risiken:** SPIKE-003 (Spracherkennung und Echo) vor der Architektur.

## Akzeptanzkriterien
- [ ] Erfolgskriterien 1–9 aus `docs/discovery/goal.md` erfüllt

## Auswirkungsanalyse
Grundlage aller weiteren Stufen.

## Notizen & Entscheidungen
- Stories folgen in P4 (Roadmap) nach Architektur und Spike.
- 2026-12-16 PO: freigegeben (backlog → ready).
