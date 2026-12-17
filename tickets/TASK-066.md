---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-066
type: TECH
title: "Startskript spikes/echt-messen für Spike-Messläufe mit echtem Modell"
parent: STORY-012
depends_on: []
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
  reason: po_request
  trigger: "Freigabe PO 2026-12-17: Spike-Messläufe selbständig, Kostengrenze 1 USD"
  summary: "Messläufe ohne manuellen Schritt des PO, Schlüssel nur im Messprozess"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-OPS-001]
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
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
    - tests/test_echt_messen.py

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
  G7: passed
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
  - { ts: 2026-12-17T23:00:00Z, by: PO, event: created, to: implementation, note: "Auftrag PO: Startskript schreiben" }
  - { ts: 2026-12-17T23:00:00Z, by: R4, event: status, from: implementation, to: review, note: "Durchsicht durch PO vor dem Commit" }
  - { ts: 2026-12-18T10:00:00Z, by: R4, event: status, from: review, to: done, note: "G8 Runde 2 bestanden, erster echter Lauf erfolgreich" }
---

## Beschreibung
- **Ziel:** Spike-Messläufe mit echtem Modell darf der Agent künftig selbst starten (Freigabe PO 2026-12-17), ohne die Schlüsseldatei selbst zu lesen.
- **Technischer Inhalt:** `spikes/echt-messen SPIKE-NNN messen|probe [Argumente]`
  - startet nur `spikes/SPIKE-NNN/messung.py` (ID per Regex geprüft);
  - bricht ab, wenn das Messskript nicht genau einmal `KOSTEN_GRENZE_USD` mit einem Wert in (0, 1.00] setzt;
  - liest den Schlüssel nur bei `messen`, nur die Zeile `ANTHROPIC_API_KEY`, ohne die Datei auszuführen; übergibt ihn nur dem Messprozess, gibt ihn nie aus; `probe` läuft ohne Schlüssel.
- **Abgrenzung:** Die Sperre auf das direkte Lesen der Schlüsseldatei bleibt. Tests laufen weiter mit Fake-Modell.
- **Risiken:** Die automatische Prüfung im Auto-Modus kann den Aufruf sperren; dann entscheidet der PO über eine Erlaubnis in seinen Einstellungen.

## Akzeptanzkriterien
- [x] Ungültige Spike-ID und fehlendes Messskript brechen mit Rückgabewert 2 ab (manuell geprüft)
- [x] `probe` läuft ohne Schlüssel (manuell geprüft mit `--help`)
- [x] Durchsicht des Skripts durch den PO (2026-12-17: „Skript passt“)
- [x] Security-Audit Runde 1 (SECURITY-2026-12-17-task-066): hoch SEC-F-01 und mittel -02/-03 behoben (nur Projekt-venv, committeter und unveränderter Code, strenge Kostengrenzenprüfung, Minimalumgebung); -04/-05/-06 mit behoben
- [x] Security-Audit Runde 2 bestanden (G8, SECURITY-2026-12-18-task-066-runde2); SEC-F-07/-08/-09 vor dem ersten Lauf nachgezogen (PATH fest, BASH_ENV/Funktionen, GIT_*, assume-unchanged, pycache_prefix, Grenzmuster)
- [x] Erster echter Lauf über das Skript mit Kostenprotokoll (2026-12-18, SPIKE-063 `latenz`, 0,0048 USD, 21 Aufrufe, Schlüsselübergabe und Minimalumgebung funktionieren)

## Notizen & Entscheidungen
- 2026-12-17: Durchsicht PO ok, committet. Offen: Security-Audit, erster echter Lauf (mit TASK-065).
- 2026-12-17: Audit Runde 1 zurück (SEC-F-01 hoch). Behoben im Skript. Test der Schlüsselübergabe nicht möglich, weil die Testleitplanke das Öffnen einer Schlüsseldatei verbietet; ein Parameter für einen anderen Dateinamen wurde vom Auto-Modus blockiert und nicht umgesetzt. Restrisiko für den PO: Löschen von `docs/spikes/SPIKE-063-kosten.csv` setzt die Gesamtsumme zurück (SEC-F-02); optional eigener Spike-Schlüssel mit Ausgabenlimit (SEC-F-01).
- 2026-12-18: Runde 2 bestanden mit zwei mittleren Funden (SEC-F-07/-08), beide behoben (36 Tests). Restrisiken PO: Löschen der Kostenprotokoll-CSV setzt die Summe zurück; beschreibbare venv (.pth); Messprozess ohne Sandbox; kein eigener Spike-Schlüssel.
