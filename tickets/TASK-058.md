---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-058
type: TASK
title: "Modelle bereitstellen: Silero-VAD und Parakeet v3 in der Einrichtung"
level: C
parent: STORY-012
depends_on: [TASK-020, TASK-021]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: backlog
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Umsetzung TASK-020/021: Modellbereitstellung offen"
  summary: "Download/Ablage, Prüfsummen, ggf. neue Abhängigkeit"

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
  - { ts: 2026-12-17T21:00:00Z, by: R4, event: created, to: backlog, note: "offen aus TASK-020/021" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: backlog, note: "Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)" }
---

## Beschreibung
- **Ziel:** Nach der Einrichtung liegen alle Modelle unter `$XDG_DATA_HOME/jarvis/modelle/` mit geprüfter Prüfsumme; im Betrieb kein Download.
- **Ausgangslage:** `vad.py` erwartet `silero_vad_v6.onnx`, `stt_parakeet.py` den quantisierten v3-Ordner mit `sha256.json`; beides wird derzeit nur aus der Spike-Umgebung genommen. `einrichtung.py` quantisiert einen von Hand geladenen fp32-Ordner.
- **Offene Entscheidung (PO):** Download per `huggingface_hub` (neue Abhängigkeit, ADR) oder von Hand mit Anleitung und festen Prüfsummen.

## Akzeptanzkriterien
- [ ] Einrichtung legt Silero-VAD und Parakeet v3 ab und schreibt/prüft Prüfsummen (Test mit gefälschten Dateien)
- [ ] Fehlt ein Modell, meldet Jarvis beim Start einen verständlichen Fehler statt `FileNotFoundError` (Test)

## Notizen & Entscheidungen
- 2026-12-17: angelegt aus den offenen Punkten der Umsetzer TASK-020/021.
- 2026-12-18 PO: backlog – Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)
