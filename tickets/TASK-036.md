---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-036
type: TASK
title: "Test-Leitplanken härten"
parent: STORY-013
depends_on: [TASK-015]
sprint: null
release: null
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: implementation
owner: R4-SEC
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: security
  trigger: "docs/reviews/REVIEW-2026-12-16-task-015.md, docs/security/security-audit-report-2026-12-16-task-015.md"
  summary: "Wächter deckt sqlite3, Dateisystemoperationen, Symlinks und .env-Varianten ab"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
  adr: [ARCH-008, ARCH-009]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: SEC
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
  - { ts: 2026-12-16T20:28:12Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-17T18:00:00Z, by: R4, event: status, from: ready, to: implementation, note: "parallel in eigener Worktree" }
---

## Beschreibung
- **Ziel:** Der Testwächter schützt die echten Daten auch bei SQLite und schreibenden oder löschenden Dateisystemoperationen; vor dem ersten Ticket zu Konfiguration, Gedächtnis oder Verlauf (TASK-016, TASK-029, TASK-030, TASK-031) erledigen.
- **Befunde:** Kritiker F-01/F-02, Security M-1, M-2, N-1, N-2, N-4.
- **Technischer Inhalt:** `sys.addaudithook` auf die Ereignisse `open`, `sqlite3.connect`, `os.remove`, `os.rename`, `os.mkdir`, `os.listdir`, `os.rmdir`, `shutil.rmtree` (nur aktiv, solange ein Test läuft); Pfadvergleich roh und aufgelöst (Symlinks); echte Pfade beim Import festhalten; `.env*` außer `.env.example`, ohne Unterscheidung der Groß- und Kleinschreibung; `HOME`, `XDG_STATE_HOME` und `XDG_CACHE_HOME` je Test auf tmp; Schutz schon beim Einsammeln der Tests (Hook in `pytest_configure`).

## Akzeptanzkriterien
- [ ] `sqlite3.connect` auf eine Datei unter dem echten Datenpfad wirft EchteDatenFehler (Test)
- [ ] `os.remove`, `os.rename`, `Path.mkdir` und `os.listdir` auf den echten Datenpfad werfen (Tests)
- [ ] Ein Symlink in tmp_path auf das echte Datenverzeichnis und ein verlinktes echtes Verzeichnis werden erkannt (Tests mit gefälschtem Ziel)
- [ ] `.env.local` und `.ENV` werfen, `.env.example` bleibt erlaubt (Tests)
- [ ] HOME, XDG_STATE_HOME und XDG_CACHE_HOME zeigen in jedem Test nach tmp_path (Test)

## Auswirkungsanalyse
Folgeticket aus docs/reviews/REVIEW-2026-12-16-task-015.md, docs/security/security-audit-report-2026-12-16-task-015.md.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Umsetzung parallel in eigener Git-Worktree (Wunsch PO); Zusammenführen, Kritiker und Abschluss in der Hauptsitzung.
