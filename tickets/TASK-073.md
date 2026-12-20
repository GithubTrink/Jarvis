---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-073
type: TASK
title: "Audioeingang Rest: Bindung dauerhaft prüfen, Quellen-Port, Gesamtfrist, Echo-Test ab 2,0 s"
level: C
parent: EPIC-181
depends_on: [TASK-057]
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
  trigger: "Review und Security-Audit TASK-057 (docs/reviews/*2026-12-18-task-057.md)"
  summary: "Restfunde aus TASK-057 (N-1, N-2, N-4, N-6, F-03, F-05/F-06)"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-009]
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
  - { ts: 2026-12-18T12:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-057" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Restfunde aus Review und Security-Audit von TASK-057 (Audioeingang) beheben.
- **Technischer Inhalt:**
  - N-1: Quellbindung wird nur beim Start geprüft; verschwindet `module-echo-cancel` im Betrieb, wechselt der Strom unbemerkt auf das rohe Mikrofon – regelmäßig erneut prüfen oder bei Quellwechsel beenden.
  - N-2: `getattr(…, "bindung_pruefen", None)` ist fail-open für Quellen ohne die Methode; Methode in den `Audioquelle`-Port aufnehmen, `DateiQuelle` gibt `ok` zurück.
  - N-4: Das `fehler`-Ereignis enthält `str(fehler)`; bei Anbindung an Statusleiste oder Protokoll nur den Typ zeigen oder über den Schwärzer leiten.
  - F-03: Gesamtfrist für die pactl-Prüfung statt 5 Versuche × 2 Aufrufe × 5 s; beim Gerätetest messen, nach wie vielen Versuchen der Strom erscheint.
  - F-05/F-06 (Review TASK-020): Echo-Test ab 2,0 s zählen, Mindestdauer (2–3 Blöcke) für den Sprachbeginn beim Unterbrechen; `architecture.md` auf 0,3 s Nachlauf angleichen und `block_s` festlegen.
  - N-6: `PULSE_SOURCE` wird prozessweit in der Prozessumgebung gesetzt – nur für den Kindprozess setzen.
- **Abgrenzung:** Das Gerätetest-Kriterium von TASK-057 bleibt dort.
- **Abhängigkeiten/Risiken:** Messwerte aus dem Gerätetest (PO) fließen in F-03 ein.

## Akzeptanzkriterien
- [ ] Verschwindet die Echo-Quelle im Betrieb, meldet der Audioeingang `echo_fehlt` und hört nicht mehr zu (Test)
- [ ] Jede Audioquelle implementiert `bindung_pruefen`; eine fehlende Methode führt nicht zur Freigabe (Test)
- [ ] Die pactl-Prüfung bricht nach einer Gesamtfrist ab (Test mit hängendem pactl)
- [ ] Das `fehler`-Ereignis enthält keinen Freitext aus Ausnahmen (Test)
- [ ] Echo-Test und Sprachbeginn nach F-05 (Tests); `architecture.md` nennt 0,3 s

## Notizen & Entscheidungen
- 2026-12-18: angelegt aus Prüfbefunden, wartet auf Freigabe PO.
