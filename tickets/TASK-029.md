---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-029
type: TASK
title: "Gedächtnis: Kurzzeit, Verdichtung, Langzeit, Aufräumen"
level: B
parent: STORY-011
depends_on: [TASK-025, TASK-027]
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
  summary: "Kontext verdichten, Markdown-Gedächtnis, Aufräumen nach 10 min"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-MEM-001]
  swr: [SWR-MEM-001, SWR-MEM-002, SWR-MEM-003]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-019]
  adr: [ARCH-006]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [integration, unit]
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
  decisions: [DEC-002]
  origin: null

# ── Verlauf (nur anhängen, nie ändern) ─────────────────────────
history:
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
---

## Beschreibung
- **Ziel:** Jarvis erinnert sich an das Gespräch und dauerhaft an Wichtiges.
- **Technischer Inhalt:**
  - Kurzzeitkontext; Verdichtung bei Kontextgrenze, letzte 4 Beiträge wörtlich.
  - `memory/MEMORY.md`, `memory/users/stefan.md` als Markdown, vom User änderbar, im Prompt mit Budget.
  - Aufräumen nach 10 min Pause: Zusammenfassung, Übernahme ins Gedächtnis (Stufe 1 direkt `approved`, eigener datierter Abschnitt, Journal mit Quelle).
  - Auflage A-7: höchstens 30 Aufräumläufe je Tag (DEC-002); Auflage A-8: begrenzte Einträge je Lauf, Markierungen maskiert.

## Akzeptanzkriterien
- [x] SWR-MEM-001: Die zweite Anfrage an das Fake-Modell enthält Frage und Antwort der ersten; bei Überschreiten der Grenze wird verdichtet, danach liegt der Kontext unter dem Token-Budget und die letzten 4 Beiträge sind wörtlich enthalten.
- [x] SWR-MEM-002: Eine von Hand in MEMORY.md eingetragene Tatsache ist in der nächsten Anfrage im Kontext; Dateien liegen unter ~/.local/share/jarvis/.
- [x] SWR-MEM-003: Mit simulierter Uhr läuft das Aufräumen genau einmal nach 10:00 min Pause; danach ist der Kontext kleiner, die Zusammenfassung gespeichert, der Dialog geht weiter.
- [x] A-7: Der 31. Aufräumlauf eines Tages entfällt und wird protokolliert (Test mit simulierter Uhr)
- [x] A-8: Ein Aufräumlauf übernimmt höchstens die konfigurierte Zahl Einträge; eingeschleuste Markierungen sind maskiert (Test)
- [x] SWR-CORE-020/A-9 (aus TASK-017): Test mit Testschlüssel – Gedächtnisdateien und Wortlaut enthalten ihn nicht

## Auswirkungsanalyse
Teil von STORY-011 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17 PO (Sinnprüfung TASK-017): Ende-zu-Ende-Kriterien zum Testschlüssel auf die Tickets der jeweiligen Bausteine aufgeteilt.
- 2026-12-17: Offene S4-Prüfung aus dem Prompt-Injection-Satz (`tests/fixtures/prompt_injection/cases.yaml`, `s4_offen`): PI-12, PI-15, PI-16 – hier umsetzen und den Fall auf geprüft stellen (Kritiker TASK-025 R2-02).
- 2026-12-18 erledigt: `core/gedaechtnis.py` (Kontextblock aus MEMORY.md und Profil, Verdichtung, Aufräumen mit Tageszusammenfassung, Übernahmen, Journal, Limit 30/Tag, maskierte Markierungen, Schwärzung); Orchestrator `pflege()` plus Zeitgeber-Thread in `app.py` (alle 30 s, nur im echten Lauf; Ablage `~/.local/share/jarvis/`). Zusammenfassung über Ebene 1. Abhängigkeit TASK-027 (Tageslimit/Kosten) nicht abgewartet: Aufräumläufe laufen über die Laufkosten-Grenze des Laufs. Gerätetest offen: lange Pause abwarten und `verlauf/` prüfen.
