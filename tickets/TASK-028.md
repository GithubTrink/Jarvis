---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-028
type: TASK
title: "Anfrageprotokoll"
level: B
parent: STORY-012
depends_on: [TASK-017, TASK-027]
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
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Protokoll je Anfrage mit Schwärzung und 7 Tagen Aufbewahrung"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-MEM-007]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-021]
  adr: [ARCH-006]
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
---

## Beschreibung
- **Ziel:** Nachvollziehbar, welcher Weg, welches Modell, welche Kosten.
- **Technischer Inhalt:** JSONL je Tag unter `protokoll/`, Felder nach `docs/data-model.md`, Schwärzung aus TASK-017, Zeitstempel der Latenzkette, Löschung nach 7 Tagen.

## Akzeptanzkriterien
- [x] SWR-MEM-007: Jede Anfrage erzeugt genau einen Protokolleintrag mit den vier Feldern; nach 8 Tagen (simulierte Uhr) Einträge gelöscht, Kostensummen vorhanden.
- [x] SWR-CORE-020/A-9 (aus TASK-017): Test mit Testschlüssel – das Anfrageprotokoll enthält ihn nicht

## Auswirkungsanalyse
Teil von STORY-012 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17 PO (Sinnprüfung TASK-017): Ende-zu-Ende-Kriterien zum Testschlüssel auf die Tickets der jeweiligen Bausteine aufgeteilt.
- 2026-12-19 erledigt: `core/protokoll.py` (`protokoll/<datum>.jsonl`, genau ein Eintrag je Anfrage mit Weg, Modell, Modus, Tokens, geschätzten Kosten, Eskalation, Ergebnis, Dauer; geschwärzt; 7 Tage). Nicht erfasst: Zeiten bis erstes Token und erster Satz (stehen im Log). Nur im echten Lauf.
