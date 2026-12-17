---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-017
type: TASK
title: "Geheimnisquelle, Schwärzung und Unterprozess-Umgebung"
parent: STORY-013
depends_on: [TASK-016]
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
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Schlüssel nur über einen Port, nie in Senken"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-SEC-001]
  swr: [SWR-CORE-020]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-024, ARCH-021]
  adr: [ARCH-007]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: SEC
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [review, unit]
  tests: [tests/test_schwaerzung.py, tests/test_geheimnisse.py, tests/test_unterprozess.py]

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
  - { ts: 2026-12-17T17:00:00Z, by: R4, event: status, from: ready, to: implementation }
  - { ts: 2026-12-17T17:30:00Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Der API-Schlüssel ist nur an einer Stelle greifbar und taucht in keiner Ausgabe auf (Auflagen A-5, A-9).
- **Technischer Inhalt:**
  - Port `Geheimnisquelle.hole(name)`; Stufe 1 aus der Umgebung (systemd `EnvironmentFile=~/.config/jarvis/jarvis.env`, 0600); Variable nach dem Laden aus `os.environ` entfernen.
  - Schwärzungsfilter für Protokoll, Wortlaut, IPC/Anzeige und Ausnahmetexte (auch SDK-Fehlermeldungen).
  - Unterprozesse (Piper, ffmpeg) bekommen eine ausdrückliche minimale Umgebung (`env=`).
  - Startprüfung: Rechte der Schlüsseldatei 0600 und Dateisystem mit wirksamen Rechten, sonst Warnung.
- **Abgrenzung:** KeePassXC folgt in Stufe 2.

## Akzeptanzkriterien
- [x] SWR-CORE-020/A-9 (Nahtstellen): Test mit Testschlüssel – Ausgaben über den Protokoll-Schwärzungsfilter, Ausnahmetexte (auch verkettete und SDK-artige Fehlermeldungen) und geschwärzte Text-/JSON-Nutzlasten enthalten ihn nicht; Secret-Scan im CI grün
- [x] Geheimnisquelle entfernt die Variable nach dem Laden aus `os.environ`; Startprüfung warnt bei Dateirechten ungleich 0600 (Test)
- [x] A-9: Umgebung eines gestarteten Unterprozesses enthält keinen Schlüssel (Test)

## Auswirkungsanalyse
Teil von STORY-013 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17 PO (Sinnprüfung TASK-017): Ende-zu-Ende-Kriterien zum Testschlüssel auf die Tickets der jeweiligen Bausteine aufgeteilt.
- 2026-12-17: Umsetzung `jarvis.sec.schwaerzung`, `.geheimnisse`, `.umgebung`; 155 Tests grün, Abdeckung 98 %. Tests vor dem Code rot nachgewiesen (Module entfernt → ImportError). Kritiker bestanden (`docs/reviews/REVIEW-2026-12-17-task-017.md`), Security-Audit G8 bestanden mit Auflage: M-1 bis M-3 in Folgetickets → TASK-050 (Schwärzung vollständig), TASK-051 (Schlüssel nicht in der Prozessumgebung).
