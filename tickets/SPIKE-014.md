---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-014
type: SPIKE
title: "Durchstich: Antwortzeit Sprache → Haiku → Sprache messen"
parent: EPIC-002
depends_on: []
sprint: null
release: "0.1.0"
timebox_days: 2

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R3
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Vertikaler Durchstich misst Satzende bis erste hörbare Silbe (R-01)"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-006, SWR-VOICE-003]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-010, ARCH-011, ARCH-012, ARCH-017]
  adr: [ARCH-001, ARCH-002, ARCH-003]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: INT
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis]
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
  - { ts: 2026-12-16T20:05:22Z, by: R2, event: created, to: backlog }
  - { ts: 2026-12-16T20:08:16Z, by: PO, event: status, from: backlog, to: ready }
  - { ts: 2026-12-16T20:14:02Z, by: R3, event: status, from: ready, to: implementation, note: "Messskript fertig, echter Lauf durch PO" }
  - { ts: 2026-12-16T21:11:55Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Messen, ob „Antwort beginnt nach unter 2 s“ (SWR-VOICE-006, Risiko R-01) mit der entschiedenen Architektur erreichbar ist, bevor die Stories darauf aufbauen.
- **Ausgangslage:** SPIKE-003 ergab whisper-base+Prompt 1,18 s Median für die Erkennung; Architektur rechnet mit nur ~0,25 s für das Modell (architecture.md §8, P-02). Spike-Umgebung `~/.local/share/jarvis-dev/spike-003/` (venv, Modelle) ist vorhanden.
- **Technischer Inhalt:** Wegwerf-Skript unter `spikes/SPIKE-014/` (kein Produktivcode):
  - Kette echo-bereinigte PipeWire-Quelle → Silero-VAD (Nachlauf variieren: 300/500/700 ms) → whisper-base int8 mit Steuerwort-Prompt → Claude Haiku über `anthropic`-SDK mit Streaming und Antwortformat `<sprechtext>` zuerst (ARCH-003) → Piper satzweise ab dem ersten Satz.
  - Zeitstempel je Stufe: Satzende (VAD), Erkennung fertig, erstes Token, erster Satz fertig, erste Audioausgabe; Median/P90 über N = 20 einfache Anfragen (aufgezeichnete Äußerungen abspielen, kein Live-Mikrofon nötig).
  - Varianten: Prompt-Caching an/aus, Verbindung warm gehalten, VAD-Nachlauf.
  - Zusätzlich ARCH-001 Prüfpunkt 1a: Echo-Test mit ≥ 10 Läufen (Selbstunterbrechung VAD).
  - Aktuelle Haiku-Modell-ID und Preise vor dem Lauf belegen (ARCH-002 Prüfpunkt 3).
- **Kosten:** echte Modellaufrufe nur hier, mit Kostenprotokoll; Obergrenze 1 USD für den ganzen Spike. Schlüssel nur aus der Umgebung, nie ausgeben.
- **Ergebnis:** Bericht `docs/spikes/SPIKE-014-durchstich.md` (Messwerte, Engpass, Empfehlung) und Nachtrag in ARCH-001/ARCH-002; der PO legt danach den Zielwert von SWR-VOICE-006 fest.
- **Abgrenzung:** keine Anzeige, kein Gedächtnis, keine Befehle; Code wird nicht übernommen.
- **Abhängigkeiten / Risiken:** Auflage A-1 (Deny-Regeln) vor dem Lauf gesetzt; Aufnahmen bleiben lokal.

## Akzeptanzkriterien
- [x] Median und P90 „Satzende → erste hörbare Silbe“ über 20 Anfragen je Variante sind gemessen und im Bericht aufgeschlüsselt nach Stufe
- [x] Echo-Test mit ≥ 10 Läufen ausgewertet (ARCH-001 Prüfpunkt 1a)
- [x] Kostenprotokoll liegt vor, Summe ≤ 1 USD
- [x] Empfehlung für den Zielwert von SWR-VOICE-006 und für Maßnahmen liegt dem PO vor; ARCH-001/002 sind nachgetragen

## Auswirkungsanalyse
Teil von EPIC-002 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-16: Messlauf des PO ausgewertet: 3,65 s / 4,17 s (warm+cache, 500 ms), Engpass Erkennung 1,2 s und Haiku erster Satz 0,95 s. Bericht und Empfehlung (Option A: Stufe 1 < 2,5 s / < 3,0 s) liegen dem PO vor; ARCH-001/002 nachgetragen. Letztes Kriterium hakt ab, sobald der PO entschieden hat.
- 2026-12-16: Empfehlung liegt dem PO vor (SPIKE-014-durchstich.md, fortgeführt in SPIKE-040/041); Zielwert SWR-VOICE-006 nach Stufe 2 erreichbar (1,54 / 1,78 s).
