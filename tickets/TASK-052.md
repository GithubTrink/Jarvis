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
status: done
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
  tests: [tests/test_leitplanken_vervollstaendigen.py]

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
  - { ts: 2026-12-18T20:00:00Z, by: R4, event: status, from: ready, to: done, note: "Kritiker G4/G7, Audit G8 bestanden; Nacharbeit M-1/M-2/N-3" }
---

## Beschreibung
- **Ziel:** Der Testwächter (A-1) lässt keine schreibende Operation auf echte Daten durch und die Netzsperre keine Namensauflösung; vor TASK-029/030/031 erledigen.
- **Technischer Inhalt:**
  - F-01 (mittel): Audit-Ereignisse `os.truncate`, `os.chmod`, `os.chown`, `os.utime`, `os.symlink`, `os.link` auswerten (Python 3.12 löst sie aus).
  - F-02: SQLite-URIs mit Prozentkodierung (`unquote` des Pfads) erkennen.
  - F-03: `gethostbyaddr`, `getnameinfo` sperren; `getaddrinfo(host=…)` mit Schlüsselwort sauber prüfen.
  - Grenzen (Unterprozesse, C-Erweiterungen, `os.stat`) im Docstring von tests/leitplanken.py nennen.

## Akzeptanzkriterien
- [x] `os.truncate`, `os.chmod`, `os.utime`, `os.symlink`, `os.link` auf den echten Datenpfad werfen (Tests mit gefälschtem Ziel)
- [x] SQLite-URI mit prozentkodiertem echtem Pfad wirft (Test)
- [x] `gethostbyaddr`, `getnameinfo` und `getaddrinfo(host="example.com", port=80)` werfen NetzGesperrtFehler (Test)

## Notizen & Entscheidungen
- 2026-12-17: aus Review TASK-036/037 angelegt.
- 2026-12-18: umgesetzt (tests/leitplanken.py nur erweitert). Abweichung: `os.symlink` prüft nur den neuen Verweis, nicht die Quelle (zwei Bestandstests in test_leitplanken_haerten.py legen bewusst Symlinks auf das echte Verzeichnis an; jeder Zugriff darüber wird per realpath gesperrt; Kritiker und Auditor halten das für vertretbar).
- Audit G8 bestanden (docs/reviews/SECURITY-2026-12-18-task-052.md); M-1 (relative Pfade, dir_fd=-1) und M-2 (rmtree auf Elternverzeichnis) und N-3 (%Zone) in Nacharbeit 4ef08ff/c1b1328 behoben; Suite auf main grün (1241). Kritiker: docs/reviews/REVIEW-2026-12-18-task-052.md.
- Folgeticket TASK-083 (N-1/N-2/N-4 Audit-Ereignisse und Grenzen, dir_fd-Auflösung).
