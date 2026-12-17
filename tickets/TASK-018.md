---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-018
type: TASK
title: "Modell-Gateway mit Fake-Modell und Antwortformat"
parent: STORY-009
depends_on: [TASK-017]
sprint: null
release: null
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: implementation
owner: R4-INT
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Port, Fake- und Anthropic-Adapter, Parser des Antwortformats"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-ORC-001]
  swr: [SWR-CORE-014]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-017]
  adr: [ARCH-002, ARCH-003]
  interfaces: ["docs/schemas/modell-antwort.schema.json"]

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: INT
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [review, unit]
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
  - { ts: 2026-12-17T18:00:00Z, by: R4, event: status, from: ready, to: implementation, note: "parallel in eigener Worktree" }
---

## Beschreibung
- **Ziel:** Einzige Stelle mit Anbieter-SDK; alle anderen Teile sprechen mit einem Port, Tests mit dem Fake.
- **Technischer Inhalt:**
  - Port `Modell.frage(prompt, ebene, stream) → Ereignisse` (Text-Stücke, Tokens, Abbruch); Abbruch einer laufenden Anfrage.
  - Fake-Adapter (skriptbar: Verzögerung, Antwort, Fehler, Token-Zahlen, Aufrufzähler).
  - Anthropic-Adapter (Messages API, Streaming, Prompt-Caching des festen Anfangs); Modell-IDs aus `modelle.yaml`.
  - Streaming-Parser für `<sprechtext>`, `<anzeige>`, `<meta>` (ARCH-003), Prüfung von `meta` gegen `docs/schemas/modell-antwort.schema.json`.
  - Auflage A-3 (Schema): `datum` mit `pattern ^\d{4}-\d{2}-\d{2}$`, FormatChecker aktiv, bedingte Pflichtfelder für `zeitraum`/`datum`/`suchtext`.
- **Abgrenzung:** Ausweichadapter nur als Schnittstelle, kein konfigurierter Zugang (Stufe 1).

## Akzeptanzkriterien
- [ ] SWR-CORE-014: Statische Prüfung – Import des Anbieter-SDK nur im Adapter-Modul; alle Tests laufen mit Fake-Adapter.
- [ ] Antwort mit kaputtem oder fremdem `meta` wird verworfen bzw. als reiner Text behandelt (Test)
- [ ] A-3: `datum: "../../x"` wird vom Schema abgewiesen (Test)
- [ ] SWR-CORE-020/A-9 (aus TASK-017): Test mit Testschlüssel – an das Fake-Modell gesendete Prompts enthalten ihn nicht

## Auswirkungsanalyse
Teil von STORY-009 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-16 (SPIKE-041): Antwortvorgabe: Einstiegssatz ≤ 6 Wörter (SYSTEM_KURZ in `spikes/SPIKE-014/durchstich.py`), spart 0,37 s. Bericht `docs/spikes/SPIKE-041-bericht.md`.
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17 PO (Sinnprüfung TASK-017): Ende-zu-Ende-Kriterien zum Testschlüssel auf die Tickets der jeweiligen Bausteine aufgeteilt.
- 2026-12-17: Umsetzung parallel in eigener Git-Worktree (Wunsch PO); Zusammenführen, Kritiker und Abschluss in der Hauptsitzung.
