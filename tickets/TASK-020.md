---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-020
type: TASK
title: "Audioeingang mit VAD und Echo-Prüfung"
parent: STORY-005
depends_on: [TASK-016]
sprint: null
release: null
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: implementation
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Echo-bereinigte Quelle lesen, Äußerungen ausschneiden"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-001, SWR-VOICE-003, SWR-VOICE-008]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-010]
  adr: [ARCH-001, ARCH-009]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis, e2e, integration]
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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-17T19:40:00Z, by: R4, event: status, from: ready, to: implementation, note: "parallel in eigener Worktree" }
---

## Beschreibung
- **Ziel:** Dauerhaftes Zuhören auf der echo-bereinigten PipeWire-Quelle, ohne sich selbst zu hören.
- **Technischer Inhalt:**
  - sounddevice-Thread, 16 kHz mono, 32-ms-Blöcke; Silero-VAD (onnxruntime); Äußerungen mit Vor- und Nachlauf ausschneiden (Werte aus SPIKE-014).
  - Startprüfung: `module-echo-cancel` geladen und Quelle vorhanden, sonst kein Zuhören und Meldung (fail-closed).
  - Pegel 10 Hz für die Anzeige.
  - Debug-Audio nur bei Debug an, nie im Mute, Löschung nach 24 h und bei „Debug aus“.
- **Prüfdaten:** aufgezeichnete Dateien, kein Live-Mikrofon in Tests.

## Akzeptanzkriterien
- [ ] SWR-VOICE-001: Nach dem Start wird eine aufgezeichnete Äußerung ohne vorheriges Schlüsselwort als Eingabe an den Orchestrator übergeben (10/10 Testdateien).
- [ ] SWR-VOICE-003: Im Echo-Test (Jarvis spricht 13 s, User still) nach der Einschwingzeit von 2 s weder eine erkannte Äußerung noch eine Auslösung der Sprachaktivitätserkennung (keine Selbstunterbrechung) in ≥ 9 von 10 Läufen.
- [ ] SWR-VOICE-008: Nach einem Dialog von 10 Äußerungen ohne Debugmodus existiert unter dem Datenverzeichnis keine Audiodatei; mit Debugmodus schon, außer für Äußerungen im Mute; mit simulierter Uhr sind Debug-Dateien nach 24 h und nach „Debug aus“ gelöscht.

## Auswirkungsanalyse
Teil von STORY-005 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-16 (SPIKE-041): Nachlauf 300 ms; Pausenbeginn als eigenes Ereignis melden (Start des Schlussdurchlaufs). Bericht `docs/spikes/SPIKE-041-bericht.md`.
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Umsetzung parallel in eigener Git-Worktree (Wunsch PO); Zusammenführen, Kritiker und Abschluss in der Hauptsitzung.
