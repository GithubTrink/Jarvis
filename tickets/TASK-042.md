---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-042
type: TASK
title: "Antwortvorgabe: keine Aktion ohne Werkzeugergebnis bestätigen, keine geratenen Zeitangaben"
level: C
parent: EPIC-181
depends_on: [TASK-018]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: backlog
owner: R4
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: befund
  trigger: "SPIKE-041 Messlauf: s14 und s09"
  summary: "Modell behauptet ausgeführte Aktionen und rät Uhrzeiten"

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
  domain: CORE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [unit]
  tests:
    - tests/test_prompt.py::test_task042_system_verlangt_bestaetigung_nur_nach_werkzeugergebnis
    - tests/test_prompt.py::test_task042_system_verbietet_geratene_zeitangaben_und_verlangt_vorbehalt
    - tests/test_prompt.py::test_task042_regel_steht_im_festen_teil_und_datum_uhrzeit_im_kontext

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
  - { ts: 2026-12-16T21:12:11Z, by: R4, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-18T22:30:00Z, by: PO, event: status, to: backlog, note: "PO: zurück in den Backlog bis nach dem Prototyp-Durchstich; vorher: blocked (wartet auf TASK-026: Kriterium 1 braucht den Orchestrator; PO-Entscheidung zur Verschiebung offen)" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: backlog, note: "Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Jarvis bestätigt nur, was wirklich ausgeführt wurde, und rät keine Zeit- oder Datumsangaben.
- **Ausgangslage (SPIKE-041, echter Haiku-Lauf):** s14 „Ich möchte morgen früh um sieben Uhr … erinnert werden“ → „Erinnerung für morgen, 7 Uhr, gesetzt.“ – es gab kein Werkzeug, nichts wurde gesetzt. s09 „Wie spät ist es in Tokio, wenn es bei uns halb neun ist?“ → „8:30 Uhr“ (richtig: 4:30 Uhr am Folgetag).
- **Technischer Inhalt:** Regel in der Antwortvorgabe (Modell-Gateway, TASK-018): Aktionen nur nach erfolgreichem Werkzeugergebnis bestätigen, sonst sagen, dass es das (noch) nicht kann; aktuelle Ortszeit und Datum im Kontext mitgeben; Rechen- und Zeitfragen ohne Werkzeug mit Vorbehalt beantworten.
- **Abgrenzung:** Erinnerungsfunktion selbst gehört nicht dazu.

## Akzeptanzkriterien
- [ ] Mit Fake-Modell: Der Orchestrator gibt eine Bestätigung einer Aktion ohne zugehöriges Werkzeugergebnis nicht unverändert aus (Test)
- [x] Die Antwortvorgabe enthält die Regel „nur ausgeführte Aktionen bestätigen“ und Datum/Uhrzeit im Kontext (Test auf den erzeugten Prompt)

## Auswirkungsanalyse
Folgeticket aus docs/spikes/SPIKE-041-bericht.md.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17 R4 Sinnprüfung: Kriterium 1 (Orchestrator-Prüfung der Bestätigung) ist offen und nicht umsetzbar, solange es keinen Orchestrator gibt (TASK-026); bleibt unabgehakt und ist dort nachzuziehen. Kriterium 2 umgesetzt: Regeln „Aktion nur nach Werkzeugergebnis bestätigen“ und „keine geratenen Zeitangaben, Vorbehalt bei Rechen-/Zeitfragen“ im Systemtext (`src/jarvis/core/prompt.py`); Datum/Uhrzeit stehen bereits im Steuerblock („Jetzt: …“), per Test abgesichert. Ob das Modell sich daran hält (s14/s09), zeigt erst ein Messlauf.
- 2026-12-17 Kritiker (docs/reviews/REVIEW-2026-12-17-task-042.md): Kriterium 2 ok und gemergt; Kriterium 1 erst mit dem Orchestrator (TASK-026) prüfbar. Verschieben nach TASK-026 oder Folgeticket entscheidet der PO. Folgefunde: TASK-067 (Ausnahme lokale Aktionen), TASK-068 (Zeitzone im Steuerblock); F-04 (Vorbehalt vs. Einstiegssatz) beim nächsten Messlauf an s09 prüfen.
- 2026-12-18 PO: backlog – Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)
