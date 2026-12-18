# Aufgehoben für Stufe 2 (Werkzeuge, Mails, Web)

Beim Aufräumen nach `docs/reviews/REVIEW-2026-12-18-aufblaehung.md` (TASK-089) wurde die Härtung auf das Nötige für den
Prototyp zurückgebaut (Entscheidung PO 2026-12-18). Was dort stand, ist nicht verloren:

- `test_prompt_injection.py.txt` – Injektionstests gegen Prompt, Antwortformat und Eskalation (Fälle: `tests/fixtures/prompt_injection/cases.yaml`).
- Im Git-Verlauf vor TASK-089 (Commit `a94ca4a`): IPC-Härtung mit Peer-UID, Sperrdatei und JSON-Schema in beide Richtungen
  (`src/jarvis/ipc/server.py`, `schema.py`), Schwärzung mit abgeleiteten Mustern und Ausnahme-Hooks (`src/jarvis/sec/`),
  Maskierung von Fremdinhalten (`src/jarvis/core/prompt.py`), Netzsperre der Anzeige, Härtungstests
  (`tests/test_*_haerten.py`, `tests/test_leitplanken_*.py`), Vosk, `VorabErkennung`.
- Bedrohungsmodell und Sicherheitsentscheidungen: `docs/` (unverändert).

Vor Stufe 2 sind diese Teile wieder einzuführen, soweit Fremdinhalte oder Werkzeuge hinzukommen.
