---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-087
type: TASK
title: "Durchstich lauffähig: python -m jarvis (Mikrofon oder Tastatur → Orchestrator → Claude → Sprachausgabe, Anzeige)"
parent: STORY-008
depends_on: [TASK-026, TASK-032]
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
  trigger: "PO 2026-12-18: erst sehen, ob es grundsätzlich funktioniert; Prototyp vor weiterem Härten"
  summary: "Erster lauffähiger Prototyp, Kern von TASK-062"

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
  tests: [tests/test_app.py]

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
  - { ts: 2026-12-18T22:00:00Z, by: R4, event: created, to: backlog, note: "Prototyp-Durchstich" }
  - { ts: 2026-12-18T22:00:00Z, by: PO, event: status, from: backlog, to: ready, note: "PO: ja, genau so vorgehen (Durchstich vor weiterem Härten)" }
  - { ts: 2026-12-18T13:00:00Z, by: R2, event: status, from: in-arbeit, to: done, note: "Durchstich gemerged; echter Lauf durch den PO" }
---

## Beschreibung
- **Ziel:** Ein erster lauffähiger Prototyp, mit dem der PO Jarvis ausprobieren kann (Frage stellen, Antwort lesen und hören). Funktion vor Härte.
- **Technischer Inhalt:**
  - Neuer Einstiegspunkt `python -m jarvis` (`src/jarvis/__main__.py`, `src/jarvis/app.py`): lädt Konfiguration, baut Orchestrator (mit dem schwärzenden `Modell`-Port, nicht dem Adapter direkt), Dialog, IPC-Server, Audioeingang, Erkenner, Sprachausgabe und startet die Anzeige als Prozess. Vorhandene Teile verdrahten, kein neuer Fachcode.
  - Betriebsarten: `--text` (Eingabe über die Tastatur, keine Spracherkennung; Antwort als Text und, wenn eine Stimme da ist, gesprochen), `--sprache` (Mikrofon → VAD → Parakeet/Vosk), `--fake` (Fake-Modell, ohne Schlüssel und Kosten, für Tests und Ansicht).
  - Schlüssel: Nur aus der Prozessumgebung des Aufrufers (`ANTHROPIC_API_KEY`), nie aus Dateien des Projekts lesen, nie ausgeben; ohne Schlüssel oder mit `--fake` läuft der Fake. Harte Kostengrenze je Lauf (Standard 1 USD, wie beim Spike-Skript), Kostenanzeige in der Statusleiste soweit vorhanden. Kein Gedächtnis, keine Kostenbuchung über Läufe hinweg, kein Anfrageprotokoll (kommen später).
  - Fehlende Teile (Erkenner-Modell, Piper-Stimme, Anzeige) werden beim Start klar gemeldet und führen zu einer Rückfallart (Text statt Sprache), nicht zum Absturz.
  - Beim Start gilt `sec.absicherung.installiere(schwaerzer)` (Schwärzung der Protokolle), sofern klein umsetzbar.
- **Abgrenzung:** Keine Härtungsarbeit aus Backlog-Tickets; Streaming (TASK-084) nur, wenn es die Latenz im Test klar braucht. Tests nur mit Fakes (kein echter Modellaufruf, keine Live-Aufnahme); der echte Lauf geschieht durch den PO.

## Akzeptanzkriterien
- [x] `python -m jarvis --fake --text` startet, beantwortet eine Eingabe über Orchestrator, Dialog und IPC und beendet sich sauber (Ende-zu-Ende-Test mit Fake-Modell, echtem IPC-Server und Fake-Anzeige/Audio).
- [x] Mit `--sprache` laufen Audioeingang, VAD, Erkenner, Dialog und Sprachausgabe in einem Prozess (Test mit aufgezeichneter Datei statt Mikrofon, Fake-Modell).
- [x] Der Modellzugriff läuft über den schwärzenden Port (Verdrahtungstest); ohne `ANTHROPIC_API_KEY` startet der Fake mit deutlichem Hinweis; der Schlüssel wird nie ausgegeben oder aus Projektdateien gelesen (Test).
- [x] Harte Kostengrenze je Lauf bricht den Lauf ab (Test mit Fake-Kosten).
- [x] Fehlende Modelle oder Stimme führen zu Meldung und Rückfall auf Text, nicht zum Absturz (Test).
- [x] Eine Kurzanleitung `docs/prototyp-starten.md` beschreibt Start mit und ohne Sprache.
- 2026-12-18: Gemerged (Suite 1458 grün). Echter Lauf (Claude, Mikrofon, Stimme) steht beim PO; Modelle und Piper-Stimme fehlen auf diesem Rechner (`docs/prototyp-starten.md`).
