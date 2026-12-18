---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-050
type: TASK
title: "Schwärzung vollständig: Zusatzfelder, Absturz-Hooks, alle Handler"
parent: STORY-012
depends_on: [TASK-017]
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
  trigger: "Review/Audit TASK-017 (docs/reviews/REVIEW-2026-12-17-task-017.md, G8-Bericht)"
  summary: "Audit M-2, M-3, N-1, N-2, N-3; Kritiker F-01, F-02"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-SEC-001]
  swr: [SWR-CORE-020]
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
  tests:
    - tests/test_schwaerzung_haerten.py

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
  - { ts: 2026-12-17T17:30:00Z, by: R4, event: created, to: backlog, note: "Funde Review/Audit TASK-017" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T15:00:00Z, by: R4-BE, event: status, to: done, note: "Kritiker freigegeben (G4/G7), G8 nach Nacharbeit M-1/M-2/N-1 bestanden; Restfunde TASK-076" }
---

## Beschreibung
- **Ziel:** Kein Weg vorbei an der Schwärzung (A-9), auch bei unbehandelten Ausnahmen und Bibliotheks-Protokollen.
- **Technischer Inhalt:**
  - M-2: `ProtokollFilter` schwärzt auch Zusatzfelder des Eintrags (`extra=`), wichtig für den JSON-Formatter des Anfrageprotokolls.
  - M-3: `sys.excepthook`, `threading.excepthook`, asyncio-Fehlerbehandlung über die Schwärzung leiten; Filter an allen Handlern (auch Root, `logging.lastResort`, SDK-Logger).
  - F-01/N-3: fehlerhafte Formatargumente werfen nicht zum Aufrufer, sondern ergeben einen geschwärzten Ersatztext.
  - N-1: Schlüssel mit Zeilenumbruch/Leerraum und lange Präfixe (≥ 16 Zeichen) werden geschwärzt; base64-Form registrierter Werte mit registrieren.
  - N-2: `schwaerze_daten` auch für bytes und Mengen; Kollision von dict-Schlüsseln vermeiden.
  - F-02/N-6: Marke vereinheitlichen (`[GEHEIM]` in security-decisions.md vs. `[GESCHWÄRZT]` im Code).
- **Abhängigkeit:** spätestens mit TASK-028 (Anfrageprotokoll).

## Akzeptanzkriterien
- [x] `extra=`-Felder mit Testschlüssel erscheinen geschwärzt in der Ausgabe eines Formatters (Test)
- [x] Unbehandelte Ausnahme im Haupt- und in einem Neben-Thread mit Testschlüssel erscheint geschwärzt auf stderr (Test)
- [x] `logger.warning("%s %s", "a")` wirft nicht; Ausgabe enthält einen Ersatztext (Test)
- [x] Umbrochener Testschlüssel und seine base64-Form werden geschwärzt (Test)
- [x] Eine einheitliche Marke in Code und security-decisions.md

## Notizen & Entscheidungen
- 2026-12-17: aus Kritiker-Review und Security-Audit (G8) zu TASK-017 angelegt; G8 mit Auflage M-1 bis M-3 in Folgetickets.
- 2026-12-18: umgesetzt (noch nicht abgenommen): neues Modul `sec/absicherung.py` (Hooks, Handler-Filter), `schwaerzung.py` erweitert; Marke vereinheitlicht auf `[GESCHWÄRZT]` (Dokument angepasst, Code und Test blieben). Offene Funde siehe Bericht.
- 2026-12-18: Nacharbeit aus Prüfung: unraisablehook und Warnungen (eigener showwarning statt captureWarnings, das an einen NullHandler verlöre) geschwärzt, maskierter Umbruch (wörtliches \\n) erkannt, Leerraum im Wert vor Mustern entfernt (ReDoS), Kollisionstest korrigiert. Nicht umgesetzt (nur genannt): N-2..N-6, F-01/F-02/F-04/F-05 der Prüfung.
- 2026-12-18 Prüfung: Kritiker freigegeben (`docs/reviews/REVIEW-2026-12-18-task-050.md`); Security-Audit G8 zuerst bestanden mit zwei mittleren Funden (M-1 `sys.unraisablehook`, M-2 maskierter Umbruch), nach Nacharbeit b8b48cc erneut bestanden (`docs/reviews/SECURITY-2026-12-18-task-050.md`). Marke `[GESCHWÄRZT]` (Dokument angepasst, bei der G2-Bestätigung R10 vorlegen). Wichtig: `installiere()` hat noch keinen Aufrufer im Produktivcode – beim Einstiegspunkt oder in TASK-028 einbinden. Restfunde als Backlog: TASK-076.
