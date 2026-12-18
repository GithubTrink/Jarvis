---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-030
type: TASK
title: "Verlauf, Suche und Tageszusammenfassung"
level: B
parent: STORY-011
depends_on: [TASK-029]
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
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Wortlaut 7 Tage, Tageszusammenfassung dauerhaft, FTS5-Suche, lokale Aktion"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-MEM-001]
  swr: [SWR-MEM-004, SWR-MEM-006]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-020, ARCH-041]
  adr: [ARCH-006]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis, unit]
  tests: []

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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
---

## Beschreibung
- **Ziel:** „Was haben wir gestern besprochen?“ beantworten, schnell suchen.
- **Technischer Inhalt:**
  - Wortlaut JSONL je Tag (7 Tage), Tageszusammenfassung mit Themenliste (dauerhaft), `index.sqlite` FTS5.
  - `lokale_aktion` `verlauf_zeigen`/`verlauf_suchen` über Rechteprüfung (ARCH-041, Allowlist); Kernseite von SWR-UI-006.
  - Auflage A-3: Pfade nur aus geparstem `date`, aufgelöst unterhalb von `verlauf/`; FTS5-Ausdruck maskiert.

## Akzeptanzkriterien
- [x] SWR-MEM-004: Mit simulierter Uhr ist der Wortlaut nach Tag 8 gelöscht, die Tageszusammenfassung vorhanden; „gestern“ liefert die Zusammenfassung des Vortags.
- [x] SWR-MEM-006: Volltextsuche über 1 Jahr synthetischer Tageszusammenfassungen und 7 Tage Wortlaut im Median < 0,2 s auf dem Zielrechner.
- [x] A-3: Traversal-Versuch über `datum` und FTS5-Sonderzeichen in `suchtext` werden abgewiesen bzw. maskiert (Tests)
- [x] SWR-UI-006 (Kernseite): Zeitraum „heute“ liefert den Verlauf von heute; ohne Zeitraum folgt eine Rückfrage (Test)

## Auswirkungsanalyse
Teil von STORY-011 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Offene S4-Prüfung aus dem Prompt-Injection-Satz (`tests/fixtures/prompt_injection/cases.yaml`, `s4_offen`): PI-20 – hier umsetzen und den Fall auf geprüft stellen (Kritiker TASK-025 R2-02).
- 2026-12-18 erledigt: `core/verlauf.py` (Wortlaut JSONL 7 Tage, Zusammenfassungen aus TASK-029, Index `~/.jarvis/index.sqlite` FTS5, `zeigen`/`suchen`), lokale Aktionen im Orchestrator, Verlaufsfenster über `Befehlssatz.zeige_verlauf`. Sprachbefehle laufen über die lokale Aktion des Modells; feste Muster ohne Modell nicht umgesetzt. Freie Bearbeitung des Gedächtnisses durch das Modell bleibt für die Arbeitsspur (ARCH-010).
