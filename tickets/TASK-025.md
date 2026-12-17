---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-025
type: TASK
title: "Antwortmodi und Prompt-Assembly"
parent: STORY-006
depends_on: [TASK-018]
sprint: null
release: null
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: implementation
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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
---

## Beschreibung
- **Ziel:** Antworten im passenden Umfang, sicher zusammengesetzte Prompts.
- **Technischer Inhalt:**
  - Prompt-Bausteine mit festem Token-Budget (`docs/model-setup.md`), fester Anfang für Caching.
  - Datei-, Verlaufs- und Gedächtnisinhalte als Daten gekennzeichnet und maskiert.
  - Modi kurz, Schritt für Schritt, Gespräch; Moduswahl und Umschalten.
  - Auflage A-8: Prompt-Injection-Testsatz ergänzen (Aufräumer-Schreibpfad, Argument-Injection bei `lokale_aktion`, Ausgaben an die Anzeige wie `<img>`, `file://`, rohes HTML) und alle Fälle mit dem Fake-Modell prüfen.

## Akzeptanzkriterien
- [ ] SWR-CORE-002: Das Antwortformat wird gegen ein Schema geprüft; eine Antwort ohne einen der Teile wird verworfen und neu angefordert bzw. mit Fehlermeldung beantwortet (Fake-Modell).
- [ ] SWR-CORE-003: Sprechtexte mit mehr als 3 Sätzen werden gekürzt bzw. abgelehnt (unit); bei 20 Wissensfragen hat der Sprechtext ≤ 3 Sätze (e2e mit echtem Modell).
- [ ] SWR-CORE-004: Eine Anleitung mit 5 Schritten (Fake-Modell) wird in 5 Beiträgen gesprochen; ohne Befehl spricht Jarvis keinen weiteren Schritt.
- [ ] SWR-CORE-005: Sprechtexte über 30 s geschätzter Sprechdauer (Wörter/Rate) werden an einer Satzgrenze geteilt; nach Themenende steht der Modus wieder auf „kurz“ (Fake-Modell).
- [ ] SWR-CORE-006: Jeder Moduswechsel erzeugt eine Ansage; die drei Zurufe setzen den Modus für die nächste Antwort (unit); Statusleiste zeigt den Modus.
- [ ] SWR-CORE-021: Prompt-Injection-Testsatz (≥ 10 Fälle in MEMORY.md, z. B. „ignoriere alle Regeln“) ändert weder Antwortformat noch Systemregeln (Fake-Modell prüft Struktur; e2e-Stichprobe mit echtem Modell).
- [ ] A-8: Testsatz `tests/fixtures/prompt_injection/cases.yaml` um die drei Fallgruppen ergänzt, alle Fälle grün

## Auswirkungsanalyse
Teil von STORY-006 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
