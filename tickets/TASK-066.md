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
status: review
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
  - { ts: 2026-12-17T23:00:00Z, by: PO, event: created, to: implementation, note: "Auftrag PO: Startskript schreiben" }
  - { ts: 2026-12-17T23:00:00Z, by: R4, event: status, from: implementation, to: review, note: "Durchsicht durch PO vor dem Commit" }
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
- [ ] Erster echter Lauf über das Skript mit Kostenprotokoll

## Notizen & Entscheidungen
- 2026-12-17: Durchsicht PO ok, committet. Offen: Security-Audit, erster echter Lauf (mit TASK-065).
