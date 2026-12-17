---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-043
type: SPIKE
title: "Erkennungsgüte auf 50 Aufnahmen: Parakeet-Fassung und Grenze für SWR-VOICE-002"
parent: EPIC-002
depends_on: [SPIKE-041]
sprint: null
release: "0.1.0"
timebox_days: 2

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R3
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "PO 2026-12-16: Fenster einstellbar mit 10 s, 30 weitere Sätze aufnehmen (Option C)"
  summary: "Referenzsatz auf 50 Aufnahmen erweitern, Wortfehler je Erkenner messen (Parakeet v3 / deutsch, whisper-base als Bezug)"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-006, SWR-VOICE-003]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-010, ARCH-011, ARCH-012, ARCH-017]
  adr: [ARCH-001, ARCH-002, ARCH-003]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: INT
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis]
  tests: []

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: medium
  safety_relevant: false
  security_relevant: false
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
  - { ts: 2026-12-16T21:17:38Z, by: PO, event: created, to: ready, note: "Option C" }
  - { ts: 2026-12-16T21:17:38Z, by: R4, event: status, from: ready, to: implementation }
  - { ts: 2026-12-17T15:00:00Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Belastbare Grundlage für die Parakeet-Fassung (mehrsprachig oder deutsch) und die Grenze von SWR-VOICE-002 (bisher ≈ 125 Wörter, 1 Wort ≈ 0,8 Prozentpunkte).
- **Ausgangslage (SPIKE-041):** Wortfehler ohne Zahlensätze 10 s 16,8 %, 20 s 14,4 %, 30 s 13,6 %; Grenze 15 %.
- **Technischer Inhalt:** 30 neue Sätze `spikes/SPIKE-003/saetze-2.txt` (21–25 Befehle, 26–45 Fragen, 46–48 Zahlensätze, 49–50 länger als 10 s); Aufnahme mit `aufnahme.py saetze --datei saetze-2.txt` (PO, Aufnahmen bleiben lokal); Auswertung offline `spikes/SPIKE-014/alternativen.py messen` (whisper-base, Parakeet v3, Parakeet deutsch, Whisper-turbo deutsch); `guete.py` (Fenster) ist seit dem Wechsel auf Parakeet überholt.
- **Abgrenzung:** Keine Modellaufrufe, keine Kosten.

## Akzeptanzkriterien
- [x] 30 weitere Aufnahmen des PO liegen vor (s21–s50, nur lokal)
- [x] Wortfehler ohne Zahlensätze und Fachbegriffe je Erkenner (Parakeet v3, Parakeet deutsch; whisper-base als Bezug) auf allen 50 Aufnahmen gemessen (`docs/spikes/SPIKE-044-alternativen.md`)
- [x] Empfehlung für die Parakeet-Fassung und die Grenze von SWR-VOICE-002 (Vorschlag ≤ 8 %) liegt dem PO vor

## Notizen & Entscheidungen
- 2026-12-16: Entscheidung PO: Fenster einstellbar, Start 10 s; 30 weitere Sätze. Auswerteskript auf den 20 vorhandenen Aufnahmen geprüft (10 s: 16,8 %, wie SPIKE-041).
- 2026-12-17: Kriterien 2 und 3 auf Wunsch des PO umgeschrieben (Wechsel auf Parakeet, ARCH-001 Nachtrag 2026-12-17): statt Fenster 10/20/30 s jetzt Vergleich der Parakeet-Fassungen mit `alternativen.py`.
- 2026-12-17: Auswertung auf 50 Aufnahmen (369 Wörter ohne Zahlensätze): whisper-base 21,1 % · Parakeet deutsch 4,9 % · **Parakeet v3 4,1 %** (Befehle 0 %) · Whisper-turbo-de 7,6 %. Bericht `docs/spikes/SPIKE-044-bericht.md` Abschnitt „Ergebnis auf 50 Aufnahmen“. Empfehlung an den PO: Parakeet v3, Grenze SWR-VOICE-002 ≤ 8 % – Entscheidung beim PO.
- 2026-12-17: **PO-Entscheidung: Parakeet v3 freigegeben, Grenze SWR-VOICE-002 ≤ 8 % bestätigt.** Eingetragen in ARCH-001, requirements/software.yaml (Fachbegriffe auf 50 Aufnahmen: ≥ 24 von 33, gleicher Anteil wie 10/14), TASK-021, third-party.md.
- 2026-12-17: PO bestätigt Fachbegriff-Schwelle ≥ 24 von 33.
