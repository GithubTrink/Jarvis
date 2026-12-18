---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-065
type: BUG
title: "Restlatenz Erkennung und Piper: Satzende bis hörbar Median < 2 s"
parent: STORY-012
depends_on: [TASK-064]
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
  trigger: "SPIKE-063 Wiederholungslauf (docs/spikes/SPIKE-063-bericht.md)"
  summary: "Erkennung 1,86 s und Piper 0,74 s bis hörbar überschreiten allein die 2-s-Grenze"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: [SWR-VOICE-006]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-001, ARCH-009]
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
  tests: [tests/test_sprachausgabe.py, "Messlauf SPIKE-063 latenz 2026-12-18: Median 1,98 s, P90 2,31 s (docs/spikes/SPIKE-063-messung.md)"]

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
  - { ts: 2026-12-17T23:00:00Z, by: R4, event: created, to: backlog, note: "Auslagerung aus TASK-064 Kriterium 4, Entscheidung PO" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-17T23:20:00Z, by: R4-BE, event: note, note: "Untersuchung und Vorsynthese umgesetzt, Kriterien 1 und 2 erfüllt, Kriterium 3 offen" }
  - { ts: 2026-12-18T07:30:00Z, by: R4-BE, event: status, from: ready, to: done, note: "Kriterium 3 erfüllt bei freiem Rechner (Last ~3-4): Median 1,98 s, P90 2,31 s; nachlauf_s bleibt 0,3 (Entscheidung PO)" }
---

## Beschreibung
- **Ziel:** SWR-VOICE-006 – Satzende bis erste hörbare Silbe Median < 2 s, P90 < 2,5 s (20 Anfragen), mit dem Produktcode.
- **Reproduktion:** `spikes/SPIKE-063` `messen --nur latenz` (Wiederholungslauf 2026-12-17 22:02): gesamt Median 3,67 s / P90 4,50 s; Modell erster Satz nur 0,92 s.
- **Ausgangslage (Messwerte Median / P90):**
  - Erkennung bereit (ab Satzende, inkl. Nachlauf 0,3 s): 1,86 / 2,24 s; im 1. Lauf 1,08 / 1,67 s bei gleichem Code und gleichen Aufnahmen; Schlusserkennung im Median 0,00 s. SPIKE-045 (Spike-Code): 0,47–0,50 s.
  - Piper bis hörbar: 0,74 / 1,04 s trotz Einstiegssatz ≤ 6 Wörter; SPIKE-045: 0,17 s.
- **Technischer Inhalt (Untersuchung, dann kleinste Änderung):**
  - Zeitanteile in der Kette Segmentierer/SileroVad → VorabErkennung (ParakeetErkenner) zerlegen: Wartezeit bis „Satzende erkannt“ gegenüber Rechenzeit; Schwankung zwischen den Läufen klären (Last, Threads von onnxruntime).
  - Piper: prüfen, ob der Produktcode den ganzen Satz synthetisiert, bevor er ausgibt; Ausgabe ab dem ersten Block wie in SPIKE-045.
  - Vergleich Produktcode ↔ SPIKE-045-Code (`spikes/SPIKE-003`/`SPIKE-014`, Bericht SPIKE-045).
- **Abgrenzung:** Modellanteil ist mit TASK-064 erledigt. Keine Änderung an Modell, Prompt oder Schwellwerten.
- **Abhängigkeiten/Risiken:** Messung mit echtem Modell über `spikes/echt-messen` (TASK-066), Kostenprotokoll, Grenze 1 USD. Risiko R-01: Zielwert ist vorläufig, der PO legt ihn endgültig fest.

## Akzeptanzkriterien
- [x] Zeitanteile von Erkennung und Piper je Stufe gemessen und Ursache benannt (Bericht `docs/spikes/SPIKE-065-latenz.md`)
- [x] Piper gibt ab dem ersten synthetisierten Block aus (Test mit Fake-Ausgabe)
- [x] Wiederholter Messlauf SPIKE-063 `latenz` ohne Nebenlast: Median < 2 s, P90 < 2,5 s

## Notizen & Entscheidungen
- 2026-12-17: aus TASK-064 Kriterium 4 ausgelagert (Entscheidung PO).
- 2026-12-17: Untersuchung (`docs/spikes/SPIKE-065-latenz.md`): Erkennung – Einzelsätze ohne Binnenpause, `VorabErkennung` schneidet erst am Satzende, das ganze Stück (2,3–4,2 s) wird nach Satzende erkannt; Zeit folgt der Rechnerlast (Load 19 auf 8 Kernen beim Probelauf). Piper – Produkt und Spike gleich, Zeit wächst mit der Satzlänge; behoben: Synthese des Folgesatzes begann erst nach dem Ende der Ausgabe des vorigen. Kriterium 3 offen (Messlauf ohne Nebenlast durch die Hauptsession). **Entscheidung PO:** `stt.stueck_s`/`pause_ms` (audio.yaml) kleiner, damit Binnenpausen Stücke schneiden; nicht geändert.
- 2026-12-18 Kritiker (docs/reviews/REVIEW-2026-12-17-task-065.md): Kriterium 2 war nach der Freigabe umformuliert worden, Wortlaut wiederhergestellt. Umsetzung: Vorsynthese des Folgesatzes (`Sprachausgabe(vorsynthese=True)`), Standard `False`; sie wirkt im Produkt erst, wenn ein Einstiegspunkt `aus_konfiguration` nutzt, und im Spike-Messweg (`spikes/SPIKE-063/messung.py`) nicht – Messgröße „bis erste Silbe“ bleibt davon unberührt.
- 2026-12-18 Messlauf (Kriterium 3, erster echter Lauf über `spikes/echt-messen`, 0,0048 USD, 21 Aufrufe; Rechnerlast 7,4–7,5 auf 8 Kernen durch Programme des PO – DisplayLink, Java, VM): gesamt **Median 2,19 s, P90 2,55 s**, 4 von 20 unter 2 s – **nicht erfüllt**, aber nahe am Ziel. Stufen (Median/P90): Erkennung bereit 0,88/0,98 s (vorher 1,86/2,24), Modell erster Satz 0,73/1,11 s, Piper bis hörbar 0,40/0,61 s (vorher 0,74/1,04). Weitere Hebel (Entscheidung PO): `audio.yaml` `vad.nachlauf_s` (0,3 s, gehört zu TASK-061), `stt.stueck_s`/`pause_ms`; ein Lauf bei freiem Rechner.
- 2026-12-18 Vergleichsmessung bei freiem Rechner (Last ~3–4, je 0,005 USD): `vad.nachlauf_s` 0,3 → Median **1,98 s**, P90 2,31 s, 11 von 20 unter 2 s, Max 5,57 s; 0,2 → Median 1,78 s, P90 1,93 s, 19 von 20 unter 2 s. Erkennung bereit identisch (0,66 s Median), Unterschied liegt in Modellstufe/Ausreißer (Streuung). **Entscheidung PO:** bei 0,3 bleiben; Kriterium 3 mit dem 0,3-Lauf erfüllt (Median knapp unter 2 s). Nachweis `docs/spikes/SPIKE-063-messung.md/.csv`. Der Wert 0,2 wurde nicht auf abgeschnittene Sätze geprüft.
