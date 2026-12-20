---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-056
type: TASK
title: "Sprachausgabe: Fehlerpfad, Pegel-Ende, Stopp vor Start, Satzpause"
level: C
parent: EPIC-181
depends_on: [TASK-022]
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
  trigger: "Kritiker TASK-022 (docs/reviews/REVIEW-2026-12-17-task-022.md)"
  summary: "Kritiker F-02..F-05"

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
    - tests/test_sprachausgabe.py::test_ausnahme_in_synthese_beendet_die_senke_und_erreicht_den_aufrufer
    - tests/test_sprachausgabe.py::test_ausnahme_in_der_senke_beendet_die_senke_und_erreicht_den_aufrufer
    - tests/test_sprachausgabe.py::test_nach_fehler_wird_pegel_null_gemeldet
    - tests/test_sprachausgabe.py::test_nach_dem_letzten_satz_wird_pegel_null_gemeldet
    - tests/test_sprachausgabe.py::test_nach_abbruch_wird_pegel_null_gemeldet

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
  - { ts: 2026-12-17T20:30:00Z, by: R4, event: created, to: backlog, note: "Funde Kritiker TASK-022" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T17:30:00Z, by: R4, event: status, to: blocked, note: "PO: Option A zu Kriterium 3 (Umsetzung in dialog.py); Kriterien 1-3 erfüllt, Kriterium 4 wartet auf Piper-Stimme" }
  - { ts: 2026-12-18T22:30:00Z, by: PO, event: status, to: backlog, note: "PO: zurück in den Backlog bis nach dem Prototyp-Durchstich; vorher: blocked (PO: Piper-Stimme für Messung Kriterium 4)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Sprachausgabe (`src/jarvis/voice/tts.py`) robust bei Fehlern und sauber im Zusammenspiel mit Anzeige und Unterbrechen.
- **Technischer Inhalt:**
  - F-02: Wirft Synthese oder `senke.schreibe`, `leere()`/`ende()` trotzdem aufrufen (`try/finally`), Audiostrom schließen; Test für den Fehlerpfad.
  - F-03: Am Ende `bei_pegel(0)` melden, damit der Puls der Anzeige nicht stehen bleibt.
  - F-05: `stopp` vor Beginn von `sprich` nicht verlieren (Testfall mit ARCH-013/SWR-VOICE-004).
  - F-04: „Erster Satz ≤ 0,3 s“ messen; bei hörbaren Pausen zwischen Sätzen den nächsten Satz vorausschauend synthetisieren.
- **Abgrenzung:** Messung F-04 kann im Durchstich-/Latenzticket erfolgen.

## Akzeptanzkriterien
- [x] Ausnahme in Synthese oder Senke: Senke wird beendet, Ausnahme kommt beim Aufrufer an (Test)
- [x] Nach dem letzten Satz wird Pegel 0 gemeldet (Test)
- [x] `stopp` nach dem Einreihen und vor dem Start von `sprich` verhindert die Ausgabe (Test) – präzisiert durch PO, Option A, 2026-12-18
- [ ] Zeit bis zum ersten Audioblock für einen kurzen Satz gemessen und im Ticket notiert

## Notizen & Entscheidungen
- 2026-12-17: aus Kritiker-Review TASK-022 angelegt.
- 2026-12-17: Auflage Kritiker TASK-023 (R2-01): `dialog.py` fasst den Stopp alle 50 ms nach, solange `sprich` läuft. Nach der Korrektur in `tts.py` das Nachfassen entfernen oder ausdrücklich als zweite Sicherung behalten.
- 2026-12-18 (Teilstand, Agent): F-02 und F-03 umgesetzt (try/finally in `sprich`, Pegel 0 immer gemeldet; bestehender Test `test_pegel_je_block...` auf „Blöcke + 1“ angepasst). Messung F-04 mit Fake-Synthese/Fake-Senke: Zeit bis zum ersten Audioblock (Wand-Overhead der Sprachausgabe, ohne Synthese) 0,05 ms ohne / 0,2 ms mit Vorsynthese (22,05 kHz, Median von 20). Die Piper-Stimme liegt auf diesem Rechner nicht vor, die echte Synthesezeit ist daher NICHT gemessen. Kriterium bleibt offen.
- 2026-12-18: F-05 NICHT umgesetzt: Kriterium „`stopp` vor `sprich` verhindert die Ausgabe“ widerspricht dem bestehenden Test `test_stopp_gilt_nur_fuer_die_laufende_ausgabe` (stopp ohne laufende Ausgabe darf das nächste `sprich` nicht abbrechen). Entscheidung PO nötig.
- 2026-12-18 PO: Option A für Kriterium 3 – „stopp nach dem Einreihen und vor dem Start von sprich verhindert die Ausgabe“; Umsetzung in dialog.py (Generationszähler vor sprich, Nachfassen bleibt zweite Sicherung), tts.py und Port unverändert. Bestandstest test_stopp_vor_beginn_der_ausgabe_geht_nicht_verloren: Wartebedingung durch feste Wartezeit ersetzt (Ergebnisprüfung unverändert); Mutationsprobe ohne Nachfassen/Generationsprüfung rot. Kritiker Runde 2 fand zuerst eine vakuum-wahre Bedingung (R2-01), danach behoben (2c6d525).
- Kriterium 4 offen: nur mit Fakes gemessen; echte Messung braucht eine Piper-Stimme.
- Folgeticket TASK-080 (niedrige Funde F-01..F-03, R2-03).
