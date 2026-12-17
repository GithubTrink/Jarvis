---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-016
type: TASK
title: "Konfiguration und Uhr"
parent: STORY-012
depends_on: [TASK-015]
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
  summary: "YAML-Konfiguration mit Schema-Prüfung und Uhr-Port mit simulierter Uhr"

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
  tests: [tests/test_konfiguration.py, tests/test_uhr.py]

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: low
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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-17T16:15:00Z, by: R4, event: status, from: ready, to: implementation }
  - { ts: 2026-12-17T16:45:00Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Alle Einstellungen in lesbaren YAML-Dateien unter `~/.config/jarvis/`, geprüft beim Start; Zeit über einen Port, damit Tests mit simulierter Uhr laufen.
- **Technischer Inhalt:**
  - Dateien nach ARCH-008: `jarvis.yaml`, `befehle.yaml`, `antwort.yaml`, `modelle.yaml`, `preise.yaml`, `budget.yaml` (Stichtag 11, Tageswarnung 10 USD), `audio.yaml`, `anzeige.yaml`; Vorgaben im Paket, Nutzerwerte überschreiben.
  - Nur `yaml.safe_load`, Prüfung gegen Code-Typen (unveränderliche dataclasses, keine weitere Abhängigkeit; PO 2026-12-17), typisierte Werte; Fehler mit Datei und Schlüssel.
  - Ungültige Nutzerdatei → ignoriert, Standardwerte gelten, Warnung (ARCH-008); unbekannte Schlüssel → Warnung; Schlüssel wie `api_key` werden abgelehnt.
  - Standardwerte als Paketdaten `src/jarvis/config/default/*.yaml` (ARCH-008 nennt `config/default/`; im Paket, damit die Installation sie mitbringt).
  - Auflage A-6: Ist ein Ausweichzugang `aktiv: true`, ist `ausweich.budget_usd` Pflicht, sonst Startabbruch.
  - `Uhr`-Port: jetzt, schlafen, Zeitgeber; Echtzeit- und simulierte Uhr; Tages-, Monats- (Stichtag) und Pausenereignisse.
- **Abgrenzung:** keine Oberfläche zum Bearbeiten.

## Akzeptanzkriterien
- [x] SWR-CORE-019: Änderung von Befehlswort, Satzgrenze „kurz“ und Modellname in der Konfiguration wirkt nach Neustart (Test).
- [x] A-6: Konfiguration mit `ausweich.aktiv: true` ohne `budget_usd` bricht den Start mit Fehlermeldung ab (Test)
- [x] Simulierte Uhr löst Tageswechsel und Stichtag (11.) korrekt aus (Test)

## Auswirkungsanalyse
Teil von STORY-012 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17 Sinnprüfung: Abweichung „JSON-Schema“ (Ticket) vs. „Code-Typen“ (ARCH-008); PO: dataclasses ohne neue Abhängigkeit. PyYAML ist mit ARCH-008 (G2) entschieden und wird als Abhängigkeit eingetragen.
- 2026-12-17: Umsetzung `jarvis.config` (dataclasses, Standardwerte als Paketdaten), `jarvis.core.uhr` (simulierte und Echtzeit-Uhr). 115 Tests grün, Abdeckung 99 %. Kritiker: bestanden (`docs/reviews/REVIEW-2026-12-17-task-016.md`); Funde als TASK-047 (Härtung), TASK-048 (Echtzeituhr), TASK-049 (Schema-Abgleich, Preise).
