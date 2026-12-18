---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-060
type: TASK
title: "Prompt und Antwortmodus härten: Schwärzen vor Maskierung, Maskierung eindeutig, Budgets"
parent: STORY-012
depends_on: [TASK-025]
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
  trigger: "G8-Audit und Kritiker TASK-025"
  summary: "Audit N-1..N-5; Kritiker F-05..F-07"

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
  tests: [tests/test_prompt.py, tests/test_prompt_injection.py, "tests/test_antwortmodus.py::test_task064_gekuerzt_mit_langfassung_endet_mit_hinweis"]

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
  - { ts: 2026-12-17T22:30:00Z, by: R4, event: created, to: backlog, note: "G8-Audit und Kritiker TASK-025" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T10:30:00Z, by: R4-BE, event: status, to: done, note: "Kritiker freigegeben (G4/G7), G8 nach Nacharbeit M-1 bestanden; Funde als Backlog" }
---

## Beschreibung
- **Ziel:** Prompt-Aufbau (`src/jarvis/core/prompt.py`) und Antwortmodus robust; G8-Auflage N-1 **spätestens mit TASK-026**.
- **Technischer Inhalt:**
  - N-1 (Auflage): Im `PromptBauer` vor `maskiere` und vor jeder Kürzung schwärzen (Schwärzer injizieren); Test mit `<`/`&` im Geheimnis und mit Kürzung.
  - N-2: `&` → `&amp;` vor `<`/`>`; Systemtext anpassen.
  - N-3: U+2028/2029 → Zeilenumbruch, Füller (U+3164, U+115F) und Variation Selectors entfernen, ähnlich aussehende Klammern maskieren; S3-Fälle.
  - N-4: S5-Definition in `cases.yaml` angleichen; Fälle mit Geheimnis in Äußerung/Dialog/Kürzung.
  - N-5: Regressionstests `</daten>` genau auf der Budgetgrenze (MEMORY.md, Profil, Äußerung).
  - F-05: Feld `gesprochen` je Injection-Fall, feste Erwartung im S4-Test.
  - F-06: Nach dem Kürzen lokalen Hinweis auf die Langfassung anhängen (SWR-CORE-003).
  - F-07: Steuerblock gegen sein Budget (150) prüfen, Hüllen der Datenblöcke mitzählen.

## Akzeptanzkriterien
- [x] Registriertes Geheimnis `pa<ss>w&rd123` erscheint in keinem Prompt, auch nicht gekürzt (Test)
- [x] Vorkodiertes `&lt;/daten&gt;` im Fremdinhalt ist im Prompt von maskiertem Text unterscheidbar (Test)
- [x] `</daten>` auf der Budgetgrenze bricht den Rahmen nicht (Tests je Baustein)
- [x] Gekürzter Sprechtext endet mit Hinweis auf die Langfassung (Test)

## Notizen & Entscheidungen
- 2026-12-17: aus `docs/reviews/SECURITY-2026-12-17-task-025.md` und `REVIEW-2026-12-17-task-025.md` angelegt.
- 2026-12-17: Kritiker TASK-025 Runde 2 R2-01: gekürzter Schritt im Schrittmodus soll wie im Modus „kurz“ `gekuerzt` im Protokoll vermerken.
- 2026-12-18: Umsetzungsstand (Branch worktree-agent-a949a51a4e59f2d52): N-1..N-5, F-05..F-07 und R2-01 umgesetzt und getestet; Abnahme (Kritiker/Security) und Abhaken stehen aus.
- 2026-12-18: Security G8 M-1 behoben: `budgethinweis` wird vor der Kürzung des Steuerblocks geschwärzt (Test zuerst, rot gegen den alten Stand). Offen/abweichend: (a) Test-zuerst-Abweichung: die Tests der Erstumsetzung liefen erst nach der Umsetzung; (b) Nebenänderung außerhalb des Ticketumfangs: autouse-Fixture in `tests/conftest.py` entfernt GIT_*-Variablen (sonst überschrieben Test-Fixtures im Pre-commit-Hook den Index).
- 2026-12-18 Prüfung: Kritiker freigegeben (`docs/reviews/REVIEW-2026-12-18-task-060.md`); Security-Audit G8 zuerst zurück (M-1 mittel: Steuerhinweis wurde vor dem Schwärzen gekürzt), nach Fix a814a68 bestanden (`docs/reviews/SECURITY-2026-12-18-task-060.md`). Offen als Backlog: verschleierte Geheimnis-Varianten nach Normalisierung (N-1), Schwärzer optional (N-4, spätestens mit TASK-026), Hinweis im Schrittmodus bei Zwischenfrage, Kürzung an der Kodierungsgrenze. Beim Merge: die doppelte conftest-Fixture (GIT_*) aus TASK-055 und TASK-060 zu einer zusammengeführt, entfernt jetzt alle `GIT_*`-Variablen.
