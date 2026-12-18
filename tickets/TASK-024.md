---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-024
type: TASK
title: "Befehlserkennung und Befehle"
level: C
parent: STORY-007
depends_on: [TASK-023]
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
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Befehle ohne Modell: stopp, mute, Hilfe, Schritte, Scrollen"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-003]
  swr: [SWR-CORE-007, SWR-CORE-008, SWR-CORE-009, SWR-CORE-010, SWR-CORE-011]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-014]
  adr: []
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis, integration, unit]
  tests: [tests/test_befehle.py]

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: low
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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-18T14:00:00Z, by: R4-BE, event: status, from: ready, to: blocked, note: "SWR-CORE-007/009/010/011 erfüllt (Kritiker G4/G7, G8 bestanden); SWR-CORE-008 Teil „Jarvis weiter in 19 von 20 Aufnahmen“ nur mit Fake-Erkenner belegt, echte Messung beim PO" }
  - { ts: 2026-12-18T22:30:00Z, by: PO, event: status, to: backlog, note: "PO: zurück in den Backlog bis nach dem Prototyp-Durchstich; vorher: blocked (PO: Messung „Jarvis weiter“ ≥ 19/20 Aufnahmen, Teil von SWR-CORE-008)" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: done, note: "Bewertung der offenen Tickets durch PO 2026-12-18: Funktion läuft im Betrieb; offene Messkriterien (z. B. Jarvis weiter 19/20) gelten als Beobachtung im Betrieb" }
---

## Beschreibung
- **Ziel:** Feste Befehle wirken lokal und sofort.
- **Technischer Inhalt:**
  - Normalisierung des erkannten Texts, Befehlsliste und Varianten aus `befehle.yaml`.
  - „Jarvis stopp“, Mute/„Jarvis weiter“ (Vosk), Wiederholen, Lauter, Leiser, Zurück, Anzeige schließen, Debug an/aus, Hilfe, Schrittbefehle, „weiter runter/hoch“ (SWR-UI-008, Kernseite).
  - Kurze Äußerungen („Stopp“, „Halt“, „Moment“) direkt nach einer Unterbrechung werden verworfen, ohne Modellaufruf.

## Akzeptanzkriterien
- [x] SWR-CORE-007: Alle Befehle der Befehlsliste funktionieren mit getrenntem Netz und ohne Modellaufruf; Wirkung ≤ 0,5 s nachdem die Erkennung den Befehl geliefert hat (Bezugspunkt ist das Erkennungsergebnis, nicht das Satzende).
- [ ] SWR-CORE-008: Im Mute werden 10 andere Äußerungen ignoriert und keine Audiodaten an Modell oder Cloud gegeben; „Jarvis weiter“ wird in ≥ 19 von 20 Aufnahmen erkannt; Statusleiste zeigt „Mute“.
- [x] SWR-CORE-009: Nach „Jarvis stopp“ endet die Ausgabe ≤ 0,5 s; eine laufende Anfrage an das Fake-Modell wird abgebrochen, ihre Antwort nicht mehr ausgegeben; „Stopp“ allein oder „Wann muss ich stoppen?“ löst den Befehl nicht aus; eine kurze Äußerung aus der konfigurierbaren Liste („Stopp“, „Halt“, „Moment“) direkt nach einer Unterbrechung führt zu keinem Modellaufruf.
- [x] SWR-CORE-010: Je Befehl ein Test mit erwarteter Wirkung; „Hilfe“ zeigt alle Befehle auf der Anzeige; kein Befehl beendet den Prozess.
- [x] SWR-CORE-011: Je Schrittbefehl ein Test auf einer Anleitung mit 5 Schritten (aktueller Schritt, Ausgabe, Anzeige).

## Auswirkungsanalyse
Teil von STORY-007 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-18 R4-BE: umgesetzt, nicht abgeschlossen (Kritiker/Audit/Merge offen). `src/jarvis/core/befehle.py` (Befehlssatz), Dialog-Anbindung, `befehle.yaml` (+Schrittbefehle, Scrollen, `verwerfen`); 70 Tests in `tests/test_befehle.py`. Offen: IPC-Nachricht `scrollen` fehlt im Schema (TASK-033); „Jarvis weiter“ ≥ 19/20 nur mit Fake-Erkenner belegt.
- 2026-12-18 Prüfung: Kritiker freigegeben (`docs/reviews/REVIEW-2026-12-18-task-024.md`), Security-Audit G8 bestanden (`docs/reviews/SECURITY-2026-12-18-task-024.md`). SWR-CORE-008 bleibt offen: der Test `test_swr_core_008_weiter_in_19_von_20_aufnahmen` belegt nur die Dialoglogik mit festem Erkenntnistext, keine Erkennungsrate; Messung mit 20 echten Aufnahmen und Vosk beim PO. Restfunde als Backlog: TASK-075.
- 2026-12-18 PO: done – Bewertung der offenen Tickets durch PO 2026-12-18: Funktion läuft im Betrieb; offene Messkriterien (z. B. Jarvis weiter 19/20) gelten als Beobachtung im Betrieb
