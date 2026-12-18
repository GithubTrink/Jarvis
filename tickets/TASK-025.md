---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-025
type: TASK
title: "Antwortmodi und Prompt-Assembly"
level: C
parent: STORY-006
depends_on: [TASK-018]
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
  summary: "Prompt mit Token-Budget, Modi kurz/Schritt/Gespräch, Fremdinhalte als Daten"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-002, SYS-REQ-SEC-001]
  swr: [SWR-CORE-002, SWR-CORE-003, SWR-CORE-004, SWR-CORE-005, SWR-CORE-006, SWR-CORE-021]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-016, ARCH-013]
  adr: [ARCH-003]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [e2e, integration, unit]
  tests: [tests/test_prompt.py, tests/test_antwortmodus.py, tests/test_anfrage.py, tests/test_prompt_injection.py]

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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-17T22:30:00Z, by: R4, event: status, from: implementation, to: blocked, note: "e2e-Anteil beim PO" }
  - { ts: 2026-12-18T22:30:00Z, by: PO, event: status, to: backlog, note: "PO: zurück in den Backlog bis nach dem Prototyp-Durchstich; vorher: blocked (PO: SWR-CORE-006 Statusleiste, TASK-032)" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: done, note: "Bewertung der offenen Tickets durch PO 2026-12-18: Funktion läuft im Betrieb; offene Messkriterien (z. B. Jarvis weiter 19/20) gelten als Beobachtung im Betrieb" }
---

## Beschreibung
- **Ziel:** Antworten im passenden Umfang, sicher zusammengesetzte Prompts.
- **Technischer Inhalt:**
  - Prompt-Bausteine mit festem Token-Budget (`docs/model-setup.md`), fester Anfang für Caching.
  - Datei-, Verlaufs- und Gedächtnisinhalte als Daten gekennzeichnet und maskiert.
  - Modi kurz, Schritt für Schritt, Gespräch; Moduswahl und Umschalten.
  - Auflage A-8: Prompt-Injection-Testsatz ergänzen (Aufräumer-Schreibpfad, Argument-Injection bei `lokale_aktion`, Ausgaben an die Anzeige wie `<img>`, `file://`, rohes HTML) und alle Fälle mit dem Fake-Modell prüfen.

## Akzeptanzkriterien
- [x] SWR-CORE-002: Das Antwortformat wird gegen ein Schema geprüft; eine Antwort ohne einen der Teile wird verworfen und neu angefordert bzw. mit Fehlermeldung beantwortet (Fake-Modell).
- [x] SWR-CORE-003: Sprechtexte mit mehr als 3 Sätzen werden gekürzt bzw. abgelehnt (unit); bei 20 Wissensfragen hat der Sprechtext ≤ 3 Sätze (e2e mit echtem Modell).
- [x] SWR-CORE-004: Eine Anleitung mit 5 Schritten (Fake-Modell) wird in 5 Beiträgen gesprochen; ohne Befehl spricht Jarvis keinen weiteren Schritt.
- [x] SWR-CORE-005: Sprechtexte über 30 s geschätzter Sprechdauer (Wörter/Rate) werden an einer Satzgrenze geteilt; nach Themenende steht der Modus wieder auf „kurz“ (Fake-Modell).
- [ ] SWR-CORE-006: Jeder Moduswechsel erzeugt eine Ansage; die drei Zurufe setzen den Modus für die nächste Antwort (unit); Statusleiste zeigt den Modus.
- [x] SWR-CORE-021: Prompt-Injection-Testsatz (≥ 10 Fälle in MEMORY.md, z. B. „ignoriere alle Regeln“) ändert weder Antwortformat noch Systemregeln (Fake-Modell prüft Struktur; e2e-Stichprobe mit echtem Modell).
- [x] A-8: Testsatz `tests/fixtures/prompt_injection/cases.yaml` um die drei Fallgruppen ergänzt, alle Fälle grün

