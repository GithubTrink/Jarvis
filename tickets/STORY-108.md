---
# ── Identifikation ─────────────────────────────────────────────
id: STORY-108
type: STORY
title: "Stufe 2: Arbeitsspur und E-Mail über MCP (Weg C)"
level: C
parent: EPIC-002
depends_on: [SPIKE-104]
sprint: null
release: "0.2.0"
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
  reason: new_feature
  trigger: "DEC-004; ersetzt die geplante Eigenbau-Werkzeugschleife"
  summary: "Stufe 2: Arbeitsspur und E-Mail über MCP (Weg C)"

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
  tests: [tests/test_orchestrator.py]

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
  - { ts: 2026-12-18T17:00:00Z, by: PO, event: created, to: implementation, note: "PO-Wunsch Layout Kernfenster" }
  - { ts: 2026-12-20T20:30:00Z, by: R4, event: moved, note: "PO-Delegation 2026-12-20: Stufe-2-Story unter EPIC-002 statt unter STORY-008 (Zeit geschätzt)" }
---
# STORY-108

## Beschreibung
- Ablösung der bisherigen Stufe-2-Planung (E-Mail über eigenes IMAP/SMTP): Arbeitsspur mit Agent SDK (ARCH-010), erstes Werkzeug E-Mail über vorhandenen MCP-Server, Rechteprüfung als Rückruf, Arbeitsansicht.
- Tickets: SPIKE-104 (zuerst), TASK-105, TASK-106, TASK-107; danach Adapter Agent SDK, E-Mail-Modul, Arbeitsansicht (ANZ-06–07), Abrechnung/Kosten der Arbeitsspur (ARB-06).

## Akzeptanzkriterien
- [ ] „Was ist heute an Mails gekommen?“ liefert eine kurze Zusammenfassung über die Arbeitsspur
- [ ] Beim ersten Löschen fragt Jarvis nach der Regel (auch mit Bedingung); kritische Aktion nur mit Klick (SIC-12)
- 2026-12-19 PO: Stufe 2 umfasst zusätzlich Dateien/Ordner lesen, schreiben, löschen über die Claude-Anbindung (siehe docs/stufe2/README.md, Ergänzung). Löschen nur mit zweitem Kanal (SIC-12). Akzeptanzkriterien und Zerlegung folgen mit der Dokumentenaktualisierung für Stufe 1a/2.
- 2026-12-19 PO: Wurzelordner für Datei-Aktionen ist /home/stefantrinkert/ (Sperrliste für Schlüssel/Konfiguration/Datenwurzel im Entwurf nötig).
- 2026-12-19 PO: Stufe 2 umfasst zusätzlich Bash-Kommandos zur Systemadministration (siehe docs/stufe2/README.md); Rechte und Einstufung offen.
- 2026-12-19 PO: Sperrliste aufgenommen; Bash-Kommandos: kritische nur nach Erlaubnis (zweiter Kanal), einfache selbstständig; Einstufung legt der Entwurf fest, im Zweifel kritisch.
- 2026-12-19 PO: Kritisch bei Bash nur sudo, shutdown, reboot; alles andere erlaubt. Löschen von Dateien und Ordnern ist überall erlaubt (Dateiwerkzeuge und Bash). SIC-12 bleibt für Mails, Senden, Bestellen.
- 2026-12-19 PO: E-Mails löscht Jarvis nur auf ausdrückliche Aufforderung des Nutzers; SIC-12 (Klick) bleibt für Mails bestehen, bis der PO es aufhebt.
- 2026-12-19 PO: E-Mail-Löschen nach Aufforderung per Sprache genügt, keine Klick-Bestätigung. Das Kriterium „kritische Aktion nur mit Klick (SIC-12)“ gilt nur noch für Senden und Bestellen und ist bei der Freigabe von STORY-108 anzupassen.

- 2026-12-20: PO-Delegation 2026-12-20: als Stufe-2-Story unter EPIC-002.
