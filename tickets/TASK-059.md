---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-059
type: TASK
title: "Spracherkennung nachschärfen: VAD anschließen, Prüfsummen erzwingen, Steuerwort, Kleinigkeiten"
level: B
parent: STORY-012
depends_on: [TASK-020, TASK-021]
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
  trigger: "Kritiker TASK-021 (docs/reviews/REVIEW-2026-12-17-task-021.md)"
  summary: "Kritiker F-03, F-04, F-06, F-07, R2-01, Wächtertest"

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
  - { ts: 2026-12-17T21:45:00Z, by: R4, event: created, to: backlog, note: "Funde Kritiker TASK-021" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: ready, note: "Bewertung der offenen Tickets durch PO 2026-12-18: auf die Erkennung des Rufnamens (Jarvis) zuschneiden" }
---

## Beschreibung
- **Ziel:** Vorab-Erkennung im Betrieb mit der Silero-VAD, Modellprüfung zwingend, Steuerwort-Abgleich ohne Nebenwirkung.
- **Technischer Inhalt:**
  - F-04 (mittel): `VorabErkennung` (`src/jarvis/voice/stt.py`) an `vad.py` anschließen (Rahmen 512); fehlende VAD fällt auf statt still auf Pegel zurückzufallen.
  - F-03 (mittel): `pruefe_modell` (`einrichtung.py`) verlangt alle Modellteile in `sha256.json`; Einrichtung einmal am fp32-Modell ausführen, Referenztest mit Prüfung wiederholen.
  - F-06: `steuerwort.py` gibt ohne Ersetzung den Originaltext zurück; Negativtests („Nur Mut“, „Wie spät ist es?“).
  - F-07: int32 richtig skalieren; Testname int16 korrigieren; Puffer ohne quadratisches Kopieren; `HF_HUB_OFFLINE` ohne Änderung der Prozessumgebung; angebrochener Rahmen in `abschliessen` festlegen.
  - R2-01: Docstring `tests/test_stt_referenz.py:4` korrigieren (läuft jetzt in ci/local).
  - Wächtertest: direkte `subprocess.run`/`Popen` in `src/` außerhalb `jarvis/sec/umgebung.py` → rot (A-9).

## Akzeptanzkriterien
- [x] (bereits erfüllt: VAD in `audio_in.py`, `VorabErkennung` existiert nicht mehr) Vorab-Erkennung nutzt im Betrieb die Silero-VAD; ohne VAD Fehler statt Pegel-Rückfall (Test)
- [x] Modell mit fehlendem Teil in `sha256.json` wird abgewiesen (Test)
- [x] (durch TASK-094 `kanonisch`/`Befehlssatz`; test_befehle) „Wie spät ist es?“ kommt unverändert zurück (Test)
- [x] Wächtertest (Ausnahmen: app.py, messung_stt.py) findet direkte Prozessstarts außerhalb `sec/umgebung.py` (Test)

## Notizen & Entscheidungen
- 2026-12-17: aus Kritiker-Review TASK-021 (Runden 1 und 2) angelegt.
- 2026-12-18 PO: ready – Bewertung der offenen Tickets durch PO 2026-12-18: auf die Erkennung des Rufnamens (Jarvis) zuschneiden
- 2026-12-18 erledigt: `pruefe_modell` verlangt Einträge für alle Modellteile; Wächtertest für direkte Prozessstarts. Kriterien 1 und 3 waren durch TASK-020/094 schon erfüllt. Rest (F-07 Kleinigkeiten) nicht umgesetzt, da der Code (steuerwort.py, VorabErkennung) nicht mehr existiert. Hinweis: die installierte Parakeet-Einrichtung muss `sha256.json` mit allen Teilen haben, sonst meldet der Start „Prüfsumme fehlt“.
