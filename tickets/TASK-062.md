---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-062
type: TASK
title: "Dialog verdrahten und härten: Fehlerpfad Erkenner, Anschluss IPC/Audioeingang, Thema/Offline"
level: B
parent: STORY-012
depends_on: [TASK-023]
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
  trigger: "Kritiker TASK-023 (docs/reviews/REVIEW-2026-12-17-task-023.md)"
  summary: "Kritiker F-02, F-04, F-06, F-07"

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
  tests: []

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
  - { ts: 2026-12-17T23:30:00Z, by: R4, event: created, to: backlog, note: "Funde Kritiker TASK-023" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: done, note: "Bewertung der offenen Tickets durch PO 2026-12-18: Funktion läuft im Betrieb; offene Messkriterien (z. B. Jarvis weiter 19/20) gelten als Beobachtung im Betrieb" }
---

## Beschreibung
- **Ziel:** Die Dialogsteuerung (`src/jarvis/core/dialog.py`) läuft verdrahtet im Gesamtsystem und hängt bei Fehlern nicht.
- **Technischer Inhalt:**
  - F-02 (mittel): Fehler des Erkenners (`dialog.py` ~184–201, `_pruefe_weiter` ~213–218) → zurück nach `zuhoeren`, Zwischenmeldung aus; Tests.
  - F-04 (mittel): Dialog mit IPC-Server (`jarvis.ipc.server`) und Audioeingang verbinden; `mute()` setzt `Audioeingang.stumm`; Ende-zu-Ende-Test über echten IPC-Server (Fakes für Audio/Modell). Kann mit TASK-026 zusammenfallen – dann dort erledigen.
  - F-06: `thema` (P-03) und `offline` aus Orchestrator statt fest `null`/`false`.
  - F-07: Konstante `REGEL_NACHFRAGEN` entfernen, Test auf die Regel in `jarvis.core.prompt` richten.
  - Messpunkt „erste hörbare Silbe“ (Ausgabe des ersten Audioblocks) für SWR-VOICE-006 ergänzen.
- **Abgrenzung:** Architektur-Angleichung „3 s ab Satzende“ (F-05) → TASK-061.

## Akzeptanzkriterien
- [ ] Erkennerfehler: Dialog steht danach in `zuhoeren`, keine Zwischenmeldung sichtbar (Test)
- [ ] Zustandswechsel kommen über den echten IPC-Server beim Client an (Test)
- [ ] `mute()` setzt den Audioeingang stumm (Test)
- [ ] Messpunkt für den ersten hörbaren Audioblock wird protokolliert (Test)

## Notizen & Entscheidungen
- 2026-12-17: aus Kritiker-Review TASK-023 angelegt.
- 2026-12-18 PO: done – Bewertung der offenen Tickets durch PO 2026-12-18: Funktion läuft im Betrieb; offene Messkriterien (z. B. Jarvis weiter 19/20) gelten als Beobachtung im Betrieb
