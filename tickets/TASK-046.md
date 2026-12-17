---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-046
type: TASK
title: "Anforderungen: Automatisierung (Auslöser, Aufträge per Mail)"
parent: null
depends_on: []
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R2
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "PO 2026-12-17: wiederkehrende Aufgaben zeit- oder ereignisgesteuert, Aufträge per Mail erledigen und zurückmelden"
  summary: "WF-02 auf Muss/Stufe 3, neu WF-03 (Auslöser), WF-04 (Aufträge per Mail), SIC-11 (unbeaufsichtigt nur immer erlauben)"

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
  domain: DOC
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [review]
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
  - { ts: 2026-12-17T15:50:00Z, by: PO, event: created, to: ready, note: "neue Anforderung Automatisierung" }
  - { ts: 2026-12-17T15:55:00Z, by: R4, event: status, from: ready, to: done }
---

## Beschreibung
- **Ziel:** Neue Anforderung des PO in die Anforderungen aufnehmen: Workflows (z. B. Briefing) und wiederkehrende Aufgaben laufen zu festen Zeiten oder bei Ereignissen; Aufträge im Jarvis-Postfach werden erledigt und zurückgemeldet.
- **Ausgangslage:** WF-02 (zeitgesteuerte Workflows) war S/Stufe 4; WZ-18 und SIC-07 (Jarvis-Postfach, Auftraggeberliste mit SPF/DKIM) Stufe 3; Ereignis-Auslöser und regelmäßiger Abruf fehlten.
- **Entscheidungen PO 2026-12-17:** Muss, Stufe 3. Auslöser: Zeit, neue Mail, Kalenderereignis, Datei/Ordner-Änderung. Unbeaufsichtigt nur Aktionen auf „immer erlauben“, Rest wird als nicht erledigt zurückgemeldet.
- **Technischer Inhalt:** `docs/requirements.md` WF-02 (geändert), WF-03, WF-04, SIC-11 (neu), Ausbaustufen 3/4; `docs/projekt-beschreibung.md` Stufe 3 (+ PDF).
- **Abgrenzung:** Keine Umsetzung; Stories dazu entstehen mit der Planung von Stufe 3. `docs/projekt-idee.md` bleibt unverändert.

## Akzeptanzkriterien
- [x] WF-02 auf M/Stufe 3, WF-03, WF-04 und SIC-11 in `docs/requirements.md`, Ausbaustufen angepasst
- [x] Projektbeschreibung ergänzt und als PDF gesichert
- [x] Nachtrag PO: Nachholen verpasster Zeitpunkte (WF-03) und Aufgabenübersicht (WF-05) aufgenommen

## Notizen & Entscheidungen
- 2026-12-17: Offen für die Stufe-3-Planung: Werden Zeitpunkte nachgeholt, die verstrichen sind, während der Rechner aus war?
- 2026-12-17: Antwort PO auf die offene Frage: Verpasste Zeitpunkte werden nachgeholt, (a) mit niedriger Priorität, (b) je Aufgabe nur einmal. Dazu neu WF-05 Aufgabenübersicht.
- 2026-12-17: PO: Fachbegriff-Schwelle ≥ 24 von 33 bestätigt; Aufgabenübersicht WF-05 und offene Aufgaben MEM-07 zu einer Übersicht zusammengelegt.
