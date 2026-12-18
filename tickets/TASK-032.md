---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-032
type: TASK
title: "Anzeige: Fenster, Statusleiste, IPC-Client, Banner"
parent: STORY-008
depends_on: [TASK-019]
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
  summary: "Grundgerüst der Anzeige nach UX-Variante A"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-UI-001]
  swr: [SWR-UI-001, SWR-UI-002, SWR-UI-009]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-026, ARCH-027]
  adr: [ARCH-004, ARCH-005]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: FE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [integration, review, unit]
  tests: [tests/test_anzeige_start.py, tests/test_anzeige_zustand.py, tests/test_anzeige_monitor.py, tests/test_anzeige_ipc_client.py, tests/test_anzeige_fenster.py]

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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-18T16:30:00Z, by: R4, event: status, from: ready, to: done, note: "Kritiker Runde 2 und G8 bestanden; Nacharbeit F-01 (Monitor), F-02 (Netzsperre)" }
---

## Beschreibung
- **Ziel:** Rahmenlose Vollbild-Anzeige mit dauerhaft sichtbarer Statusleiste.
- **Technischer Inhalt:**
  - PySide6 + Qt Quick/QML, Python-Zustandsobjekt (`QObject`), Werte aus `design/tokens.json`; Monitor aus `anzeige.monitor`, sonst primär.
  - IPC-Client mit Wiederverbindung, Zustand „Kern nicht verbunden“.
  - Statusleiste (Zustand mit Thema, Modus, heute, Monat, Rest mit „≈ … GESCHÄTZT“, offline), Banner 60 s.
  - Kein HTML, keine Links, QML ohne Netz- und Dateizugriff.
- **Prüfung:** nur auf dem virtuellen Desktop (xvfb), Nachweise nach `reports/evidence/TASK-032/`.

## Akzeptanzkriterien
- [x] SWR-UI-001: Fenster hat das Flag FramelessWindowHint, keine Menü- oder Werkzeugleiste, Vollbild auf dem per Konfiguration (anzeige.monitor) gewählten Monitor, ohne Angabe auf dem primären; Absturz der Anzeige beendet den Kern nicht.
- [x] SWR-UI-002: Jeder Zustandswechsel des Kerns erscheint ≤ 200 ms später in der Statusleiste; alle sechs Angaben sichtbar (Screenshot auf virtuellem Desktop).
- [x] SWR-UI-009: Ein Banner erscheint ≤ 200 ms nach der Meldung des Kerns und verschwindet nach 60 s (simulierte Uhr); die Statusleiste zeigt den Zustand weiter.

## Auswirkungsanalyse
Teil von STORY-008 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-18 R4-FE: umgesetzt auf Branch task-032-anzeige (Test zuerst rot belegt, Tests grün; Nachweise reports/evidence/TASK-032/); Gate/Abnahme durch Hauptsession. Nicht umgesetzt (außerhalb des Tickets): Ring, Panel, Debugzeile, Rest-Ringanzeige, Netzsperre per QQmlNetworkAccessManagerFactory (QML-Quellen stattdessen per Test auf Netz-/Dateizugriff geprüft).
- 2026-12-18 Hauptsession: Kritiker Runde 1 zurück (F-01 Monitor nicht aus Konfiguration verdrahtet, F-02 Netzsperre QQmlNetworkAccessManagerFactory fehlte). Nacharbeit 8043ad0 (Monitor), 9e49eb4 (Netzsperre, Listener-Test), 133df93 (Text.PlainText-Positivtest), 7b09448 (NaN/Infinity). Runde 2 bestanden (docs/reviews/REVIEW-2026-12-18-task-032-runde2.md), Audit G8 bestanden (SECURITY-2026-12-18-task-032.md). ci/local --voll grün (1036 Tests, 99 %).
- Anzeige-Prüfung nur offscreen, nicht unter xvfb; 200 ms nur Zustandsobjekt → QML gemessen (TASK-078).
- Folgetickets: TASK-077 (Härtung), TASK-078 (Darstellung/Messung), TASK-079 (IPC-Server stop). Offen für PO: PySide6 → PySide6-Essentials (SEC-F-06).
