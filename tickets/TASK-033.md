---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-033
type: TASK
title: "Anzeige: Langfassung, Schrittansicht, Zusatzfenster, Debug, Scrollen"
level: B
parent: STORY-008
depends_on: [TASK-032, TASK-024]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R4-FE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Inhalte der Anzeige"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-UI-001]
  swr: [SWR-UI-003, SWR-UI-005, SWR-UI-006, SWR-UI-007, SWR-UI-008]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-026]
  adr: [ARCH-004]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: FE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [integration, unit]
  tests: [tests/test_anzeige_markdown.py, tests/test_anzeige_inhalt.py, tests/test_anzeige_inhalt_fenster.py, tests/test_anzeige_start.py]

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: low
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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-18T12:00:00Z, by: R2, event: status, from: in-arbeit, to: blocked, note: "Merge; SWR-UI-003/-005/-007/-008 erfüllt; SWR-UI-006 wartet auf PO (Formulierung)" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: blocked, to: done, note: "SWR-UI-006 auf die Anzeigeseite umformuliert, Sprachbefehle in TASK-030" }
---

## Beschreibung
- **Ziel:** Ausführliches gut lesbar darstellen.
- **Technischer Inhalt:** Markdown-Aufbereitung im Python-Teil (Überschriften, Listen, Tabellen, Code mit Umbruch) ohne rohes HTML; Schrittansicht; Verlauf und Hilfe als Zusatzfenster über der rechten Spalte; Debugzeile in der Statusleiste; Scrollen um eine Bildschirmseite.
- **Prüfung:** xvfb, Screenshot-Vergleich, Nachweise nach `reports/evidence/TASK-033/`.

## Akzeptanzkriterien
- [x] SWR-UI-003: Markdown mit allen vier Elementen wird korrekt gerendert (Screenshot-Vergleich auf virtuellem Desktop).
- [x] SWR-UI-005: Bei 5 Schritten und aktuellem Schritt 3 sind 1–2 als erledigt, 3 als aktuell markiert (Screenshot).
- [x] SWR-UI-006 (Anzeigeseite): Das Verlaufsfenster zeigt den vom Kern gelieferten Verlauf, eine Rückfrage wird angezeigt; die Sprachbefehle dazu gehören zu TASK-030 (PO 2026-12-18, Kritiker-Empfehlung).
- [x] SWR-UI-007: Mit Debug an erscheint der erkannte Text ≤ 200 ms nach Erkennung; mit Debug aus nicht.
- [x] SWR-UI-008: Bei einer Langfassung von drei Bildschirmseiten verschiebt „weiter runter“ um eine Seite, am Ende bleibt die Position stehen; das Fake-Modell zählt 0 Aufrufe.

## Auswirkungsanalyse
Teil von STORY-008 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Offene S4-Prüfung aus dem Prompt-Injection-Satz (`tests/fixtures/prompt_injection/cases.yaml`, `s4_offen`): PI-21, PI-22, PI-23 – hier umsetzen und den Fall auf geprüft stellen (Kritiker TASK-025 R2-02).
- 2026-12-18: Umgesetzt und gemerged. Kritiker Runde 2 bestanden. Audit G8: vier Runden (SEC-F-08..15); letzte Nacharbeit (gemeinsame Grenze 400 Elemente, Liste ≤ 200, Feld ≤ 5000 Zeichen, `WrapAtWordBoundaryOrAnywhere`, `lru_cache(4096)`) ohne erneutes Audit, auf Wunsch des PO nach dem Prinzip „erst den Prototyp sehen“. Restfunde stehen nur in den Berichten unter `docs/reviews/`.
- 2026-12-18: Abweichung von ARCH-004 zugelassen: Blockmodell in Python, QML nur `Text.PlainText` (Auto-Kritiker AUTO-003, 2026-12-18).
- 2026-12-18: SWR-UI-006 bleibt offen: Das Kriterium verlangt Sprachbefehle („Was haben wir heute besprochen?“), diese Zuordnung liegt in TASK-030; hier ist nur die Anzeigeseite (Verlaufsfenster, Rückfrage-Anzeige) umgesetzt. Entscheidung des PO: Kriterium auf die Anzeigeseite umformulieren oder das Ticket bis TASK-030 offen lassen (Kritiker empfiehlt Umformulierung).
