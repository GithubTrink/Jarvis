---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-040
type: SPIKE
title: "Erkennung während der Äußerung: Prototyp und Messung"
parent: EPIC-002
depends_on: [SPIKE-014]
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
  trigger: "PO 2026-12-16: Erkennung schon während des Sprechens beginnen (SPIKE-014 Maßnahme M5)"
  summary: "Kurzfenster-Encoder, Teildurchläufe während der Äußerung, Schlussdurchlauf mit Präfix ab Pausenbeginn; offline auf den Aufnahmen messen"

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
  - { ts: 2026-12-16T20:41:14Z, by: PO, event: created, to: ready, note: "PO: bau es so um, dass die Erkennung schon während des Sprechens beginnt" }
  - { ts: 2026-12-16T20:41:14Z, by: R4, event: status, from: ready, to: implementation }
  - { ts: 2026-12-16T20:48:47Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Belegen, ob die Erkennung mit Beginn schon während der Äußerung den Antwortbeginn unter 2 s (SWR-VOICE-006, Median; P90 < 2,5 s) bringt – ohne schlechtere Erkennung.
- **Ausgangslage (SPIKE-014):** Erkennung 1,21 s nach Satzende, fast konstant. Ursache: faster-whisper 1.2.1 füllt jedes Stück auf 30 s auf (`pad_or_trim`), der Encoder braucht dafür ≈ 1 s; mit 10 s Fenster 0,32 s, mit 5 s 0,14 s (Messung 2026-12-16). 8 statt 4 Threads sind langsamer (M4 verworfen).
- **Technischer Inhalt (Wegwerf-Code `spikes/SPIKE-014/inkrementell.py`, Spike-venv):**
  - Kurzfenster: Mel-Merkmale nur über die gesprochene Länge (auf volle Sekunde aufgerundet), direkt `model.generate` von CTranslate2, Steuerwort-Prompt wie bisher.
  - Teildurchläufe: während der Äußerung je 1 s ein Durchlauf über das bisher Gesprochene; stabiler Anfang = gemeinsamer Wortanfang der letzten zwei Durchläufe (LocalAgreement).
  - Schlussdurchlauf: startet am Pausenbeginn (Annahme 0,1 s nach Sprechende) parallel zum Nachlauf 300 ms, mit dem stabilen Anfang (ohne letztes Wort) als Präfix.
  - Gesamtzeit je Äußerung aus neuer Erkennung + gemessenen Haiku- und Piper-Zeiten derselben Äußerung aus SPIKE-014 (warm+cache), Stille am Anfang abgeschnitten. Keine neuen Modellaufrufe, keine Kosten.
- **Abgrenzung:** Kein Produktivcode; Umsetzung folgt im Erkennungsticket nach Entscheidung des PO.

## Akzeptanzkriterien
- [x] Erkennungszeit nach Satzende und Wortfehlerrate für Referenz (30 s), Kurzfenster und inkrementell über die 20 Aufnahmen gemessen
- [x] Teildurchläufe halten Echtzeit (jeder Durchlauf < 1 s Abstand) oder die Abweichung ist benannt
- [x] Gesamtzeit Satzende → erste hörbare Silbe als Median und P90 berechnet, Bericht in `docs/spikes/SPIKE-040-inkrementell.md`

## Notizen & Entscheidungen
- 2026-12-16: Freigabe durch den PO im Dialog.
- 2026-12-16: Messung offline (`spikes/SPIKE-014/inkrementell.py`): inkrementell 0,57 s Erkennung nach Satzende statt 1,73 s, Wortfehler 18,6 % statt 16,0 %; gesamt ≈ 2,09 / 2,45 s auf ruhigem Rechner. Bericht `docs/spikes/SPIKE-040-inkrementell.md`. Wegwerf-Code, kein Produktivcode → kein Kritiker-Lauf.
