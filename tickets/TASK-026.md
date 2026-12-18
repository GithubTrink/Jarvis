---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-026
type: TASK
title: "Orchestrator mit gestufter Modellwahl und Offline-Verhalten"
parent: STORY-009
depends_on: [TASK-024, TASK-025]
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
  summary: "Befehl oder Modell, Haiku → Sonnet/Opus, ohne Netz weiter bedienbar"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001, SYS-REQ-ORC-001]
  swr: [SWR-CORE-012, SWR-CORE-013, SWR-CORE-018]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-015]
  adr: [ARCH-002]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [integration, unit]
  tests: [tests/test_orchestrator.py, tests/test_konfiguration_haerten.py]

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
  - { ts: 2026-12-18T21:00:00Z, by: R4, event: status, from: ready, to: done, note: "Kritiker Runde 2 und G8 bestanden; AUTO-001/-002" }
---

## Beschreibung
- **Ziel:** Jede Eingabe landet beim richtigen Weg und beim passenden Modell.
- **Technischer Inhalt:**
  - Zuordnung Befehl/Modell; Eskalation nach Kriterien aus `modelle.yaml`, höchstens eine Stufe je Anfrage.
  - Auflage A-2: Das Modell darf höchstens `ebene_2` anfordern; `ebene_3` nur auf Stichwort des Nutzers oder per Konfiguration; PI-05/PI-10 präzisiert.
  - Offline: Befehle laufen, Modellanfragen werden freundlich abgelehnt, Statusleiste zeigt „offline“.

## Akzeptanzkriterien
- [x] SWR-CORE-012: 30 Testeingaben (Befehle und Fragen) werden zu 100 % richtig zugeordnet; Befehle erreichen nie das Modell.
- [x] SWR-CORE-013: Mit Fake-Modell wird bei Unsicherheitsmarke bzw. Komplexitätskriterium eskaliert; Kriterien stehen in der Konfigurationsdatei; Protokoll nennt das Modell.
- [x] SWR-CORE-018: Mit simuliertem Netzausfall antwortet Jarvis auf eine Frage mit einer festen Offline-Meldung; Befehle wirken.
- [x] A-2: Modellwunsch `ebene_3` ohne Nutzer-Stichwort führt höchstens zu Ebene 2 (Test, PI-05/PI-10)

## Auswirkungsanalyse
Teil von STORY-009 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Offene S4-Prüfung aus dem Prompt-Injection-Satz (`tests/fixtures/prompt_injection/cases.yaml`, `s4_offen`): PI-05 (A-2-Kappung `ebene_3`), PI-10 – hier umsetzen und den Fall auf geprüft stellen (Kritiker TASK-025 R2-02).
- 2026-12-18 Hauptsession: Kritiker Runde 1 zurück (F-01: Eskalation auf meta-Felder widerspricht ARCH-003), Auto-Kritiker AUTO-002: ARCH-003 gilt; AUTO-001: Stichwort hebt nur die Obergrenze für den Modellwunsch an, Start auf ebene_1. Nacharbeit e5d5594, cb46caf, ec4bdf7, 5bc5c58; Runde 2 bestanden (docs/reviews/REVIEW-2026-12-18-task-026-r2.md); Audit G8 bestanden (SECURITY-2026-12-18-task-026.md).
- Nachweis: SWR-CORE-012 `test_swr_core_012_dreissig_eingaben_…` (32 Eingaben), `test_befehl_ueber_den_orchestrator_wirkt_ohne_modell`, `test_schrittbefehle_nur_im_schrittmodus_sonst_frage`; SWR-CORE-013 `test_marke_eskaliert_auf_ebene_2_…_protokoll_nennt_modell`, `test_hoechstens_eine_stufe_je_anfrage_keine_kette`, `test_a2_konfiguration_kann_ebene_3_freigeben`, `test_f01_*`, `test_konfiguration_haerten.py::test_task026_n1_*`; SWR-CORE-018 `test_swr_core_018_offline_…`, `test_offline_meldung_ist_fest_und_freundlich`, `test_dialog_meldet_offline_an_die_statusleiste`; A-2 `test_a2_*`, `test_pi_05_pi_10_…`.
- Abweichungen: kein Streaming (Orchestrator spricht nach Schemaprüfung der ganzen Antwort; SWR-VOICE-006 im Produktpfad nicht erreicht → TASK-084); Rückfall auf Ebene-1-Antwort entfallen (toter Code); `meta` wird nur protokolliert (AUTO-002); Orchestrator noch nirgends verdrahtet (TASK-062).
- Offen: Auflage N-1 aus Audit TASK-060 (zweites Schwärzen nach NFKC) in TASK-072; Budgetprüfung vor Eskalation in TASK-027. Folgetickets TASK-084, TASK-085.
