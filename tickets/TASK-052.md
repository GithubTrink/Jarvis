---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-052
type: TASK
title: "Testwächter vervollständigen: weitere Audit-Ereignisse, kodierte SQLite-URIs, Namensauflösung"
parent: STORY-012
depends_on: [TASK-036, TASK-037]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: in-arbeit
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Kritiker-Review TASK-036/037 (docs/reviews/REVIEW-2026-12-17-task-036-037.md)"
  summary: "Funde F-01 bis F-03"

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
  - { ts: 2026-12-17T18:40:00Z, by: R4, event: created, to: backlog, note: "Funde Kritiker TASK-036/037" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
---

## Beschreibung
- **Ziel:** Der Testwächter (A-1) lässt keine schreibende Operation auf echte Daten durch und die Netzsperre keine Namensauflösung; vor TASK-029/030/031 erledigen.
- **Technischer Inhalt:**
  - F-01 (mittel): Audit-Ereignisse `os.truncate`, `os.chmod`, `os.chown`, `os.utime`, `os.symlink`, `os.link` auswerten (Python 3.12 löst sie aus).
  - F-02: SQLite-URIs mit Prozentkodierung (`unquote` des Pfads) erkennen.
  - F-03: `gethostbyaddr`, `getnameinfo` sperren; `getaddrinfo(host=…)` mit Schlüsselwort sauber prüfen.
  - Grenzen (Unterprozesse, C-Erweiterungen, `os.stat`) im Docstring von tests/leitplanken.py nennen.

## Akzeptanzkriterien
- [ ] `os.truncate`, `os.chmod`, `os.utime`, `os.symlink`, `os.link` auf den echten Datenpfad werfen (Tests mit gefälschtem Ziel)
- [ ] SQLite-URI mit prozentkodiertem echtem Pfad wirft (Test)
- [ ] `gethostbyaddr`, `getnameinfo` und `getaddrinfo(host="example.com", port=80)` werfen NetzGesperrtFehler (Test)

## Notizen & Entscheidungen
- 2026-12-17: aus Review TASK-036/037 angelegt.
