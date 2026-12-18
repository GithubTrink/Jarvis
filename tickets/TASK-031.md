---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-031
type: TASK
title: "Nächtliche Sicherung"
level: B
parent: STORY-011
depends_on: [TASK-030]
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
  summary: "Sicherung ohne Wortlaut auf die zweite Platte"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-MEM-001]
  swr: [SWR-MEM-005]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-022]
  adr: [ARCH-007]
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
  risk: low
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
---

## Beschreibung
- **Ziel:** Gedächtnis und Zustand überleben einen Ausfall der Systemplatte.
- **Technischer Inhalt:** Einstieg `jarvis-sicherung`; Ziel `sicherung.ziel` (Vorgabe `~/NetworkDrives/Projekte/Backup/Jarvis`); kopiert `memory/`, `verlauf/*.md`, `zustand.sqlite` per SQLite-Backup-API (Schnappschuss geleert), nie `verlauf/wortlaut/`; Temporärverzeichnis, dann umbenennen; 14 Stände rollierend; Wiederherstellung dokumentiert und getestet.

## Akzeptanzkriterien
- [x] SWR-MEM-005: Der Sicherungslauf kopiert memory/, die Tageszusammenfassungen und zustand.sqlite (ohne Schnappschuss) in ein Zielverzeichnis; die Sicherung enthält keine Datei unter verlauf/wortlaut/; Fehler stehen im Protokoll; ein fehlendes Ziel bricht Jarvis nicht ab.
- [x] Wiederherstellung aus einer Sicherung in ein leeres Datenverzeichnis ergibt denselben Gedächtnisstand (Test)

## Auswirkungsanalyse
Teil von STORY-011 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-18 erledigt: `python -m jarvis.sicherung` (memory/, verlauf/*.md, kosten.json; nie Wortlaut, kein Suchindex; 14 Stände; Temporärordner, dann umbenennen; `--wiederherstellen`). `zustand.sqlite` gibt es nicht mehr, die Kosten stehen in `kosten.json`. Timer-Dateien in `systemd/` (vom PO zu installieren: `cp systemd/* ~/.config/systemd/user/` und `systemctl --user enable --now jarvis-sicherung.timer`). Gerätetest offen: Timer installieren und eine Sicherung auf dem Netzlaufwerk prüfen.
