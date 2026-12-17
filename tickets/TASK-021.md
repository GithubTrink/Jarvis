---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-021
type: TASK
title: "Spracherkennung (Parakeet TDT, Vosk für „Jarvis weiter“)"
parent: STORY-005
depends_on: [TASK-015]
sprint: null
release: "0.1.0"
timebox_days: null

# ── Status & Zuständigkeit ─────────────────────────────────────
status: done
owner: R4-INT
priority: null
estimate: null
blocked: null
loop_count: 0

# ── Änderungsgrund ─────────────────────────────────────────────
change:
  reason: new_feature
  trigger: "EPIC-002 P4-Zerlegung nach G2 (2026-12-16)"
  summary: "Erkenner-Port mit zwei Adaptern"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: [SYS-REQ-DLG-001]
  swr: [SWR-VOICE-002]
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: [ARCH-011]
  adr: [ARCH-001]
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: INT
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [analysis, integration]
  tests: [tests/test_stt.py, tests/test_stt_referenz.py]

# ── Auswirkung & Risiko ────────────────────────────────────────
impact:
  risk: low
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
  - { ts: 2026-12-17T16:05:00Z, by: PO, event: status, from: backlog, to: ready, note: "Freigabe ganze Stufe 1" }
  - { ts: 2026-12-17T19:40:00Z, by: R4, event: status, from: ready, to: implementation, note: "parallel in eigener Worktree" }
  - { ts: 2026-12-17T21:45:00Z, by: R4, event: status, from: implementation, to: done }
---

## Beschreibung
- **Ziel:** Deutsche Erkennung mit Fachbegriffen nach ARCH-001 C′ mit Nachtrag 2026-12-17 (Parakeet TDT).
- **Technischer Inhalt:**
  - Port `Erkenner.erkenne(audio) → Text`; Adapter Parakeet TDT 0.6B v3, mehrsprachige Fassung von NVIDIA (ONNX über `onnx-asr`, int8 U8U8, 0,3 s Randstille, Vorab-Erkennung an Sprechpausen, Steuerwort-Abgleich); Adapter Vosk small mit fester Wortliste nur für „Jarvis weiter“.
  - Einrichtung: Modell laden und mit U8U8 quantisieren (Vorlage `spikes/SPIKE-014/alternativen.py vorbereiten`), SHA-256 festhalten.
  - Vorlage für Adapter und Schwellen: `Parakeet` in `spikes/SPIKE-014/alternativen.py`.
  - Modelldateien offline (`HF_HUB_OFFLINE=1`) mit SHA-256-Prüfung.
  - Audio laden über ffmpeg (PyAV-Inkompatibilität aus SPIKE-003).
- **Prüfdaten:** Aufnahmen aus SPIKE-003 (lokal, nicht im Repo) bzw. synthetische Testdateien im Repo.

## Akzeptanzkriterien
- [x] SWR-VOICE-002: Auf dem Referenzsatz SPIKE-003/043 (50 Aufnahmen) Wortfehlerrate ohne Zahlensätze ≤ 8 % (Grenze vom PO am 2026-12-17 festgelegt; gemessen 4,1 %) und ≥ 24 von 33 Fachbegriffen erkannt.
- [x] Vorab-Erkennung: Stücke bis zu einer Sprechpause (≥ `stt.pause_ms`, Standard 200 ms; Stück ≥ `stt.stueck_s`, Standard 2 s) werden während der Äußerung erkannt, nach Sprechende nur der Rest (Test mit synthetischem Audio)
- [x] Steuerwort-Abgleich: kurze Äußerungen (≤ 4 Wörter) mit ähnlichen Wörtern („Javis“, „Stop“) ergeben die Steuerworte der Liste (Unit-Test)

## Auswirkungsanalyse
Teil von STORY-005 (EPIC-002, Stufe 1). Sicherheitsauflagen: `docs/reviews/REVIEW-2026-12-16-security-g2.md`.

## Notizen & Entscheidungen
- 2026-12-16 (SPIKE-041): Erkennung während der Äußerung nach `spikes/SPIKE-014/inkrementell.py`: Fenster (Entscheidung PO zu SPIKE-041), Teildurchläufe je 1 s mit LocalAgreement, Schluss ab Pausenbeginn mit Präfix, Audio mit Stille auffüllen, Textlänge nach Sprechdauer begrenzen, 4 Threads (8 sind langsamer). Bericht `docs/spikes/SPIKE-041-bericht.md`.
- 2026-12-17: PO-Entscheidung (G2): Parakeet TDT statt whisper-base (ARCH-001 Nachtrag, SPIKE-044/045). Fenster-Kriterium `stt.fenster_s` entfällt, ersetzt durch Vorab-Erkennung und Steuerwort-Abgleich. Neue Abhängigkeiten `onnx-asr`, `onnx` (nur Einrichtung).
- 2026-12-17: PO: Fassung v3 (mehrsprachig) freigegeben, Grenze SWR-VOICE-002 ≤ 8 % auf 50 Aufnahmen (SPIKE-043).
- 2026-12-17 PO: freigegeben (backlog → ready), Freigabe ganze Stufe 1.
- 2026-12-17: Umsetzung parallel in eigener Git-Worktree (Wunsch PO); Zusammenführen, Kritiker und Abschluss in der Hauptsitzung.
- 2026-12-17: umgesetzt in Worktree (Commit 5fc19bc): Port `Erkenner` und `VorabErkennung` (`stt`), `stt_parakeet` (v3, U8, 4 Threads), `stt_vosk` (Steuerwörter im Mute), `steuerwort`, `einrichtung` (Quantisierung, `sha256.json`), `audiodatei` (ffmpeg).
- Nachweis Referenzsatz SPIKE-003/043 (50 Aufnahmen, `tests/test_stt_referenz.py`, Silero-VAD): Wortfehlerrate ohne Zahlensätze 4,1 % (15/369, Grenze ≤ 8 %), Fachbegriffe 27/33 (≥ 24), 39 Stücke vorab erkannt. Läuft in ci/local mit, überspringt sich ohne Modell/Aufnahmen (CI).
- Kritiker Runde 1 zurück (F-01 hoch: ffmpeg ohne minimale Umgebung; F-02: Referenztest per addopts abgewählt) → Nachbesserung 0d3f81d; Runde 2 bestanden (`docs/reviews/REVIEW-2026-12-17-task-021.md`).
- Abweichungen: Pausenerkennung ohne VAD nur über festen Pegel, Anschluss an Silero aus TASK-020 offen; Integrationstest nimmt Silero und Parakeet aus der Spike-Umgebung, ohne Prüfsummenprüfung (dort keine `sha256.json`); kein Download in der Einrichtung (→ TASK-058); Steuerwortliste aus allen Wörtern von `befehle.yaml`. Restfunde → TASK-059.
