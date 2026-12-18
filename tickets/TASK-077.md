---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-077
type: TASK
title: "Anzeige Härtung: Netzsperre mit Fehlerantwort, strengere Quelltext-Tests, Wiederverbindung mit Wartezeit, tokens.json im Paket"
level: C
parent: STORY-008
depends_on: [TASK-032]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: cancelled
owner: R4-FE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Review und Security-Audit TASK-032 (docs/reviews/*2026-12-18-task-032*.md)"
  summary: "Restfunde Sicherheit/Härtung aus TASK-032 (N-01..N-03, SEC-F-04..F-07)"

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
  domain: FE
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
  - { ts: 2026-12-18T15:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-032" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Restfunde der Anzeige-Härtung schließen; spätestens vor dem ersten Ticket mit RichText/Langfassung/Verlauf (TASK-033).
- **Inhalt:**
  - Netzsperre: Anfragen mit Fehlerantwort ablehnen statt auf about:blank umzuleiten; Test prüft Typ und Wirkung im Startpfad (N-01, N-03).
  - Quelltext-Test um Negativbeispiele und weitere Elemente (TextEdit, Label, source:, eigene Textkomponenten) erweitern (N-02).
  - IPC-Client: Wiederverbindung mit wachsender Wartezeit, keine Warnung pro Sekunde (SEC-F-04).
  - tokens.json im Paket auffindbar (package-data) statt Quellbaumpfad (SEC-F-05, F-07).
  - PO-Entscheidung offen: PySide6 durch PySide6-Essentials ersetzen (SEC-F-06).
- **Abgrenzung:** pip-Update im venv macht der Mensch (SEC-F-07).

## Akzeptanzkriterien
- [ ] Geblockte Anfrage liefert Fehler, Listener-Test zeigt keine Verbindung.
- [ ] Quelltext-Test lehnt Beispiele mit TextEdit/Label/source: ab (Negativtests).
- [ ] Wiederverbindung mit steigender Wartezeit, Obergrenze, Test.
- [ ] tokens.json wird aus installiertem Paket gefunden (Test).
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
