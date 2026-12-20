---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-057
type: TASK
title: "Audioeingang härten: Quellbindung, Debug-Löschung über Neustart, Fehlerereignis"
level: C
parent: EPIC-181
depends_on: [TASK-020]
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
  trigger: "Kritiker TASK-020 (docs/reviews/REVIEW-2026-12-17-task-020.md)"
  summary: "Kritiker F-01..F-06"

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
  tests: [tests/test_audio_in_haerten.py]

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
  - { ts: 2026-12-17T21:00:00Z, by: R4, event: created, to: backlog, note: "Funde Kritiker TASK-020" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T12:00:00Z, by: R4-BE, event: status, from: ready, to: blocked, note: "Kriterien 1-4 erfüllt (Kritiker G4/G7, G8 bestanden nach M-1/M-2); Kriterium 5 Gerätetest wartet auf PO" }
  - { ts: 2026-12-18T22:30:00Z, by: PO, event: status, to: backlog, note: "PO: zurück in den Backlog bis nach dem Prototyp-Durchstich; vorher: blocked (PO: Gerätetest echo-cancel am echten Mikrofon, Kriterium 5)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Audioeingang (`src/jarvis/voice/audio_in.py`, `debug_audio.py`, `vad.py`) liest sicher von der echo-bereinigten Quelle und hält die 24-h-Grenze des Debug-Mitschnitts auch über Neustarts ein.
- **Technischer Inhalt:**
  - F-01 (mittel): Nach Stromstart per `pactl list source-outputs` prüfen, an welcher Quelle der Strom hängt; sonst `echo_fehlt`. ARCH-009 Prüfpunkt 1 als Gerätetest durch den PO.
  - F-02 (mittel): Beim Start für alle Mitschnitte < 24 h einen Zeitgeber mit Restzeit setzen; `aufraeumen()` unabhängig von der Echo-Prüfung und auch bei Debug aus.
  - F-03: Fehler im Aufnahme-Thread als Ereignis melden (Zustand Fehler) statt still zu enden.
  - F-04: Debug aus während des Speicherns → Datei dennoch löschen; Mute-Zustand ab Sprachbeginn berücksichtigen.
  - F-05: Echo-Test ab 2,0 s zählen; Sprachbeginn für das Unterbrechen erst nach Mindestdauer (z. B. 2–3 Blöcke).
  - F-06: architecture.md Nachlauf auf 0,3 s angleichen; `block_s` festlegen oder prüfen; fremde Dateinamen in `_zeitpunkt()` überspringen.
- **Abgrenzung:** Bereitstellung des Silero-Modells gehört zur Einrichtung (TASK-058).

## Akzeptanzkriterien
- [x] Hängt der Strom nicht an der Echo-Quelle, meldet der Audioeingang `echo_fehlt` und hört nicht zu (Test mit nachgebautem `pactl`)
- [x] Mitschnitt mit 23 h Alter beim Start wird 1 h später gelöscht; Start mit Debug aus löscht nach Ablauf ebenfalls (Test mit SimulierteUhr)
- [x] Gerätefehler im Aufnahme-Thread erzeugt ein Fehlerereignis (Test)
- [x] Äußerung, die im Mute beginnt, wird nicht mitgeschnitten (Test)
- [ ] Gerätetest: PO bestätigt am echten Mikrofon, dass die Quelle `echo-cancel` genutzt wird

## Notizen & Entscheidungen
- 2026-12-17: aus Kritiker-Review TASK-020 angelegt.
- 2026-12-18: F-01..F-04 umgesetzt (Quellbindung über `pactl list source-outputs`, Restzeit-Zeitgeber in `aufraeumen()`, Fehlerereignis `fehler`, Mute ab Sprachbeginn, Löschen nach „Debug aus“ beim Speichern); Tests in `tests/test_audio_in_haerten.py`. Offen: Gerätetest PO (letztes Kriterium), F-05 (Echo-Test ab 2,0 s, Mindestdauer Sprachbeginn) und F-06 (architecture.md 0,3 s, `block_s`).
- 2026-12-18: Nachbesserung nach Kritiker/G8: M-1 (Strom per finally schließen), M-2 (pactl mit LC_ALL=C), F-02/F-04 (Tests, aufraeumen im try). Nicht umgesetzt, als Notiz: N-1 (Bindung nur beim Start geprüft), N-2 (getattr fail-open; `bindung_pruefen` in den Port Audioquelle aufnehmen), N-4, F-03 (Gesamtfrist für pactl), Reste F-05/F-06 (Echo-Test ab 2,0 s, Mindestdauer Sprachbeginn, architecture.md 0,3 s/block_s).
- 2026-12-18 Prüfung: Kritiker bestanden (`docs/reviews/REVIEW-2026-12-18-task-057.md`); Security-Audit G8 zuerst zurück (M-1 Mikrofon-Strom blieb nach Fehler offen, M-2 pactl-Parser bei deutscher Ausgabe), nach Nacharbeit 5d4f6f2 bestanden (`docs/reviews/SECURITY-2026-12-18-task-057.md`). Offen für den PO: Gerätetest am echten Mikrofon (Quelle `echo-cancel`; dabei messen, nach wie vielen pactl-Versuchen der Strom erscheint). Restfunde als Backlog: TASK-073.