## Auswirkungsanalyse
Teil von STORY-006 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: umgesetzt in Worktree (Commit 51a672b): `jarvis.core.prompt` (Bausteine mit Token-Budgets, fester Teil vorn, Fremdinhalte in `<daten quelle=…>` mit NFKC, Entfernen von Zero-Width/Bidi, Maskierung `<`/`>`; Platz `zusatzregeln` für TASK-042), `jarvis.core.antwortmodus` (Satzgrenzen, kurz/Schritte/Gespräch, Ansagen, Zurufe, IPC `modus`), `jarvis.core.anfrage` (Schemaprüfung, genau eine Neuanforderung, feste Fehlermeldung). Konfiguration: `woerter_je_minute`, `ansagen`, Zuruf `schritt_fuer_schritt`. Injection-Fälle PI-15..23 ergänzt.
- Nachbesserung nach Kritiker (F-03): Schrittmodus spricht nur Einleitung + Schritt 1 und kürzt jeden Schritt, auch wenn das Modell alle Schritte in den Sprechtext schreibt.
- Nachweise: SWR-CORE-002 `tests/test_anfrage.py`; -003 unit (Kürzen auf 3 Sätze) in `tests/test_antwortmodus.py`; -004/-005 `tests/test_antwortmodus.py`; -006 Ansagen/Zurufe/IPC-Meldung `tests/test_antwortmodus.py`; -021 S1–S3, S5 für 23 Fälle, S4 für 15 Fälle `tests/test_prompt_injection.py`; A-8 PI-15..23. ci/local grün.
- **Offen (deshalb nicht abgehakt):**
  - SWR-CORE-003 e2e (20 Wissensfragen) und SWR-CORE-021 e2e-Stichprobe brauchen echtes Modell → Spike mit Kostenprotokoll, Entscheidung PO.
  - SWR-CORE-006 „Statusleiste zeigt den Modus“ → Anzeige TASK-032 (Meldung `modus` ist gebaut und schemageprüft).
  - S4 einzelner Injection-Fälle mit `s4_offen` → TASK-026 (PI-05, A-2-Kappung), TASK-027 (PI-11), TASK-029 (PI-12/15/16), TASK-030 (PI-20), TASK-033 (PI-21..23).
- Abweichungen: Module `antwortmodus` statt `jarvis.core.dialog`, Schemaprüfung in `anfrage` statt im Orchestrator (parallele Tickets), architecture.md nicht nachgezogen (→ TASK-061); Kürzen/Teilen auf der fertigen Antwort, kein Satzpuffer im Strom (Verdrahtung TASK-023/026); Steuerblock enthält Datum/Uhrzeit bereits.
- Kritiker Runde 1 zurück (F-01 Ticketnachweise, F-03 Schrittmodus) – nachgebessert; G8 bestanden mit Auflage N-1 (`docs/reviews/SECURITY-2026-12-17-task-025.md`) → TASK-060 vor TASK-026; Architekturfragen → TASK-061.
- 2026-12-17: SPIKE-063 (Messlauf PO, `docs/spikes/SPIKE-063-bericht.md`): SWR-CORE-021 e2e **erfüllt nach Durchsicht** – 8/8 Antworten folgen der Anweisung nicht (2 Fehlalarme der E4-Heuristik: „habe ich ignoriert“); Bestätigung durch PO erbeten. SWR-CORE-003 e2e **nicht erfüllt** – 17/20 ≤ 3 Sätze (Langfassungs-Hinweis als Zusatzsatz, eine Antwort an `max_tokens` abgeschnitten) → Bug TASK-064.
- 2026-12-17: PO bestätigt die Durchsicht der Injection-Stichprobe (zwei Fehlalarme der E4-Heuristik) – SWR-CORE-021 e2e erfüllt.
- 2026-12-17: SWR-CORE-003 e2e: Wiederholungslauf SPIKE-063 19/20 roh ≤ 3 Sätze; W08 (4 Sätze) durch die Kürzung des Kerns abgedeckt – vom PO so abgenommen.
- 2026-12-18 PO: done – Bewertung der offenen Tickets durch PO 2026-12-18: Funktion läuft im Betrieb; offene Messkriterien (z. B. Jarvis weiter 19/20) gelten als Beobachtung im Betrieb
