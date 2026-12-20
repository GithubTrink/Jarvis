---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-051
type: TASK
title: "Schlüssel nicht in der Prozessumgebung: systemd-Credentials, Startprüfung genauer"
level: C
parent: EPIC-181
depends_on: [TASK-017]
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
  trigger: "Review/Audit TASK-017 (docs/reviews/REVIEW-2026-12-17-task-017.md, G8-Bericht)"
  summary: "Audit M-1, N-4, N-5; Kritiker F-03, F-04; Doku security-decisions §2"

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
  - { ts: 2026-12-17T17:30:00Z, by: R4, event: created, to: backlog, note: "Funde Review/Audit TASK-017" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T18:00:00Z, by: PO, event: status, from: ready, to: backlog, note: "Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** Der Schlüssel ist nach dem Start nicht mehr über `/proc/<pid>/environ` lesbar (Audit M-1: das Entfernen aus der Variablenliste des Prozesses löscht ihn nicht aus dem ursprünglichen Umgebungsbereich).
- **Technischer Inhalt (Entscheidung PO nötig, berührt ARCH-024 / Auflage A-5):**
  - Variante a: systemd `LoadCredential=` statt `EnvironmentFile=`; `UmgebungsQuelle` wird zu `CredentialQuelle` (`$CREDENTIALS_DIRECTORY`).
  - Variante b: Kern startet sich nach dem Lesen mit bereinigter Umgebung neu (`execve`).
  - Startprüfung: Dateisystemtyp aus `/proc/self/mountinfo` (NTFS mit fmask zeigt 0600 ohne Wirkung), Eigentümer, `PermissionError` abfangen; Hinweis bei Geheimnissen unter 8 Zeichen.
  - Zusatzvariablen für Unterprozesse: erweiterte Namensmuster (AUTH, CREDENTIAL, PASS), Werte gegen registrierte Geheimnisse prüfen, `shell=True` sperren; CI-Prüfung, dass subprocess nur über `jarvis.sec.umgebung` aufgerufen wird (auch `Popen` für gestreamte Aufrufe).
  - `docs/security-decisions.md` §2 (Ablage der Schlüsseldatei) und threat-model.md an A-5 und das Ergebnis angleichen.
- **Abhängigkeit:** vor Stufe 2 (Dateilese-Werkzeuge, Prompt Injection).

## Akzeptanzkriterien
- [ ] Nach dem Start enthält `/proc/self/environ` des Kerns den Testschlüssel nicht (Test)
- [ ] Startprüfung warnt bei Dateisystem ohne wirksame Rechte auch bei angezeigtem Modus 0600 (Test mit nachgebildeter mountinfo)
- [ ] `shell=True` und ein Zusatzwert gleich einem registrierten Geheimnis werden abgelehnt (Test)
- [ ] security-decisions.md §2 beschreibt die tatsächliche Ablage

## Notizen & Entscheidungen
- 2026-12-17: aus Kritiker-Review und Security-Audit (G8) zu TASK-017 angelegt; G8 mit Auflage M-1 bis M-3 in Folgetickets.
- 2026-12-18 PO: backlog – Bewertung der offenen Tickets durch PO 2026-12-18: zurückgestellt, erst bei Bedarf (042/067 mit TASK-030)
