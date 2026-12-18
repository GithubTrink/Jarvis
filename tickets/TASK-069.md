---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-069
type: TECH
title: "Teststrategie: ci/local schnell (betroffene Tests) und --voll (Release, G9, CI)"
parent: STORY-012
depends_on: []
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: cancelled
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: po_request
  trigger: "Auftrag PO 2026-12-17: Vollaufwand nur beim Release, je Ticket ein Teil der Tests"
  summary: "Commit-Hook dauert über 14 Minuten, davon 292 s ein Referenztest"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
  adr: [ARCH-008]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [unit]
  tests:
    - tests/test_testauswahl.py

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: medium
  safety_relevant: false
  security_relevant: false
  compatibility: ""
  affected_tickets: []

# ── Gate-Ergebnisse ────────────────────────────────────────────
gates:
  G1: null
  G2: null
  G3: null
  G4: null
  G5: null
  G6: null
  G7: null
  G8: null
  G9: null

# ── Verknüpfungen ──────────────────────────────────────────────
links:
  branch: null
  merge_request: null
  handover: null
  decisions: []
  origin: null

# ── Verlauf (nur anhängen, nie ändern) ─────────────────────────
history:
  - { ts: 2026-12-17T23:59:00Z, by: PO, event: created, to: implementation, note: "Auftrag PO: Teststrategie umsetzen" }
  - { ts: 2026-12-17T23:59:00Z, by: R4, event: status, from: implementation, to: review }
---

## Beschreibung
- **Ziel:** Kurze Commit-Zeiten: je Ticket nur die betroffenen Tests, der Vollaufwand nur bei Release, G9 und in der CI-Pipeline.
- **Ausgangslage:** `ci/local` führt alle ~800 Tests mit Abdeckung und pip-audit aus (rund 14 Minuten unter Last; allein `test_stt_referenz` 292 s). Der Pre-Commit-Hook ruft `ci/local` auf.
- **Technischer Inhalt:**
  - `ci/local` (Standard, schnell): Secret-Scan, Lint, `ci/tools/testauswahl.py` wählt die betroffenen Tests, `-m "not langsam"`, keine Abdeckung, kein pip-audit.
  - `ci/local --voll` oder `CI` gesetzt (GitHub Actions): wie bisher, alle Tests inkl. „langsam“, Abdeckung, pip-audit.
  - Auswahl: Import-Graph über `src/` (transitiv), geänderte Tests, Tests die ein Skript nennen; globale Dateien (pyproject, `tests/` Hilfsdateien, `ci/`, Konfiguration/Schemas) → alle schnellen Tests; Doku/Tickets → keine.
  - `.githooks/pre-commit` und `.github/workflows/ci.yml` bleiben unverändert.
- **Abgrenzung:** Keine Schwellwerte geändert (Abdeckung ≥ 95 % gilt beim vollen Lauf); keine Tests entfernt.
- **Risiken:** Der Import-Graph sieht keine dynamischen Abhängigkeiten (Dateien, Subprozesse); dafür die Ausweichregeln (`ALLE`). Fehler fallen spätestens beim vollen Lauf auf.

## Akzeptanzkriterien
- [x] `ci/local` ohne Argument läuft schnell, `--voll` und `CI=1` voll (manuell geprüft)
- [x] Testauswahl: transitive Importe, relative Importe, globale Dateien → ALLE, Doku → KEINE, Skripte (Test)
- [ ] Release-Prüfung: `ci/local --voll` grün vor `msdp release` (PO: ab dem Release-Ticket)

## Notizen & Entscheidungen
- 2026-12-17: Umsetzung nach Auftrag des PO. Der volle Lauf ist damit Pflicht vor Release/G9; im Alltag läuft er in der GitHub-Pipeline bei jedem Push.
