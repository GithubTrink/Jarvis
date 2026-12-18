---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-048
type: TASK
title: "Echtzeituhr robust: Zeitumstellung, Fehler in Rückrufen, verpasste Tage"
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
  summary: "Fund F-04 aus dem Review TASK-016"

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
  tests:
    - tests/test_uhr.py::test_task_048_winterzeit_meldet_genau_einen_tageswechsel
    - tests/test_uhr.py::test_task_048_ausnahme_im_rueckruf_stoppt_tageswechsel_nicht
    - tests/test_uhr.py::test_task_048_sprung_ueber_den_elften_meldet_stichtag_genau_einmal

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
  - { ts: 2026-12-18T13:00:00Z, by: R4-BE, event: status, to: done, note: "Kritiker freigegeben (G4/G7); Funde F-01..F-05 als Backlog TASK-074" }
---

## Beschreibung
- **Ziel:** Tageswechsel und Stichtag im Betrieb zuverlässig (ARCH-028), auch über Zeitumstellung, Ruhezustand und fehlerhafte Rückrufe hinweg.
- **Technischer Inhalt:**
  - Mitternacht über die lokale Zeitzone (zoneinfo) statt fester Verschiebung aus `astimezone()` – sonst doppelter Tageswechsel bei Winterzeit.
  - Ausnahme in einem Rückruf wird protokolliert; Folge-Rückrufe und die nächste Planung laufen weiter.
  - Nach Ruhezustand/Neustart: verpasste Tageswechsel und Stichtage werden erkannt (letzter bekannter Tag) und einmal nachgemeldet.
- **Abgrenzung:** Nachholen von Workflows (WF-03) ist Stufe 3.

## Akzeptanzkriterien
- [x] Simulierter Wechsel auf Winterzeit (Europe/Berlin) meldet genau einen Tageswechsel (Test)
- [x] Rückruf mit Ausnahme stoppt weitere Tageswechsel nicht; Ausnahme wird protokolliert (Test)
- [x] Nach einem Sprung über den 11. (Ruhezustand) wird der Stichtag genau einmal gemeldet (Test)

## Notizen & Entscheidungen
- 2026-12-17: aus Review TASK-016 angelegt.
- 2026-12-18: umgesetzt in Branch worktree-agent-aa4bae5b293ae0c20 (EchtzeitUhr: Zone per zoneinfo, Dauer über UTC, Fehler protokolliert, letzter Tag mit Nachmeldung); Status unverändert, Kritiker/Gates offen.
- 2026-12-18 Prüfung: Kritiker freigegeben (`docs/reviews/REVIEW-2026-12-18-task-048.md`), kein Security-Audit (nicht sicherheitsrelevant). Restfunde als Backlog: TASK-074.
