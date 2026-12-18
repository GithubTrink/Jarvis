---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-082
type: TASK
title: "Konfiguration Rest: Geheimnis-Muster _key enger, Alias-Verbot begründen, Warn-/Sperrschwelle"
level: C
parent: STORY-012
depends_on: [TASK-047]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: cancelled
owner: R4-BE
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: review_finding
  trigger: "Review TASK-047 (docs/reviews/REVIEW-2026-12-18-task-047.md)"
  summary: "Funde F-01 (mittel), F-02, F-03, F-05 aus TASK-047"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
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
  - { ts: 2026-12-18T15:00:00Z, by: R4, event: created, to: backlog, note: "Restfunde aus TASK-047" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: backlog, to: cancelled, note: "Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket" }
---

## Beschreibung
- **Ziel:** Folgefunde der Konfigurationshärtung (src/jarvis/config/laden.py) schließen.
- **Inhalt:**
  - F-01 (mittel): Die Endung `_key` verwirft ganze Dateien bei frei gewählten Namen (z. B. Befehl `mein_key`). Nur Feldnamen des Schemas prüfen oder Endungen enger fassen (`_api_key`, `_private_key`, `_secret_key`, `_access_key`).
  - F-02: Muster erkennt `anthropic-key` (Bindestrich), `credential`, `bearer` nicht; Namen vorher vereinheitlichen.
  - F-03: Alias-Verbot in die Warnung (Grund) und in ARCH-008 aufnehmen.
  - F-05: `warnung_ab_prozent` > `sperre_ab_prozent` mit Warnung ablehnen.

## Akzeptanzkriterien
- [ ] Befehl/Ebene/Modell mit Namen auf `_key` lässt die Datei gelten; Geheimnisfelder des Schemas bleiben abgewiesen (Test).
- [ ] `anthropic-key`, `credential`, `bearer` werden als Geheimnis erkannt (Test).
- [ ] Warnung bei Alias nennt den Grund; ARCH-008 nennt das Verbot.
- [ ] Warnschwelle über Sperrschwelle erzeugt Warnung (Test).
- 2026-12-18 PO: cancelled – Bewertung der offenen Tickets durch PO 2026-12-18: für den privaten Prototyp nicht nötig; was später stört, kommt als neues Ticket
