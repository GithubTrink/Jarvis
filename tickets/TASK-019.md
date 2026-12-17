---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-019
type: TASK
title: "IPC-Server Kern ↔ Anzeige"
parent: STORY-013
depends_on: [TASK-016]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R4-INT
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Unix-Socket mit NDJSON, Schema je Richtung, Peer-UID-Prüfung"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-SEC-001]
  swr: [SWR-CORE-022]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-025]
  adr: [ARCH-005]
  interfaces: ["docs/ipc-api.md", "docs/schemas/ipc-nachricht.schema.json"]

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: INT
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [integration, review]
  tests: [tests/test_ipc.py]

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
  - { ts: 2026-12-17T18:00:00Z, by: R4, event: status, from: ready, to: implementation, note: "parallel in eigener Worktree" }
  - { ts: 2026-12-17T19:20:00Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Sichere, lokale Verbindung zwischen Kern und Anzeige nach `docs/ipc-api.md` v1.
- **Technischer Inhalt:**
  - Unix-Socket unter `$XDG_RUNTIME_DIR/jarvis/`, Verzeichnis 0700, Socket 0600, `SO_PEERCRED`-Prüfung der UID.
  - NDJSON, Längengrenze je Zeile; Zustandsabbild bei Verbindung; Wiederverbindung.
  - Auflage A-4: Schema bzw. Typ-Allowlist je Richtung; der Kern nimmt nur `hallo`, `fenster_geschlossen`, `bedienung`, `anzeige_fehler` an; FormatChecker für `date-time`.
- **Abgrenzung:** Anzeige-Client gehört zu TASK-032.

## Akzeptanzkriterien
- [x] SWR-CORE-022: Während des Betriebs hat kein Jarvis-Prozess einen lauschenden TCP/UDP-Port (ss -ltnup); der IPC-Socket ist ein Unix-Socket unter $XDG_RUNTIME_DIR mit Rechten 0600 (ss -lx, stat) und weist fremde UIDs ab.
- [x] A-4: Vertragstest – jede vom Kern nicht erlaubte Nachrichtenart wird abgewiesen und protokolliert
- [x] Verbindung eines Prozesses mit fremder UID wird abgewiesen (Test mit gefälschter Peer-Angabe)
- [x] A-9 (aus TASK-017): Test mit Testschlüssel – IPC-Nachrichten an die Anzeige enthalten ihn nicht

## Auswirkungsanalyse
Teil von STORY-013 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17 PO (Sinnprüfung TASK-017): Ende-zu-Ende-Kriterien zum Testschlüssel auf die Tickets der jeweiligen Bausteine aufgeteilt.
- 2026-12-17: Umsetzung parallel in eigener Git-Worktree (Wunsch PO); Zusammenführen, Kritiker und Abschluss in der Hauptsitzung.
- 2026-12-17: umgesetzt in Worktree (Commit f8946db): `jarvis.ipc.server` (AnzeigeServer), `jarvis.ipc.schema`, Schemakopie im Paket (Gleichheit mit docs/schemas per Test); 96 IPC-Tests, Regression 298 grün.
- Abweichungen: (1) SWR-CORE-022 „ss -ltnup / ss -lx“ im Test über `/proc/self/fd` und `/proc/net/*` nachgebildet (Baustein-Ebene); Systemtest mit echtem `ss` folgt in TASK-054. (2) A-4 verlangt FormatChecker – `jsonschema` prüft `date-time` ohne Zusatzpaket nicht, daher eigene RFC-3339-Prüfung mit der Standardbibliothek (`schema.py`), keine neue Abhängigkeit. (3) Tests nutzen ein kurzes `XDG_RUNTIME_DIR` unter /tmp (Pfadgrenze Unix-Socket 107 Byte).
- Kritiker bestanden (`docs/reviews/REVIEW-2026-12-17-task-019.md`), G8 bestanden mit Auflage M-1 (`docs/reviews/SECURITY-2026-12-17-task-019.md`) → TASK-054 vor TASK-032.
