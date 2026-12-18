# Jarvis

Privater Sprachassistent. Prototyp: `python -m jarvis --sprache --ohne-anzeige` (Mikrofon) oder `--text` (Tastatur);
`--fake` läuft ohne Schlüssel und Kosten. Einrichtung: `docs/prototyp-starten.md`, Modelle: `docs/model-setup.md`.

## Aufbau (src/jarvis)
- `core/` – Dialog (Zustände, Unterbrechen), Befehle ohne Modell, Orchestrator, Prompt, Antwortmodus. Kennt weder Audio noch Qt (`core/ports.py`).
- `voice/` – Mikrofon, VAD, Spracherkennung (Parakeet), Sprachausgabe (Piper).
- `model/` – Modell-Port mit Adaptern (Claude, Probe), Kostengrenze je Lauf.
- `anzeige/` – Qt-Anzeige als eigener Prozess; `ipc/` – Server im Kern.
- `sec/` – Schwärzung von Schlüsseln, Schlüsseldatei. `config/` – YAML-Konfiguration.

## Offen
Tickets in `tickets/`; zurückgestellte Härtung und Ausbau in `docs/stufe2/`; Review in `docs/reviews/`.
