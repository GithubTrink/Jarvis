---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-054
type: TASK
title: "IPC-Server härten: Zeilengröße beim Senden, zweite Instanz, Drosselung"
level: C
parent: EPIC-181
depends_on: [TASK-019]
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
  trigger: "G8-Audit und Kritiker TASK-019 (docs/reviews/SECURITY-2026-12-17-task-019.md, REVIEW-2026-12-17-task-019.md)"
  summary: "Audit M-1, N-1..N-3; Kritiker F-02..F-05"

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
  tests:
    - tests/test_ipc_haerten.py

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
  G4: passed
  G5: null
  G6: null
  G7: null
  G8: passed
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
  - { ts: 2026-12-17T19:20:00Z, by: R4, event: created, to: backlog, note: "Funde G8/Kritiker TASK-019" }
  - { ts: 2026-12-17T23:30:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe PO: alle Backlog-Tickets" }
  - { ts: 2026-12-18T09:00:00Z, by: R4, event: status, from: ready, to: blocked, note: "Kriterien 1-4 erfüllt (Kritiker, G8 bestanden); Kriterium 5 Systemtest nach TASK-035" }
  - { ts: 2026-12-18T22:30:00Z, by: PO, event: status, to: backlog, note: "PO: zurück in den Backlog bis nach dem Prototyp-Durchstich; vorher: blocked (wartet auf TASK-035: Systemtest ss, Socket 0600)" }
  - { ts: 2026-12-21T00:30:00Z, by: PO, event: moved, note: "PO: Härtung/Restbefunde nach der letzten Ausbaustufe; Eltern EPIC-181" }
---

## Beschreibung
- **Ziel:** IPC robust gegen übergroße Nachrichten, Doppelstart und Protokollflut; Auflage aus G8 (M-1) **vor TASK-032** (Anzeige-Client).
- **Technischer Inhalt:**
  - M-1 (mittel): nach `json.dumps` Bytelänge gegen `MAX_ZEILE` prüfen, Übergröße verwerfen und protokollieren; Schemagrenzen so, dass `zustand_voll` im ungünstigsten Fall < 1 MiB bleibt; Steuerzeichen außer `\n`/`\t` filtern.
  - N-1/F-03: veralteten Socket nur nach Verbindungsversuch (`ECONNREFUSED`) oder per `flock`-Sperre ersetzen; `stop()` löscht nur den eigenen Socket.
  - N-2: Warnungen bei abgewiesenen Nachrichten drosseln bzw. nach N Ablehnungen trennen.
  - N-3: `XDG_RUNTIME_DIR` prüfen (Eigentümer, 0700, vorhanden) → `IpcFehler`.
  - F-04: `anzeige_fehler` immer protokollieren (docs/ipc-api.md:32). F-05: Aufräumen, wenn `start_unix_server` scheitert.
  - F-02: Systemtest SWR-CORE-022 mit echtem `ss -ltnup -p` / `ss -lx`, sobald das Kern-Hauptprogramm läuft (mit TASK-035).

## Akzeptanzkriterien
- [x] Keine gesendete Zeile ist größer als 1 MiB; `zustand_voll` im ungünstigsten Fall bleibt gültig (Test)
- [x] Zweiter Start bei laufender Instanz bricht mit Fehler ab und lässt deren Socket bestehen (Test)
- [x] 1000 ungültige Nachrichten erzeugen höchstens eine begrenzte Zahl Protokolleinträge (Test)
- [x] Fehlendes oder fremdes `XDG_RUNTIME_DIR` ergibt `IpcFehler` (Test); `anzeige_fehler` wird protokolliert (Test)
- [ ] Systemtest: laufender Jarvis-Kern ohne TCP/UDP-Lauschport (`ss`), IPC-Socket 0600 (nach TASK-035)

## Notizen & Entscheidungen
- 2026-12-17: aus G8-Audit und Kritiker-Review TASK-019 angelegt; M-1 ist G8-Auflage.
- 2026-12-17 (Umsetzung): Test zuerst (24 von 26 rot), dann Umsetzung in `src/jarvis/ipc/server.py`. Sendeseite: Steuerzeichen (C0/DEL/C1, Surrogate) werden vor Schwärzung und Schema gefiltert, Bytelänge nach `json.dumps` gegen `max_zeile`. Schema (Paket und `docs/schemas`): `anzeige` je Schritt 4000 -> 1000 Zeichen, `fenster_id` in `zustand_voll` <= 40; damit ist `zustand_voll` im ungünstigsten Fall (4-Byte-Zeichen) ~1,0 MB < 1 MiB. Zweite Instanz: `flock` auf `anzeige.lock` plus Verbindungsprobe (nur `ECONNREFUSED` ersetzt den Socket); `stop()`/Startfehler löschen nur den eigenen Socket (Gerät+Inode). Drosselung: Trennen nach `MAX_ABLEHNUNGEN` = 20 abgewiesenen Nachrichten je Verbindung. `XDG_RUNTIME_DIR`: vorhanden, Verzeichnis (kein Link), eigener Eigentümer, keine Gruppen-/Fremdrechte. `anzeige_fehler` wird als Warnung protokolliert (nur `art` bei lesbarem Muster). Aufräumen bei Fehler in `start_unix_server`.
- Offen: Systemtest mit `ss -ltnup`/`ss -lx` und Socket 0600 (letztes Kriterium) bleibt für TASK-035. Hinweis: `docs/schemas/modell-antwort.schema.json` erlaubt `anzeige` bis 4000 Zeichen; die Abbildung Modellantwort -> `schritte` muss auf 1000 kürzen oder ablehnen (bei TASK-035 bzw. Kernanbindung beachten).
- 2026-12-18: Review `docs/reviews/REVIEW-2026-12-18-task-054.md` und `SECURITY-2026-12-18-task-054.md`: bestanden. Restfunde gebündelt in TASK-070 (Backlog).
