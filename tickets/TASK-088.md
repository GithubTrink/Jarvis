---
# ── Identifikation ─────────────────────────────────────────────
id: TASK-088
type: TASK
title: "Prototyp-Komfort: Schlüsseldatei, Echo-Modul selbst laden, nur eine Instanz"
parent: STORY-008
depends_on: [TASK-026, TASK-032]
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
  trigger: "PO 2026-12-18: erst sehen, ob es grundsätzlich funktioniert; Prototyp vor weiterem Härten"
  summary: "Erster lauffähiger Prototyp, Kern von TASK-062"

# ── Anforderungen ──────────────────────────────────────────────
requirements:
  sys_req: []
  swr: []
  swr_new: []

# ── Architektur ────────────────────────────────────────────────
architecture:
  components: []
  adr: []
  interfaces: []

# ── Implementierung ────────────────────────────────────────────
implementation:
  domain: BE
  sw_components: []
  units: []

# ── Verifikation ───────────────────────────────────────────────
verification:
  methods: [unit]
  tests: [tests/test_komfort_start.py, tests/test_app.py]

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
  - { ts: 2026-12-18T14:00:00Z, by: PO, event: created, to: done, note: "Auftrag des PO im Dialog; umgesetzt und erledigt" }
---

## Beschreibung
- **Ziel:** Der Prototyp startet ohne Handarbeit: Schlüssel, Echo-Unterdrückung und alte Instanzen erledigt Jarvis selbst.
- **Entscheidung PO (2026-12-18):** Der Schlüssel soll nicht jedes Mal in der Shell gesetzt werden; das Echo-Modul nicht jedes Mal von Hand geladen; eine ältere Instanz darf beendet werden. Das ersetzt für den Schlüssel die Einschränkung „nur aus der Prozessumgebung“ aus TASK-087 (security-decisions §2 sieht die Datei im Projektstamm ohnehin vor).
- **Technischer Inhalt:** `sec/schluesseldatei.py` (nur die Variable `ANTHROPIC_API_KEY`, Umgebung gewinnt, Rechtewarnung, Wert nie ausgegeben); `voice/audio_in.lade_echo_cancel` (lädt `module-echo-cancel` nur, wenn es fehlt); `einzelinstanz.py` (PID-Datei in `XDG_RUNTIME_DIR`, beendet nur Prozesse mit `-m jarvis`, SIGTERM dann SIGKILL; SIGTERM beendet den Lauf sauber).

## Akzeptanzkriterien
- [x] Ohne gesetzte Variable wird der Schlüssel aus der Schlüsseldatei im Projektstamm geladen, nie ausgegeben, geschwärzt registriert (Tests).
- [x] Fehlendes `module-echo-cancel` wird beim Start geladen, vorhandenes nicht doppelt (Tests mit Fake-`pactl`).
- [x] Eine ältere Instanz wird beendet, fremde Prozesse nicht (Tests).

## Notizen & Entscheidungen
- 2026-12-18: Tests nutzen einen neutral benannten Schlüsseldatei-Ersatz, weil die Test-Leitplanke das Öffnen jeder `.env` verbietet (unverändert).

## Nachtrag 2026-12-18 – PO-Entscheidung „Antwort ohne Format einfach sprechen“
- Antwortet das Modell ganz ohne `<sprechtext>`/`<anzeige>`/`<meta>` (reiner Fließtext), spricht der Prototyp-Start den bereinigten Text (max. 600 Zeichen) statt „Das hat nicht geklappt“.
- Bewusste Abweichung von ARCH-003, **nur** im Prototyp-Start (`Orchestrator(fliesstext=True)` in `app.py`); Standard der Bibliothek bleibt Verwerfen, der Injektionstest PI-14 bleibt unverändert. Antworten mit Markierungsnamen (`<meta` usw.) nehmen den Weg nie.
- Vor einem Release (G9) zu klären: Fließtext-Weg beibehalten oder entfernen (Sicherheitsabwägung PI-14).
