---
# ── Identifikation ─────────────────────────────────────────────
id: SPIKE-044
type: SPIKE
title: "Zwei Alternativen zur Spracherkennung: Parakeet TDT und Whisper large-v3-turbo (deutsch), optimiert und verglichen"
parent: EPIC-002
depends_on: [SPIKE-040, SPIKE-041]
sprint: null
release: "0.1.0"
timebox_days: 3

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
  trigger: "PO 2026-12-17: Erkennung ist performancekritisch, Qualität muss weiter steigen – zwei Alternativen erstellen und ähnlich weit optimieren wie whisper-base"
  summary: "Zwei lokale Erkenner gegen whisper-base (SPIKE-040/041) auf denselben Aufnahmen: Wortfehler, Fachbegriffe, Wartezeit nach Sprechende"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-006, SWR-VOICE-003]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-010, ARCH-011, ARCH-012, ARCH-017]
  adr: [ARCH-001]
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
  - { ts: 2026-12-17T05:40:00Z, by: PO, event: created, to: ready, note: "Auftrag PO: zwei Alternativen, ähnlich weit optimieren" }
  - { ts: 2026-12-17T05:40:00Z, by: R4, event: status, from: ready, to: implementation }
  - { ts: 2026-12-17T15:00:00Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Höhere Erkennungsgüte als whisper-base (10-s-Fenster 16,8 % Wortfehler, 10/14 Fachbegriffe) bei weiterhin < 2 s Antwortzeit (SWR-VOICE-006).
- **Ausgangslage:** whisper-base int8 mit Steuerwort-Vorgabe, Erkennung während des Sprechens, 10-s-Fenster (SPIKE-040/041, ARCH-001 Nachtrag); Rechner ohne GPU (i7-8565U, 4 Kerne).
- **Alternative 1 – NVIDIA Parakeet TDT 0.6B v3** (Transducer, nicht autoregressiv, Länge des Encoders = Länge der Äußerung): mehrsprachiges Grundmodell (`istupakov/parakeet-tdt-0.6b-v3-onnx`) und deutsche Nachschulung primeLine (`OpenVoiceOS-Model-Exports/primeline-parakeet-onnx`), int8-ONNX über `onnx-asr` 0.13 (MIT, nur numpy + onnxruntime). Lizenz Modelle CC-BY-4.0.
- **Alternative 2 – Whisper large-v3-turbo, deutsch nachtrainiert** (primeLine, CT2-Umwandlung `jimmymeister/whisper-large-v3-turbo-german-ct2`), Apache-2.0; läuft im vorhandenen faster-whisper-Stack, Vorgabe der Steuerworte und Präfix-Technik aus SPIKE-040 übertragbar.
- **Optimierung wie bei whisper-base:** Fenster/Länge, Rand-Stille, Threads, Erkennung während des Sprechens, Steuerwort-Vorgabe (wo das Modell sie kennt); Ziel ist die Wartezeit nach Sprechende.
- **Abgrenzung:** Spike, Wegwerfcode in `spikes/`; keine Cloud; keine Modellaufrufe, keine Kosten. Neue Abhängigkeiten nur in der Spike-venv; Übernahme ins Produkt entscheidet der PO (ARCH-001).
- **Risiko:** Third-Party-Umwandlungen (ONNX/CT2) – reine Gewichtsdateien, Herkunft im Bericht genannt; Turbo-Encoder (32 Schichten) vermutlich zu langsam für < 2 s.

## Akzeptanzkriterien
- [x] Beide Alternativen auf denselben Aufnahmen wie whisper-base gemessen: Wortfehler ohne Zahlensätze, Fachbegriffe, Rechenzeit nach Sprechende (`docs/spikes/SPIKE-044-alternativen.md`)
- [x] Je Alternative die Optimierungen versucht und mit Ergebnis dokumentiert (übernommen / verworfen)
- [x] Empfehlung an den PO mit Abschätzung der Gesamtantwortzeit (Bezug SPIKE-041: 1,54 s Median)
- [x] Auswertung auf allen 50 Aufnahmen, sobald s21–s50 vorliegen (gemeinsam mit SPIKE-043)

## Notizen & Entscheidungen
- 2026-12-17: Gemessen auf 20 Aufnahmen + 8 langen Äußerungen (`docs/spikes/SPIKE-044-alternativen.md`, Bericht `SPIKE-044-bericht.md`): whisper-base 16,8 % · Parakeet deutsch 2,4 % · Parakeet v3 2,4 % · Whisper-turbo-de 4,0 %; Warten 0,41 / 0,61 / 0,58 / 1,80 s (Last 7–9).
- Veröffentlichte Parakeet-int8 (U8S8) liefern auf AVX2 ohne VNNI leeren Text → selbst mit U8U8 quantisiert (`alternativen.py vorbereiten`).
- Empfehlung: Umstieg auf Parakeet TDT (Änderung ARCH-001, G2 beim PO); 1a/1b nach 50 Aufnahmen; vorher Stufe-2-Messlauf mit Parakeet.
- Neue Pakete nur in der Spike-venv: onnx-asr 0.13 (MIT), onnx 1.23 (Apache-2.0).
- 2026-12-17: Messlauf mit Haiku (SPIKE-045) bestätigt: Parakeet +0,16–0,20 s Median, P90 unverändert 1,57–1,58 s, alle < 2 s.
- 2026-12-17: **PO-Entscheidung (G2): Wechsel auf Parakeet TDT freigegeben; SWR-VOICE-006 endgültig bestätigt.** Eingetragen in ARCH-001 (Nachtrag), requirements/software.yaml, architecture.md, model-setup.md, third-party.md, TASK-021.
- 2026-12-17: 50 Aufnahmen ausgewertet (mit SPIKE-043): v3 4,1 %, deutsch 4,9 %, base 21,1 %, turbo 7,6 %. Empfehlung v3 (1b).
