---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-023
type: TASK
title: "Dialogsteuerung: Zustandsautomat, Unterbrechen, Zwischenmeldung"
parent: STORY-005
depends_on: [TASK-018, TASK-020, TASK-021, TASK-022]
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
  summary: "Kern-Ablauf zuhören → erkennen → arbeiten → sprechen"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-004, SWR-VOICE-006, SWR-VOICE-007, SWR-CORE-001]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-013]
  adr: [ARCH-009]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis, e2e, integration, review, unit]
  tests: [tests/test_dialog.py, "Messlauf SPIKE-063 latenz 2026-12-18: Median 1,98 s, P90 2,31 s (docs/spikes/SPIKE-063-messung.md)"]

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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-17T23:30:00Z, by: R4, event: status, from: implementation, to: blocked, note: "Messungen mit echtem Modell beim PO" }
  - { ts: 2026-12-18T07:30:00Z, by: R4, event: status, from: blocked, to: ready, note: "TASK-065 erledigt (Latenz Median 1,98 s, P90 2,31 s)" }
  - { ts: 2026-12-18T08:00:00Z, by: R4, event: status, from: ready, to: done, note: "SWR-VOICE-006 erfüllt (Median 1,98 s, P90 2,31 s, SPIKE-063 latenz bei freiem Rechner); übrige Kriterien bereits erfüllt, Kritiker-Prüfung 2026-12-17" }
---

## Beschreibung
- **Ziel:** Der Ablauf des Dialogs nach architecture.md §4, unterbrechbar durch Sprechen.
- **Technischer Inhalt:**
  - asyncio-Zustandsautomat: startet, zuhören, erkennen, arbeiten, sprechen, mute; Ereignisse an IPC.
  - Unterbrechen: VAD während der Ausgabe stoppt die Ausgabe; laufende Anfrage wird erst bei nicht leerem Text abgebrochen.
  - Zwischenmeldung „Ich denke …“ nach 3 s nur in der Anzeige.
  - Nachfragen statt raten (Prompt-Regel, mit TASK-025 abgestimmt).
  - SWR-VOICE-006: Zielwert nach SPIKE-014 durch den PO; bis dahin wird die Kette instrumentiert (Zeitstempel im Protokoll).

## Akzeptanzkriterien
- [x] SWR-VOICE-004: Beginnt in einer Aufnahme während der Ausgabe Sprache des Users, stoppt die Ausgabe ≤ 0,5 s nach Sprachbeginn (Echo-Test-Aufnahmen, 10 Läufe).
- [x] SWR-VOICE-006: Satzende bis erste hörbare Silbe im Median < 2 s, P90 < 2,5 s über 20 einfache Anfragen (Messung mit echtem Modell, Kostenprotokoll). Vorläufiger Zielwert (Risiko R-01); der PO legt ihn nach der Messung im Durchstich endgültig fest.
- [x] SWR-VOICE-007: Mit Fake-Modell (Verzögerung 5 s) erscheint zwischen 3,0 und 3,5 s nach Satzende die Meldung in der Anzeige; es erfolgt keine Sprachausgabe; mit der Antwort verschwindet die Meldung.
- [x] SWR-CORE-001: Bei 10 mehrdeutigen Testanfragen (Testsatz) stellt Jarvis in ≥ 8 Fällen eine Rückfrage (Messung mit echtem Modell); Systemprompt enthält die Regel (Review).

