---
id: TASK-139
type: TASK
title: "Debug-Audio in den Projektordner (logs/debug) statt ~/.jarvis/debug"
level: B
parent: null
depends_on: []
sprint: null
release: "0.1.0"
status: done
owner: R4-BE
change:
  reason: new_feature
  trigger: "PO 2026-12-19: Debug-Ordner in den Projektordner, damit der Agent bei Fehlersuche hineinsehen kann (Sperrregel für ~/.jarvis)"
  summary: "Debug-Audio nach logs/debug/audio (nicht versioniert); Override JARVIS_DEBUG_DIR"
history:
  - { ts: 2026-12-19T00:00:00Z, by: PO, event: created, to: ready, note: "PO-Wunsch" }
  - { ts: 2026-12-19T00:00:00Z, by: R4, event: status, from: ready, to: done, note: "umgesetzt, Tests grün" }
---

## Beschreibung
- **Ziel:** Das Debug-Audio liegt im Projektordner `logs/debug/audio/` (in `.gitignore` über `logs/`), damit bei Fehlersuche Einsicht möglich ist, ohne `~/.jarvis` freizugeben.
- **Technisch:** `jarvis.pfade.debug_verzeichnis()`; Override `JARVIS_DEBUG_DIR` (Tests setzen ihn auf ein Temp-Verzeichnis); `DebugMitschnitt` nutzt es als Vorgabe.
- **Hinweis:** Das Projekt liegt auf einem Netzlaufwerk; Dateirechte 0700/0600 sind dort nicht erzwingbar. Aufbewahrung weiter höchstens 24 h. Alte Dateien unter `~/.jarvis/debug` verschiebt der PO selbst.

## Akzeptanzkriterien
- [x] Debug-Audio wird unter `logs/debug/audio/` abgelegt (Test `test_swr_voice_008_mit_debug_dateien_ausser_im_mute`)
- [x] Tests schreiben nie in den echten Projektordner (Override per conftest)

## Notizen & Entscheidungen
- 2026-12-19 PO: gewünscht, damit Debug-Daten wieder lesbar sind.
