---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-001
type: TASK                   # EPIC | STORY | TASK | BUG | SPIKE
title: "Bootstrap: MSDP-Projekt einrichten"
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
  trigger: "Projektstart"       # Auslöser/Quelle (z. B. DEC-007, RM-003, FND-017)
  summary: "Prozess, Profil, Tickets, ci/local, Git-Hooks und Repository für Jarvis einrichten (P1)"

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
  - { ts: 2026-12-16T15:31:50Z, by: R1, event: created, to: implementation }
  - { ts: 2026-12-16T15:56:38Z, by: PO, event: status, to: done, note: "G0 freigegeben" }
---

## Beschreibung
- **Ziel:** Jarvis ist als MSDP-Projekt der Stufe M eingerichtet und bereit für Gate G0.
- **Ausgangslage:** Idee, Anforderungen (`docs/requirements.md`) und Konzept (`docs/discovery/konzept.md`) liegen abgestimmt vor; kein Code, kein Repository.
- **Technischer Inhalt:** `process/` (Kopie MSDP 2.30.0, nicht versioniert), `process-profile.yaml` (Stufe M, agent-system + desktop, GitHub, 5 USD je Ticket, Timebox 2027-01-31), `PROJECT_CONTEXT.md`, `AGENTS.md`, `CLAUDE.md`, `docs/projekt-status.md`, `docs/projekt-beschreibung.md`, `docs/discovery/goal.md`, `tickets/` mit `_config/`, `ci/local` mit Secret-Scan, `.githooks/`, `.gitignore`, `.env.example`, `git init` (Branch `main`).
- **Abgrenzung:** kein Produktivcode, keine Architekturentscheidung (P3), keine CI-Pipeline ohne Zustimmung.
- **Abhängigkeiten / Risiken:** GitHub-Remote und Aktivieren der Git-Hooks macht der Mensch; gitleaks, pytest und ruff sind noch nicht installiert.

## Akzeptanzkriterien
- [x] Alle Dateien des Kernsatzes Stufe M vorhanden (`process/docs/09`)
- [x] `process-profile.yaml` ohne offene TODO-Pflichtfelder
- [x] Selbsttest: `ci/local` grün; absichtlich roter Test macht `ci/local` rot; Testgeheimnis wird vom Secret-Scan erkannt
- [x] `.env` ist von Git ausgeschlossen
- [x] Erster Commit „TASK-001 Bootstrap“ auf `main`
- [x] G0 vom PO freigegeben (`project.g0`)

## Task-Zyklus (nur TASK)
- [x] a Implementierung
- [ ] b Tests neu (aus SWR entworfen, `@verifies`) – entfällt, kein Produktivcode
- [x] c Gesamte Regressionssuite grün
- [x] d Commit mit Ticketnachricht, Status aktualisiert

## Auswirkungsanalyse
Nur Prozess- und Projektdateien. Risiko: Geheimnis im Repository → `.gitignore`, Secret-Scan in `ci/local` und pre-commit.

## Notizen & Entscheidungen
- 2026-12-16 R1: Entscheidungsinterview (B1): Profile agent-system + desktop, GitHub privat, Stufe 1 bis 2027-01-31, autarke Läufe 5 USD je Ticket; PO und Tech Lead: Stefan Trinkert.
- 2026-12-16 R1: Selbsttest Stufe M bestanden (pytest 9.2 / ruff 0.17 aus temporärer Umgebung): `ci/local` ohne Code grün (rc 0); mit grünem Test grün (rc 0); mit absichtlich rotem Test rot (rc 1); Datei mit Test-Schlüssel `sk-ant-…` gestaged → pre-commit bricht ab (rc 1); nach Entfernen wieder grün. `.env` laut `git check-ignore` ausgeschlossen. gitleaks fehlt – `ci/tools/secret_scan.py` ersetzt ihn vorerst.
- 2026-12-16 PO: G0 freigegeben; Remote https://github.com/GithubTrink/Jarvis (privat). Tageslimits zu Beginn aus (DEC-001).
