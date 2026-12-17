---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-004
type: TASK                   # EPIC | STORY | TASK | BUG | SPIKE
title: "CI-Pipeline für GitHub Actions einrichten"
parent: null                   # übergeordnetes Ticket
depends_on: []                 # Voraussetzungen [ID, …]: msdp next wählt das Ticket erst, wenn alle done/cancelled sind
sprint: null                   # leer bei Kanban
release: "0.1.0"                  # "X.Y.Z" – Release, dem das Ticket zugeordnet ist (Bug: beim Abschluss automatisch, docs/02 P8)
timebox_days: null             # nur SPIKE

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done                   # Spalten-ID (docs/05 §2 „Board-Spalten“; Stufe L: tickets/_config/board.yaml)
owner: R1                     # aktuell zuständige Rolle oder Person
priority: null                 # 1 = höchste, gesetzt durch PO
estimate: null                 # Einheit laut workflow.estimation
blocked: null                  # { reason: "...", waiting_for: PO } oder null
loop_count: 0                  # Rückweisungen am aktuellen Gate

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: process              # new_feature | defect | improvement | refactoring |
                               # technical_debt | security | regulatory | process
  trigger: "msdp ci, Zustimmung PO 2026-12-16"       # Auslöser/Quelle (z. B. DEC-007, RM-003, FND-017)
  summary: "Pipeline mit secrets, verify und workitem (docs/10 §3a)"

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
  methods: [review]              # unit | integration | e2e | review | analysis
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
  - { ts: 2026-12-16T16:02:43Z, by: R1, event: created, to: implementation }
  - { ts: 2026-12-16T16:02:43Z, by: R1, event: status, to: done }
---

## Beschreibung
- **Ziel:** Jedes Push auf `main` und jeder Pull Request läuft durch Secret-Scan und `ci/local`; Pull Requests prüfen die Ticket-ID.
- **Ausgangslage:** Remote `GithubTrink/Jarvis` (privat) ohne Pipeline; `msdp ci` schlug secrets, verify, reports, workitem, release vor.
- **Technischer Inhalt:** `.github/workflows/ci.yml` per `msdp ci write --only secrets,verify,workitem`; `ci.pipeline: aktiv` im Profil.
- **Abgrenzung:** reports und release erst, wenn es Code und Releases gibt.
- **Abhängigkeiten / Risiken:** gitleaks-action ist für private Konten ohne Lizenz nutzbar.

## Akzeptanzkriterien
- [x] Pipeline enthält secrets, verify und workitem
- [x] `ci.pipeline: aktiv` in `process-profile.yaml`
- [ ] Erster Lauf auf GitHub grün (nach dem Push prüfen)

## Task-Zyklus (nur TASK)
- [x] a Implementierung
- [ ] b Tests neu – entfällt, kein Produktivcode
- [x] c Gesamte Regressionssuite grün
- [x] d Commit mit Ticketnachricht, Status aktualisiert

## Auswirkungsanalyse
Nur CI-Konfiguration; keine Geheimnisse nötig (GITHUB_TOKEN stellt GitHub).

## Notizen & Entscheidungen
- 2026-12-16 PO: Pipeline mit secrets, verify und workitem freigegeben.
