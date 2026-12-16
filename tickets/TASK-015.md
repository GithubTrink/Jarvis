---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-015
type: TASK
title: "Projektgerüst und Test-Leitplanken"
parent: STORY-013
depends_on: []
sprint: null
release: null
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: ready
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: security
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Paketstruktur, Testlauf, Abdeckung und Schutz der echten Daten in Tests"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
  adr: [ARCH-008, ARCH-009]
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
  risk: low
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
  - { ts: 2026-12-16T20:08:16Z, by: PO, event: status, from: backlog, to: ready }
---

## Beschreibung
- **Ziel:** Grundgerüst, auf dem alle weiteren Tasks aufbauen; erfüllt Auflage A-1 (Testseite).
- **Technischer Inhalt:**
  - `pyproject.toml` (Python 3.12), Pakete `src/jarvis/` (core, voice, mem, model, ipc, sec, ops, config) und `src/jarvis_anzeige/`; leere Module mit Docstring.
  - pytest-Konfiguration, ruff, Abdeckungsmessung; `ci/local` und CI-Pipeline führen Tests und Abdeckung aus.
  - Test-Fixture setzt `XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_RUNTIME_DIR` auf temporäre Verzeichnisse; Wächter bricht ab, wenn ein Test `~/.local/share/jarvis` oder `~/.config/jarvis` berührt oder eine `.env` öffnet.
  - Fake-Modell-Pflicht: Netzwerkzugriff in Tests standardmäßig gesperrt (Socket-Sperre), Ausnahme nur per Marker in Spikes.
- **Abgrenzung:** keine Fachlogik.
- **Abhängigkeiten / Risiken:** Deny-Regeln für Agenten setzt der Mensch (A-1).

## Akzeptanzkriterien
- [ ] Ein Test, der den echten Datenpfad oder eine `.env` öffnet, schlägt mit klarer Meldung fehl (Wächter-Test)
- [ ] Ein Test mit Netzwerkzugriff schlägt fehl
- [ ] `ci/local` und CI führen pytest mit Abdeckungsbericht aus und sind grün

## Auswirkungsanalyse
Teil von STORY-013 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
