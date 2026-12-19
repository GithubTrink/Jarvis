---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-076
type: TASK
title: "Schwärzung Rest: Standardfelder, ReDoS bei Backslash-Werten, JSON-Umbruch, Mehrfachinstallation, Einbindung"
level: B
parent: STORY-012
depends_on: [TASK-050]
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
  trigger: "Review und Security-Audit TASK-050 (docs/reviews/*2026-12-18-task-050.md)"
  summary: "Restfunde aus TASK-050 (Audit N-2..N-8, Review F-01..F-05)"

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
  - { ts: 2026-12-18T15:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-050" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Bewertung der offenen Tickets durch PO 2026-12-18: nur installiere()/behandle_loop() am Einstiegspunkt prüfen und anbinden; übrige Punkte entfallen" }
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: status, from: blocked, to: cancelled, note: "PO verwirft: Code (sec/absicherung.py) mit TASK-089 zurückgebaut, Ticket gegenstandslos" }
---

## Beschreibung
- **Ziel:** Restfunde aus Review und Security-Audit von TASK-050 (Schwärzung) beheben; die Einbindung von `installiere()` ist Auflage spätestens für TASK-028.
- **Technischer Inhalt:**
  - Audit N-6 / Review F-01 (mittel): `absicherung.installiere()` und `behandle_loop()` haben keinen produktiven Aufrufer. Am Einstiegspunkt direkt nach dem Laden des Geheimnisses und vor dem SDK aufrufen, mit Test am Einstiegspunkt (oder als Auflage an TASK-028).
  - Audit N-7: Registrierter Wert mit Backslash vor n/r/t macht die Lücke `(?:\s|\\[nrt])*` mehrdeutig (ReDoS, 53,8 s bei 40 000 Folgen). Folgen aus dem Wert vor dem Mustersbau entfernen oder die Lücke atomar machen; Test: 40 000 Zeichen in unter 1 s.
  - Audit N-8: Unregistrierter Schlüssel mit JSON-maskiertem `\r\n` wird nur bis zum Umbruch geschwärzt; mehrere maskierte Folgen in der Lücke zulassen.
  - Audit N-3: Standardfelder des Protokolls (`threadName`, `name`, `taskName`, ggf. `funcName`, `pathname`) mitschwärzen.
  - Audit N-5 / Review F-02: Nur eine Installation je Prozess erzwingen oder Rücknahme nur in umgekehrter Reihenfolge; `_aktiv` bereinigen; Test.
  - Audit N-2: End-/Mittelstücke ab 16 Zeichen, base64 mit Versatz (Basic-Auth `user:KEY`), hex, UTF-16 – abdecken oder als Restrisiko in `security-decisions.md` festhalten.
  - Audit N-4: Umgehungen (`handler.filters = []`, direkter `emit()`, Handler ohne `Handler.__init__`) dokumentieren; Architekturtest in TASK-028, dass jeder Handler den Filter trägt.
  - Review F-04: Tests für die nicht abgedeckten Ausweichpfade (`absicherung.py` 37–38, 56–57, 78; `schwaerzung.py` 30–31, 41, 155, 157); F-05: asyncio-Handler `behandle_loop` verdrahten oder entfernen; F-06: geänderte Marke in `security-decisions.md` bei der G2-Bestätigung R10 vorlegen.
- **Abgrenzung:** Keine neue Marke, keine Änderung der Kriterien von TASK-050.
- **Abhängigkeiten/Risiken:** Einbindung beim Start gehört zum Einstiegspunkt/TASK-028.

## Akzeptanzkriterien
- [ ] Der Einstiegspunkt ruft `installiere(schwaerzer)` nach dem Laden des Geheimnisses und vor dem SDK auf (Test)
- [ ] Ein registrierter Wert mit Backslash und 40 000 Folgen wird in unter 1 s verarbeitet (Test)
- [ ] Ein unregistrierter Schlüssel mit JSON-maskierten `\r\n` wird vollständig geschwärzt (Test)
- [ ] Ein Thread oder Logger mit dem Schlüssel im Namen leckt nicht (Test)
- [ ] Zweimaliges `installiere` mit unterschiedlichen Schwärzern ist ausgeschlossen oder wird korrekt zurückgenommen (Test)
- [ ] Die Restrisiken N-2 und N-4 stehen in `security-decisions.md`

## Notizen & Entscheidungen
- 2026-12-18: angelegt aus Prüfbefunden, wartet auf Freigabe PO.
- 2026-12-18 PO: ready – Bewertung der offenen Tickets durch PO 2026-12-18: nur installiere()/behandle_loop() am Einstiegspunkt prüfen und anbinden; übrige Punkte entfallen
- 2026-12-19 Sinnprüfung: `sec/absicherung.py` mit `installiere()`/`behandle_loop()` wurde mit TASK-089 zurückgebaut; der Prototyp schwärzt über `ProtokollFilter` an allen Log-Handlern (`app.py`, `lauf`) und den schwärzenden Modell-Port. Das Ticket ist in dieser Form gegenstandslos – Vorschlag an den PO: `cancelled` (Entscheidung beim PO, nicht umgesetzt).
- 2026-12-19 PO: cancelled – gegenstandslos, da absicherung.py mit TASK-089 zurückgebaut wurde; Schwärzung läuft über ProtokollFilter.