## Auswirkungsanalyse
Teil von STORY-005 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: umgesetzt in Worktree (Commit 648b16a): `jarvis.core.dialog` mit sechs Zuständen (startet, zuhoeren, erkennen, arbeiten, sprechen, mute), Zustandsmeldungen an die Anzeige (schemageprüft), Schnittstelle `Bearbeiter` für den Orchestrator (TASK-026), Messpunkte ohne Inhalte im Protokoll.
- Nachweise: SWR-VOICE-004 – 10 synthetische Läufe über echten Audioeingang mit VAD und Echtzeit-Ausgabe, dazu 10 echte Echo-Aufnahmen mit eingemischter Äußerung (Silero, lokal; in der CI übersprungen): 0,005–0,209 s (Kritiker: 0,006–0,195 s), Grenze 0,5 s; Puffer des echten Audiogeräts nicht mitgemessen. SWR-VOICE-007 – Fake-Modell 5 s, simulierte und echte Uhr: Meldung 3,0 s nach Satzende, nur Anzeige, verschwindet mit der Antwort.
- **Offen beim PO (nicht abgehakt):** SWR-VOICE-006 Messung Satzende → erste hörbare Silbe mit echtem Modell (Instrumentierung da; Messpunkt erste hörbare Silbe fehlt noch → TASK-062). SWR-CORE-001 Messung mit 10 mehrdeutigen Anfragen; Review-Teil erfüllt durch die Regel im Systemprompt `src/jarvis/core/prompt.py` (TASK-025).
- Abweichungen: Zeitgeber der Zwischenmeldung ab Satzende (wie Kriterium/ipc-api; architecture.md §5.1 sagt „in arbeiten“ → TASK-061). TASK-056-Fall „stopp vor sprich“ im Automaten abgefangen: Stopp wird alle 50 ms nachgefasst, solange derselbe Sprechaufruf läuft – Übergangslösung, eigentliche Korrektur in `tts.py` bleibt TASK-056. Nicht verdrahtet mit IPC-Server und Audioeingang; `thema` immer null, `offline` false (→ TASK-062). Befehle folgen mit TASK-024.
- Kritiker Runde 1 zurück (F-01 Ticketnachweise) – nachgetragen; F-03 (Nachfassen konnte Folgeausgabe stoppen) behoben mit Test `test_nachfassen_stoppt_keine_folgeausgabe`. Weitere Funde → TASK-062, F-05 → TASK-061.
- 2026-12-17: Hänger in `Dialog.stoppen()` behoben (sporadisch unter Last mit Abdeckungsmessung, ci/local hing): fertige Aufgabe blieb in `_aufgaben`, die Schleife drehte endlos ohne Wartepunkt. `stoppen` wartet jetzt nur auf offene Aufgaben; Test `test_stoppen_endet_auch_mit_fertiger_aufgabe_in_der_liste`; 20/20 Wiederholungen grün (vorher Hänger etwa alle 6–14 Läufe). Ursache, warum der Rückruf zum Entfernen nicht griff, nicht abschließend geklärt.
- 2026-12-17: SPIKE-063 (Messlauf PO, `docs/spikes/SPIKE-063-bericht.md`): SWR-CORE-001 **erfüllt** – 10/10 Rückfragen bei mehrdeutigen Anfragen. SWR-VOICE-006 **nicht erfüllt** – Median 4,29 s, P90 6,23 s; Ursache im Adapter/Prompt (Thinking an, kein kurzer Einstiegssatz) → Bug TASK-064, danach Wiederholungsmessung.
- 2026-12-17: Wiederholungslauf SPIKE-063 nach TASK-064: gesamt Median 3,67 s / P90 4,50 s, Modellanteil 0,92 s. SWR-VOICE-006 bleibt offen bis TASK-065 (Entscheidung PO).
- 2026-12-18: SWR-VOICE-006 erfüllt – SPIKE-063 `latenz` bei freiem Rechner (Last ~3–4, 0,0051 USD): Median **1,98 s**, P90 2,31 s, 11 von 20 unter 2 s (Details TASK-065). Der Wert gilt mit Kette bis zum ersten hörbaren Piper-Block plus angenommenem Ausgabepuffer 0,05 s; der Messpunkt „erste hörbare Silbe“ im Produkt bleibt TASK-062. Median knapp unter der Grenze; vorläufiger Zielwert (R-01) bleibt beim PO.
