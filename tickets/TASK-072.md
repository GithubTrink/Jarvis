---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-072
type: TASK
title: "Prompt Rest: Schwärzen nach Normalisierung, Schwärzer Pflicht, Budgetgrenzen"
level: C
parent: EPIC-181
depends_on: [TASK-060]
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
  trigger: "Review und Security-Audit TASK-060 (docs/reviews/*2026-12-18-task-060.md)"
  summary: "Restfunde aus TASK-060 (N-1..N-6, F-3, F-5)"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-002]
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
  - { ts: 2026-12-18T11:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-060 (N-1..N-6, F-3, F-5)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Restfunde aus Review und Security-Audit von TASK-060 (Prompt/Antwortmodus) beheben; N-1 und N-4 spätestens mit TASK-026.
- **Technischer Inhalt:**
  - N-1: Nach Unicode-Normalisierung (NFKC), Entfernen unsichtbarer Zeichen und Klammer-Übersetzung, vor dem `&`-Maskieren, ein zweites Mal schwärzen (Test mit `pa<ss>w&rd12\u200b3`, Vollbreite `pa＜ss＞w＆rd１２３`, `pa‹ss›w&rd123`).
  - N-2/N-3: weitere ähnliche Klammern (`˂ ˃`, `ᐸ ᐳ`) und unsichtbare Zeichen (U+034F, U+2800, Kategorien Co/Cn) behandeln; S3-Fälle auch in `cases.yaml`.
  - N-4: `schwaerzer` in `PromptBauer` zum Pflichtparameter machen oder Verdrahtungstest in TASK-026 verlangen.
  - N-5: `e.vorgabe` in `_steuerung` maskieren/schwärzen (Herkunft prüfen).
  - N-6: negatives Restbudget in `_abschnittsweise` auf 0 begrenzen.
  - F-3 (Kritiker): Zwischenfrage im Schrittmodus hängt trotz `anzeige` keinen Langfassungs-Hinweis an – beheben oder als nicht vorgesehen dokumentieren.
  - F-5 (Kritiker): Kürzung nach der Maskierung nicht mitten in einer Kodierung (`&am…`) schneiden.
- **Abgrenzung:** Keine neue Prompt-Regel, keine Änderung der Budgets.
- **Abhängigkeiten/Risiken:** N-1/N-4 spätestens mit TASK-026 (Auflage N-1).

## Akzeptanzkriterien
- [ ] Verschleierte Varianten des registrierten Geheimnisses (Zero-Width, Vollbreite, `‹ ›`) erscheinen nicht im Prompt (Tests)
- [ ] `PromptBauer` ohne Schwärzer ist nicht möglich (Test) oder TASK-026 hat einen Verdrahtungstest
- [ ] Budget kleiner als Hülle überschreitet das Budget nicht (Test)
- [ ] Gekürzter Text endet nicht mitten in einer `&…;`-Kodierung (Test)
- [ ] Zwischenfrage im Schrittmodus mit `anzeige` endet mit Langfassungs-Hinweis, oder die Ausnahme ist dokumentiert (Test/Doku)

## Notizen & Entscheidungen
- 2026-12-18: angelegt aus Prüfbefunden, wartet auf Freigabe PO.
