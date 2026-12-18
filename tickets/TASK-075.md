---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-075
type: TASK
title: "Befehle Rest: Debug zeitbegrenzen, Steuerwortliste einschränken, Verwerfen-Zeitfenster, Scroll-Nachricht im Schema"
level: B
parent: STORY-012
depends_on: [TASK-024]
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
  reason: review_finding
  trigger: "Review und Security-Audit TASK-024 (docs/reviews/*2026-12-18-task-024.md)"
  summary: "Restfunde aus TASK-024 (Audit M-1, N-1..N-5; Review F-01..F-08)"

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
  - { ts: 2026-12-18T14:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-024" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "Bewertung der offenen Tickets durch PO 2026-12-18: nur Debug-Zeitgrenze (Audit M-1) jetzt; übrige Punkte entfallen" }
---

## Beschreibung
- **Ziel:** Restfunde aus Review und Security-Audit von TASK-024 (Befehlserkennung) beheben.
- **Technischer Inhalt:**
  - Audit M-1 (mittel): „Debug an“ per Stimme (auch Fremdstimme oder eigene Sprachausgabe über ein Echo-Leck) schaltet ohne Zeitbegrenzung ein. Automatisch abschalten (höchstens 24 h laut G2), Zustand dauerhaft sichtbar, Einschalten nicht annehmen, solange Jarvis spricht. **Vor** der Anbindung des Mitschnitts bzw. von `debug_text`.
  - Audit N-1: Wörter mit höchstens 4 Buchstaben im Ähnlichkeitsabgleich nur bei Gleichheit („Mut“ darf nicht `mute` auslösen); Negativtest.
  - Review F-02: Steuerwortliste (`steuerworte()`) enthält durch die neuen Einträge „fertig, beenden, runter, hoch“; kurze Äußerungen wie „Was noch?“ würden zu „was hoch“ korrigiert, sobald die Liste übergeben wird – Liste einschränken, Test mit häufigen Kurzwörtern.
  - Audit N-2 / Review F-05: `verwerfen` (Stopp/Halt/Moment) nach Unterbrechung mit Zeitfenster; nach `_stopp` den Zustand `_verworfen` als erledigt behandeln.
  - Audit N-3 / Review F-03: IPC-Nachricht `scrollen` (`richtung` als enum `runter`/`hoch`, `unevaluatedProperties: false`) in beide Schemakopien aufnehmen (zusammen mit TASK-033); Review F-04: Nachrichten der Befehle im Test gegen das IPC-Schema prüfen.
  - Audit N-4: „wiederholen“ nach „Jarvis stopp“ spricht auch nie gesprochene Sätze – Auslegung von SWR-CORE-009 festlegen oder `_letzte_antwort` beim Stopp leeren.
  - Audit N-5: Kommentar in `befehle.yaml` (Zeilen 2–3) an den Code angleichen.
  - Review F-01: Test `test_swr_core_008_weiter_in_19_von_20_aufnahmen` umbenennen (belegt nur die Logik).
  - Review F-06 (Entscheidung PO): „Lauter“ während der Ausgabe verwirft über das Unterbrechen den Rest der Antwort; Moduswechsel-Zurufe und „Wiederholen“ während `arbeiten` brechen die Anfrage ab, „Lauter“ nicht.
  - Review F-07: Verdrahtung des Befehlssatzes (`melde_langfassung`, `melde_fenster`, `melde_fenster_geschlossen`) gehört in TASK-026/-062.
- **Abgrenzung:** Die Messung „Jarvis weiter“ in 19 von 20 Aufnahmen bleibt bei TASK-024.
- **Abhängigkeiten/Risiken:** M-1 vor Anbindung des Mitschnitts; F-06 braucht eine Entscheidung des PO.

## Akzeptanzkriterien
- [ ] „Debug an“ schaltet sich nach der festgelegten Zeit selbst ab; der Zustand ist sichtbar; während Jarvis spricht wird „Debug an“ nicht angenommen (Tests mit simulierter Uhr)
- [ ] „Mut“, „Leise“ und „Heiter“ lösen keinen Befehl aus (Negativtests)
- [ ] „Was noch?“ und „Ja doch“ werden nicht zu Befehlswörtern korrigiert (Test)
- [ ] „Moment“ wird nur innerhalb des Zeitfensters nach einer Unterbrechung verworfen; die nächste Frage geht nicht mit `unterbrochen=True` ans Modell (Test)
- [ ] Die Nachricht `scrollen` besteht die Schemaprüfung; Nachrichten der Befehle werden im Test gegen das Schema geprüft
- [ ] Kommentar in `befehle.yaml` stimmt mit dem Code überein

## Notizen & Entscheidungen
- 2026-12-18: angelegt aus Prüfbefunden, wartet auf Freigabe PO.
- 2026-12-18 PO: ready – Bewertung der offenen Tickets durch PO 2026-12-18: nur Debug-Zeitgrenze (Audit M-1) jetzt; übrige Punkte entfallen
- 2026-12-19 erledigt im Umfang der PO-Bewertung (nur Debug-Zeitgrenze): `Befehlssatz` mit Uhr, „Debug an“ schaltet sich nach 24 h selbst ab und meldet es der Anzeige; Test mit simulierter Uhr. Nicht umgesetzt (PO: entfallen): „Debug an“ wird auch während der Sprachausgabe angenommen, übrige Punkte des Tickets.
