---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-083
type: TASK
title: "Testwächter Rest: Netz-Audit-Ereignisse, dir_fd-relative Pfade, mkfifo/mknod/xattr"
level: C
parent: STORY-012
depends_on: [TASK-052]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: cancelled
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Review und Audit TASK-052 (docs/reviews/*2026-12-18-task-052.md)"
  summary: "Niedrige Restfunde N-1, N-2, N-4, F-01 aus TASK-052"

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
  - { ts: 2026-12-18T15:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-052" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Restlücken des Testwächters (tests/leitplanken.py) schließen.
- **Inhalt:** N-1/F-01 dir_fd-relative Zugriffe über /proc/self/fd auflösen; N-2 `os.setxattr`/`removexattr` auswerten, `mkfifo`/`mknod` abfangen; N-4 Audit-Ereignisse `socket.getaddrinfo`, `gethostbyname`, `gethostbyaddr`, `getnameinfo`, `connect`, `sendto` zusätzlich auswerten (fängt `_socket.*` und früh gebundene Imports).

## Akzeptanzkriterien
- [ ] Zugriff über offenen Deskriptor auf das Elternverzeichnis plus relativen Namen wirft (Test).
- [ ] `setxattr`/`removexattr`/`mkfifo`/`mknod` auf echten Datenpfad werfen (Test).
- [ ] `_socket.getaddrinfo("fremd.example")` und früh gebundene Imports werfen NetzGesperrtFehler (Test).
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
