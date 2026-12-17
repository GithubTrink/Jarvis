---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-037
type: TASK
title: "Netzsperre um DNS und UDP erweitern"
parent: STORY-013
depends_on: [TASK-015]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R4-SEC
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: security
  trigger: "docs/reviews/REVIEW-2026-12-16-task-015.md, docs/security/security-audit-report-2026-12-16-task-015.md"
  summary: "DNS-Auflösung und UDP ohne connect in Tests sperren"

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
  domain: SEC
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [unit]
  tests: [tests/test_leitplanken_netz.py]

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
  - { ts: 2026-12-16T20:28:12Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-17T18:00:00Z, by: R4, event: status, from: ready, to: implementation, note: "parallel in eigener Worktree" }
  - { ts: 2026-12-17T18:40:00Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Auch DNS-Abfragen und UDP-Pakete verlassen den Rechner in Tests nicht.
- **Befunde:** Kritiker F-04, Security N-3.
- **Technischer Inhalt:** `socket.getaddrinfo` für andere Namen als localhost sperren, `sendto`/`sendmsg` für AF_INET/AF_INET6 sperren. Unterprozesse bleiben außerhalb der Reichweite (dokumentieren).

## Akzeptanzkriterien
- [x] `socket.getaddrinfo("example.com", 80)` wirft NetzGesperrtFehler, `localhost` bleibt erlaubt (Test)
- [x] UDP-`sendto` an 127.0.0.1 wirft NetzGesperrtFehler (Test)

## Auswirkungsanalyse
Folgeticket aus docs/reviews/REVIEW-2026-12-16-task-015.md, docs/security/security-audit-report-2026-12-16-task-015.md.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Umsetzung parallel in eigener Git-Worktree (Wunsch PO); Zusammenführen, Kritiker und Abschluss in der Hauptsitzung.
- 2026-12-17: umgesetzt in Worktree (Commits 5dd7a33 TASK-036, dfec8c2 TASK-037), auf main zusammengeführt; 202 Tests grün. Kritiker bestanden (`docs/reviews/REVIEW-2026-12-17-task-036-037.md`). Grenzen: Unterprozesse und C-Erweiterungen sind nicht abgedeckt, `os.stat` ohne Audit-Ereignis, Testlaufzeit durch Symlink-Auflösung etwa verdoppelt. Funde F-01 bis F-03 → TASK-052.
