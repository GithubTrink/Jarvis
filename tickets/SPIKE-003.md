---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-003
type: SPIKE                  # EPIC | STORY | TASK | BUG | SPIKE
title: "Spracherkennung und Echo auf dem Laptop messen"
parent: EPIC-002               # übergeordnetes Ticket
depends_on: []                 # Voraussetzungen [ID, …]: msdp next wählt das Ticket erst, wenn alle done/cancelled sind
sprint: null                   # leer bei Kanban
release: null                  # "X.Y.Z" – Release, dem das Ticket zugeordnet ist (Bug: beim Abschluss automatisch, docs/02 P8)
timebox_days: 3                # nur SPIKE

# ── Status & Zuständigkeit ─────────────────────────────────────
status: ready                  # Spalten-ID (docs/05 §2 „Board-Spalten“; Stufe L: tickets/_config/board.yaml)
owner: R3                     # aktuell zuständige Rolle oder Person
priority: null                 # 1 = höchste, gesetzt durch PO
estimate: null                 # Einheit laut workflow.estimation
blocked: null                  # { reason: "...", waiting_for: PO } oder null
loop_count: 0                  # Rückweisungen am aktuellen Gate

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature          # new_feature | defect | improvement | refactoring |
                               # technical_debt | security | regulatory | process
  trigger: "konzept.md §4.1, §13"# Auslöser/Quelle (z. B. DEC-007, RM-003, FND-017)
  summary: "STT-Varianten und Echo-Unterdrückung auf dem i7-8565U messen und eine Variante empfehlen"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []                  # im Rahmen des Tickets neu anzulegen (Entwurf)

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
  adr: []
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: ALG                  # UX | FE | BE | EMB | ALG | DATA | INT | SEC
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis]            # unit | integration | e2e | review | analysis
  tests: []

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: medium                 # low | medium | high
  safety_relevant: false
  security_relevant: false     # true → G2 mit R10, Threat-Model-Update prüfen
  compatibility: ""
  affected_tickets: []

# ── Gate-Ergebnisse ────────────────────────────────────────────
gates:                         # je Gate: { result: passed|failed|skipped, date, by, ref }
  G1: null
  G2: null
  G3: null
  G4: null
  G5: null
  G6: null
  G7: null                     # nur STORY (Abnahme durch den Kritiker)
  G8: null                     # nur Release-Ticket (TASK „Release X.Y.Z“ mit gesetztem release, bereitet G8/G9 vor)
  G9: null                     # nur Release-Ticket

# ── Verknüpfungen ──────────────────────────────────────────────
links:
  branch: null
  merge_request: null
  handover: null               # .agents/handover/<ID>/ (nur M/L)
  decisions: []
  origin: null                 # nur Bestand: RM-/FND-ID der Roadmap bzw. Analyse

# ── Verlauf (nur anhängen, nie ändern) ─────────────────────────
history:
  - { ts: 2026-12-16T15:31:50Z, by: R1, event: created, to: backlog }
  - { ts: 2026-12-16T16:08:48Z, by: PO, event: status, to: ready }
---

## Beschreibung
- **Ziel:** Entscheidungsgrundlage (ADR) für die Spracherkennung und die Echo-Unterdrückung in Stufe 1.
- **Ausgangslage:** Laptop ohne GPU (i7-8565U, 31 GB RAM); Raummikrofon und Monitorlautsprecher; Risiko „zu langsam“ und „Jarvis hört sich selbst“.
- **Technischer Inhalt:**
  - Varianten: faster-whisper `small` und `base` (int8, CPU), Vosk (deutsches Modell), ein Cloud-Dienst als Vergleich.
  - Messung je Variante mit 20 eigenen typischen Sätzen, über das Raummikrofon aufgenommen (gleiche Dateien für alle, konzept §4.1; Mindestmaß des Profils agent-system N ≥ 10): Latenz Satzende→Text, Wortfehlerrate, CPU-Last, RAM.
  - Echo: PipeWire-Modul echo-cancel + Silero VAD; Anteil der Selbstunterbrechungen, während Piper spricht.
  - Ergebnis in `docs/spikes/SPIKE-003-stt.md` mit Rohdaten; Empfehlung als ADR-Entwurf.
- **Abgrenzung:** keine Produktivintegration; Cloud-Dienst nur mit Testaufnahmen, nie mit Live-Mikrofon im Raum.
- **Abhängigkeiten / Risiken:** neue Python-Abhängigkeiten nur in einer Spike-Umgebung; Kosten des Cloud-Vergleichs ≤ 1 USD.

## Akzeptanzkriterien
- [ ] Je Variante 20 Messungen mit Latenz, Fehlerrate, CPU- und RAM-Last dokumentiert
- [ ] Echo-Test mit und ohne echo-cancel dokumentiert
- [ ] Empfehlung mit Begründung als ADR-Entwurf
- [ ] Timebox 3 Tage eingehalten oder Abbruch begründet

## Auswirkungsanalyse
Bestimmt die Reaktionszeit (Erfolgskriterium 7) und den Datenschutz (lokal vs. Cloud).

## Notizen & Entscheidungen
- 2026-12-16 PO: freigegeben (backlog → ready).
