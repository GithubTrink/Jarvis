---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-047
type: TASK
title: "Konfiguration härten: Wertebereiche, YAML-Aliase, Geheimnis-Muster"
parent: STORY-012
depends_on: [TASK-016]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Kritiker-Review TASK-016 (docs/reviews/REVIEW-2026-12-17-task-016.md)"
  summary: "Funde F-01, F-02, F-03, F-07 aus dem Review TASK-016"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-CORE-019]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-023, ARCH-028]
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
  tests: [tests/test_konfiguration_haerten.py]

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: medium
  safety_relevant: false
  security_relevant: true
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
  - { ts: 2026-12-17T16:40:00Z, by: R4, event: created, to: backlog, note: "Fund Kritiker TASK-016" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T19:00:00Z, by: R4, event: status, from: ready, to: done, note: "Kritiker G4/G7 bestanden; Commit 2551c9a" }
---

## Beschreibung
- **Ziel:** Ungültige Werte in Nutzerdateien führen zu Warnung und Standardwert statt zu falschem Verhalten oder Absturz (ARCH-008).
- **Technischer Inhalt:**
  - F-01: Beträge und Prozente nur endlich und ≥ 0 (`budget_usd: .nan` bisher angenommen → Budgetsperre greift nie).
  - F-02: `budget.stichtag` nur 1–28 (sonst später ValueError der Uhr beim Start).
  - F-03: rekursive Aliase / Alias-Bomben abfangen (RecursionError, Hängen) → Datei ignorieren.
  - F-07: Geheimnis-Muster um `private_key`, `*_key` von Anbietern erweitern; leere Befehlslisten und Verweise auf unbekannte Ebenen (eskalation, hintergrund) als ungültig; Obergrenze für PyYAML (`<7`).
- **Abgrenzung:** keine neuen Konfigurationsschlüssel.

## Akzeptanzkriterien
- [x] `budget_usd: .nan`, negative Beträge und Prozente > 1000 werden mit Warnung abgelehnt (Test)
- [x] `stichtag: 31` wird mit Warnung abgelehnt, Standard 11 gilt (Test)
- [x] Datei mit rekursivem Alias bzw. Alias-Bombe wird binnen 1 s ignoriert, Jarvis startet (Test)
- [x] `private_key`, leere `woerter` und Verweis auf unbekannte Ebene führen zu Warnung (Test)

## Notizen & Entscheidungen
- 2026-12-17: aus Review TASK-016 angelegt.
- 2026-12-18: umgesetzt (src/jarvis/config/laden.py: Lader _OhneAlias lehnt alle YAML-Aliase ab, Wertebereiche, Geheimnis-Muster _key). Kritiker bestanden (docs/reviews/REVIEW-2026-12-18-task-047.md). Folgeticket TASK-082 (F-01 _key zu breit, F-02, F-03, F-05).
