---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-089
type: TASK
title: "Aufräumen nach REVIEW-2026-12-18-aufblaehung (B-1 bis B-8)"
parent: STORY-008
depends_on: [TASK-088]
sprint: null
release: "0.1.0"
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
  trigger: "PO 2026-12-18: alle Befunde des Reviews strikt umsetzen, bevor es weitergeht"
  summary: "Prototyp verschlanken, Dialogverlauf ans Modell, Schichten trennen"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
  adr: []
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [unit]
  tests: [tests/test_orchestrator.py]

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
  - { ts: 2026-12-18T15:00:00Z, by: PO, event: created, to: implementation, note: "PO: Befunde strikt umsetzen; Freigabe für Löschen von Tests zu entfallendem Code, Profil-/process-Änderung, IPC bleibt ohne Härtung" }
---

## Beschreibung
- **Ziel:** Alle Befunde aus `docs/reviews/REVIEW-2026-12-18-aufblaehung.md` umsetzen (B-1 bis B-8), Reihenfolge laut Abschnitt 5.
- **Entscheidungen PO (2026-12-18):** Befugnis, `process/` und das Profil zu ändern; IPC-Trennung bleibt, aber ohne Härtung; Tests zu entfallendem Code werden mit ihm gelöscht (Härtungs- und Injektionsmaterial wird für Stufe 2 unter `docs/stufe2/` aufgehoben).

## Akzeptanzkriterien
- [x] B-1 Dialogverlauf geht als Nachrichtenliste ans Modell.
- [x] B-4 Unbenutztes gelöscht (Uhr-Tageswechsel, Vosk, VorabErkennung, ungelesene Konfiguration, leere Pakete), Testhilfen nach tests/fakes.py und tests/hilfen.py, Schemas nur im Paket.
- [x] B-2 Härtung auf das Nötige zurückgebaut (Schwärzung, Absicherungs-Hooks, Prompt-Maskierung, IPC-Härtung, Netzsperre der Anzeige, Härtungstests); Material für Stufe 2 unter docs/stufe2/.
- [ ] B-5 Kern kennt kein Audio; `app.py` geteilt; ein Protokollweg.
- [x] B-6 IPC bleibt, ohne Schemaprüfung und Härtung.
- [ ] B-7 Wenige Tests an Nahtstellen, Abdeckungsschwelle ausgesetzt.
- [ ] B-3 Ticketverweise aus dem Quelltext entfernt, Prozessstufe gesenkt.
- [ ] B-8 Aufräumen.

## Notizen & Entscheidungen
