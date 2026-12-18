---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-055
type: TASK
title: "Modell-Gateway härten: Parser-Grenzen, Schema im Paket, Überlastung im Strom"
parent: STORY-012
depends_on: [TASK-018]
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
  trigger: "G8-Audit und Kritiker TASK-018 (docs/reviews/SECURITY-2026-12-17-task-018.md, REVIEW-2026-12-17-task-018.md)"
  summary: "Audit M-1, N-1..N-4, N-6; Kritiker F-01, F-02, F-04"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-CORE-019]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-023, ARCH-028]
  adr: [ARCH-008]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [unit]
  tests: [tests/test_modell_haerten.py]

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
  - { ts: 2026-12-17T20:00:00Z, by: R4, event: created, to: backlog, note: "Funde G8/Kritiker TASK-018" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T10:00:00Z, by: R4-BE, event: status, to: done, note: "Kritiker Runde 2 freigegeben (G4/G7), G8 bestanden; Funde SEC-F-01..04 und F-05 als Backlog" }
---

## Beschreibung
- **Ziel:** Antwortparser und Adapter robust gegen eingeschleuste Modellausgaben und Installationsarten; G8-Auflage M-1 **vor TASK-026** (Orchestrator).
- **Technischer Inhalt:**
  - M-1 (mittel): `RecursionError` beim Lesen von `meta` abfangen und `meta` in der Länge begrenzen → `Ungueltig`.
  - N-1: `NaN`/`Infinity` beim JSON-Lesen ablehnen (`parse_constant`).
  - F-01 (mittel): Schema `modell-antwort.schema.json` wie beim IPC als Kopie im Paket (package-data, `resources.files`, Gleichheitstest mit docs/schemas) statt Pfad relativ zum Projekt.
  - F-02 (mittel): Überlastung mitten im Strom (`overloaded_error` mit HTTP 200) als `ueberlastet` einordnen (`exc.body["error"]["type"]`).
  - N-2: Zähler für die 4000-Zeichen-Grenze des Sprechtexts schon beim Streamen. N-3: `_verwerfe` linear. N-4: Rückrufe des `Abbruchsignal` abmelden bzw. Signal je Anfrage.
  - N-6: Nicht-`APIError`-Ausnahmen des Adapters geschwärzt weitergeben.
  - F-04: Test für Abbruch zwischen zwei Strom-Ereignissen.
- **Abgrenzung:** Wiederholung bei Überlastung, Satzende-Erkennung (ARCH-003 Punkt 2), Fehlerart Guthaben-Sperre (F-03) und Eskalationsgrenze A-2 gehören zum Orchestrator bzw. Kosten-Ticket (TASK-026/027).

## Akzeptanzkriterien
- [x] `meta` mit 20 000 verschachtelten Klammern ergibt `Ungueltig`, keine Ausnahme (Test)
- [x] `sicherheit: NaN` wird abgewiesen (Test)
- [x] Parser lädt das Schema auch, wenn der Projektordner nicht neben dem Paket liegt (Test mit verschobenem Paketpfad)
- [x] `overloaded_error` im Strom ergibt Fehlerart `ueberlastet` (Test mit nachgebautem SDK-Fehler)
- [x] Sprechtext über 4000 Zeichen wird beim Streamen abgeschnitten (Test)

## Notizen & Entscheidungen
- 2026-12-17: aus G8-Audit und Kritiker-Review TASK-018 angelegt; M-1 ist G8-Auflage.
- 2026-12-18: Umsetzung auf Branch (Worktree) fertig, Tests grün; Prüfung durch Kritiker/Security und Abschluss stehen aus.
- 2026-12-18: Abweichung außerhalb des Ticketumfangs: Zusatz-Commit ae49b6d (tests/conftest.py entfernt GIT_INDEX_FILE/GIT_DIR/GIT_WORK_TREE aus der Testumgebung, weil der pre-commit-Hook sie vererbt und Tests den Worktree-Index zerstören). MAX_META nach Kritiker F-01 aus dem Schema abgeleitet (500 000 Zeichen).
- 2026-12-18 Prüfung: Kritiker Runde 1 zurück (F-01 hoch: MAX_META 16 000 verwarf gültige Antworten im Modus `schritte`), Runde 2 freigegeben (`docs/reviews/REVIEW-2026-12-18-task-055.md`); Security-Audit G8 bestanden, 4 niedrige Funde (`docs/reviews/SECURITY-2026-12-18-task-055.md`). Proben der Grenze 500 000: `json.loads` mit 500 000 `[` ergibt `RecursionError` nach 2 ms (abgefangen). Funde als Backlog: TASK-071.
