---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-092
type: TASK
title: "Sprachausgabe auf Englisch und Französisch"
level: A
parent: STORY-008
depends_on: [TASK-91]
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
  trigger: "PO 2026-12-18: Jarvis versteht Französisch, spricht aber nur Deutsch"
  summary: "Sprachausgabe auf Englisch und Französisch"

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
  tests: [tests/test_orchestrator.py]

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
  - { ts: 2026-12-18T17:00:00Z, by: PO, event: created, to: implementation, note: "PO-Wunsch Layout Kernfenster" }
  - { ts: 2026-12-18T18:30:00Z, by: PO, event: status, from: review, to: done, note: "Gerätetest bestätigt: Englisch und Französisch werden gesprochen" }
---
# TASK-092 – Sprachausgabe auf Englisch und Französisch

## Beschreibung
- Ziel: Jarvis antwortet in der Sprache des Nutzers (de, en, fr) und spricht mit der passenden Piper-Stimme.
- Technik: Prompt erlaubt Antwort in der Sprache des Nutzers; `voice/sprache.py` erkennt die Sprache des Sprechtexts offline; `MehrsprachigeSynthese` lädt Stimmen erst bei Bedarf, Rückfall auf die deutsche Stimme.
- Offen (PO): Stimmen `en_US-ryan-medium` und `fr_FR-siwis-medium` herunterladen (Befehle in `docs/model-setup.md`), Modellkarte prüfen. Die Spracherkennung (Parakeet) versteht Französisch bereits; Befehle (stopp, weiter …) bleiben deutsch.

## Akzeptanzkriterien
- [x] Spracherkennung des Texts (de/en/fr) mit Tests
- [x] Stimme je Sprache, lazy geladen, Rückfall auf Standardstimme
- [x] Konfiguration `audio.stimmen`
- [x] Gerätetest: englische und französische Antwort hörbar – vom PO am 2026-12-18 bestätigt („funktioniert sehr gut“)
