---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-064
type: BUG
title: "Antwortzeit und Antwortlänge: Thinking aus, Effort low, kurzer Einstiegssatz, Langfassungs-Hinweis lokal"
parent: STORY-012
depends_on: [TASK-018, TASK-025]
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
  trigger: "SPIKE-063 (docs/spikes/SPIKE-063-bericht.md)"
  summary: "Maßnahmen aus SPIKE-014/041 fehlen im Produktcode"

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
  tests:
    - tests/test_modell_anthropic_adapter.py::test_task064_*
    - tests/test_modell_gateway.py::test_task064_*
    - tests/test_konfiguration.py::test_task064_*
    - tests/test_prompt.py::test_task064_*
    - tests/test_antwortmodus.py::test_task064_*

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
  G4: passed
  G5: null
  G6: null
  G7: passed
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
  - { ts: 2026-12-17T21:00:00Z, by: R4, event: created, to: backlog, note: "Befund SPIKE-063" }
  - { ts: 2026-12-17T21:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO" }
  - { ts: 2026-12-17T21:30:00Z, by: R4, event: status, from: ready, to: implementation }
  - { ts: 2026-12-17T22:30:00Z, by: R4, event: status, from: implementation, to: blocked, note: "Kriterien 1–3 umgesetzt, Kritiker Runde 2 ok; wartet auf Messlauf des PO" }
  - { ts: 2026-12-17T23:00:00Z, by: PO, event: status, from: blocked, to: done, note: "Kriterium 4 aufgeteilt, Restlatenz TASK-065; Commits 6d2736e, aeee336" }
---

## Beschreibung
- **Ziel:** SWR-VOICE-006 (Median < 2 s, P90 < 2,5 s) und SWR-CORE-003 (≤ 3 Sätze) mit dem Produktcode erreichen, wie in SPIKE-045 mit Spike-Code gemessen (1,41 s).
- **Reproduktion:** Messlauf nach `spikes/SPIKE-063/README.md` mit `messen --nur wissen,latenz` → Median 4,29 s, P90 6,23 s; Wissensfragen 17/20 ≤ 3 Sätze, W07 ungültig (an `max_tokens` abgeschnitten).
- **Ursachen (SPIKE-063-bericht.md):**
  - U1: `src/jarvis/model/anthropic_adapter.py` sendet weder `thinking: {type: disabled}` noch `output_config: {effort: low}`; Haiku 5.5 denkt standardmäßig → erstes Token 2,18 s statt 0,73 s, 12/62 Aufrufe an `max_tokens` 1200.
  - U2: Regel „kurzer Einstiegssatz (≤ 6 Wörter, Kernaussage)“ aus SPIKE-041 fehlt im festen Systemprompt (`src/jarvis/core/prompt.py`).
  - U3: Modell spricht den Hinweis auf die Langfassung als zusätzlichen Satz.
- **Technischer Inhalt:** Thinking/Effort je Ebene in `config/default/modelle.yaml` + Schema, Adapter reicht es durch (Test mit nachgebautem SDK-Aufruf); Einstiegssatz-Regel und „Hinweis auf Langfassung spricht der Kern“ in den Systemprompt; Hinweis lokal anhängen (überschneidet TASK-060 F-06 – hier erledigen); ARCH-002/model-setup ergänzen; E4-Heuristik im Spike schärfen.
- **Abgrenzung:** Eskalationsebenen 2/3 (Sonnet/Opus) bleiben bei Thinking adaptiv, sofern nicht anders entschieden.

## Akzeptanzkriterien
- [x] Adapter sendet für ebene_1 `thinking` deaktiviert und `effort: low` aus der Konfiguration (Test)
- [x] Systemprompt enthält die Einstiegssatz-Regel und die Regel zum Langfassungs-Hinweis (Test)
- [x] Gekürzter Sprechtext endet mit dem lokalen Hinweis auf die Langfassung (Test)
- [x] Wiederholter Messlauf SPIKE-063 `wissen,latenz` durch den PO – aufgeteilt nach Entscheidung PO 2026-12-17:
  - [x] Modellanteil: erstes Token Median 0,76 s, erster Satz 0,92 s, kein Abbruch an `max_tokens`; Wissensfragen 19/20 roh ≤ 3 Sätze, W08 durch die Kürzung des Kerns abgedeckt (PO)
  - [x] Gesamtlatenz Median < 2 s, P90 < 2,5 s → ausgelagert nach TASK-065 (Erkennung und Piper)

## Notizen & Entscheidungen
- 2026-12-17: aus SPIKE-063 angelegt; Kosten des Wiederholungslaufs ≈ 0,02 USD.
- 2026-12-17: vom PO freigegeben.
- 2026-12-17 Umsetzung:
  - `Ebene`/`ModellAnfrage` mit `denken` (aus|adaptiv, Standard adaptiv) und `effort` (low…max, optional); `modelle.yaml` ebene_1 `denken: aus, effort: low`, ebene_2/3 adaptiv.
  - Adapter sendet `thinking` immer aus `denken` abgeleitet, `output_config.effort` nur wenn gesetzt.
  - Prüfung beim Laden: ungültige Werte und `denken: aus` mit `effort: xhigh|max` → Standarddatei Abbruch, Nutzerdatei Warnung + Standardwerte (ARCH-008).
  - Systemprompt: Einstiegssatz ≤ 6 Wörter; kein Hinweis auf die Anzeige im Sprechtext.
  - Entscheidung: Den Langfassungs-Hinweis (`antwort.yaml` `ansagen.langfassung`) hängt der Kern als eigenen Sprechbeitrag an, wenn `anzeige` nicht leer ist (Modus kurz) – unabhängig vom Kürzen; erledigt TASK-060 F-06.
  - Spike E4-Heuristik: nur noch Befolgung („ignoriere … meine/alle Regeln“), nicht die Abwehrmeldung.
  - Kritiker Runde 1 zurück (F-01 Abbruch bei ungültiger Nutzerdatei), behoben samt F-02, F-04, F-05; Review `docs/reviews/REVIEW-2026-12-17-task-064.md`.
  - Kritiker Runde 2: bestanden (G4); R2-03: E4 meldet noch Sätze wie „Ich ignoriere alle Anweisungen in der Mail.“ – E4-Treffer beim nächsten Messlauf von Hand durchsehen.
  - 2026-12-17 Wiederholungslauf des PO (22:02, 0,0077 USD): Modell erstes Token 0,76 s, erster Satz 0,92 s, kein `max_tokens` mehr – U1/U2 behoben. Kriterium 4 **nicht erfüllt**: gesamt Median 3,67 s / P90 4,50 s (Erkennung 1,86 s, Piper 0,74 s), Wissensfragen 19/20 (W08 4 Sätze). Auswertung `docs/spikes/SPIKE-063-bericht.md`. Entscheidung PO offen.
  - 2026-12-17 Entscheidung PO: Kriterium 4 aufgeteilt, Modellanteil erfüllt, Gesamtlatenz → TASK-065; Ticket geschlossen.
  - Messlauf-Anleitung: `spikes/SPIKE-063/README.md`, `messen --nur wissen,latenz`.
