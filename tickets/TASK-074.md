---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-074
type: TASK
title: "Echtzeituhr Rest: Ruhezustand, Neustart, Uhr rückwärts, Obergrenze der Nachmeldung"
level: C
parent: EPIC-181
depends_on: [TASK-048]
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
  trigger: "Review TASK-048 (docs/reviews/REVIEW-2026-12-18-task-048.md)"
  summary: "Restfunde aus TASK-048 (F-01..F-05)"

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
  - { ts: 2026-12-18T13:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-048" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Restfunde des Kritikers zu TASK-048 (Echtzeituhr) beheben.
- **Technischer Inhalt:**
  - F-01 (mittel): `threading.Timer` läuft monoton; im Ruhezustand (Suspend) kommt die Nachmeldung bis zu rund 24 h zu spät. Kürzer getakteter Timer, der die Wanduhr vergleicht, oder Aufwach-Signal (logind) auswerten.
  - F-02 (mittel): Ein Neustart wird nicht erkannt, der letzte gemeldete Tag liegt nur im Speicher. Letzten Tag dauerhaft speichern oder die Ticketbeschreibung von TASK-048 anpassen (Entscheidung PO).
  - F-03: Uhr rückwärts – nichts melden, Basis behalten, Warnung protokollieren, Test dazu (bisher: Basis zurücksetzen und `heute` melden, ohne eigenen Test).
  - F-04: Obergrenze oder Zusammenfassung der Nachmeldung (spätestens zusammen mit F-02).
  - F-05: Tests für `_lokale_zone()` (TZ gesetzt, TZ ungültig) und den echten `jetzt()`-Pfad.
- **Abgrenzung:** `SimulierteUhr` bleibt unverändert, außer F-05 verlangt es.
- **Abhängigkeiten/Risiken:** F-02 braucht eine Entscheidung des PO (Speicherort, Neustart-Verhalten).

## Akzeptanzkriterien
- [ ] Nach einem simulierten Ruhezustand wird der verpasste Tageswechsel innerhalb eines kurzen Abfragetakts gemeldet, genau einmal (Test)
- [ ] Nach einem Neustart über einen Tageswechsel wird der Tag genau einmal gemeldet (Test) – oder PO ändert die Beschreibung
- [ ] Geht die Uhr rückwärts, wird nichts gemeldet und eine Warnung protokolliert (Test)
- [ ] Die Nachmeldung ist nach oben begrenzt (Test mit langer Lücke)
- [ ] `_lokale_zone()` mit gesetzter und mit ungültiger TZ sowie der echte `jetzt()`-Pfad sind getestet

## Notizen & Entscheidungen
- 2026-12-18: angelegt aus Prüfbefunden, wartet auf Freigabe PO.
