# Security-Audit G8 – TASK-018 Modell-Gateway, Fake-Modell, Anthropic-Adapter, Antwortparser

| | |
|---|---|
| Datum | 2026-12-17 |
| Gegenstand | Commit 5ba00f1: `src/jarvis/model/port.py`, `fake.py`, `anthropic_adapter.py`, `antwort.py`, `docs/schemas/modell-antwort.schema.json` |
| Maßstab | Auflagen A-3, A-5, A-9 (REVIEW-2026-12-16-security-g2), ARCH-002, ARCH-003 |
| Prüfer | Security-Auditor (R10), nur lesend, ohne echten Modellaufruf; Bericht übertragen von der Hauptsitzung |
| Ergebnis | **Bestanden mit Auflage** – keine kritischen oder hohen Befunde; M-1 vor Anschluss des Orchestrators beheben (TASK-055) |

## Erfüllt
- SDK-Import nur im Adapter; Schlüssel nur über `Geheimnisquelle.hole`; Fehlermeldungen nur mit Klassennamen; `max_retries=0`.
- Prompt (fester und variabler Teil, Nachrichten) und Adapterfehler werden vor dem Weiterreichen geschwärzt (A-9).
- A-3: `datum` mit ASCII-`fullmatch` und Kalenderprüfung – Traversal, Zeilenumbruch, fremde Ziffern, 2026-02-30 abgewiesen; bedingte Pflichtfelder wirken.
- Eingeschleuste Marken: `<eskalation/>` nur vor dem ersten Abschnitt, doppeltes `<meta>` ungültig, Marken im Sprechtext bleiben Text; Puffer begrenzt.
- Stream wird bei Abbruch, Fehler, Zeitlimit und `GeneratorExit` geschlossen.

## Befunde
| ID | Schwere | Fundstelle | Befund |
|---|---|---|---|
| M-1 | mittel | `antwort.py` `ende()` | Tief verschachteltes `meta` → `RecursionError` wird nicht abgefangen; per Prompt Injection auslösbar, Gesprächszug bricht ab. |
| N-1 | niedrig | `antwort.py` | `NaN` besteht `minimum`/`maximum`; Eskalation wird still übersprungen. |
| N-2 | niedrig | `antwort.py` | Sprechtext geht vor der 4000-Zeichen-Grenze stückweise hinaus. |
| N-3 | niedrig | `antwort.py` `_verwerfe` | Aufwand quadratisch in der Textlänge (durch `max_tokens` praktisch begrenzt). |
| N-4 | niedrig | `port.py` `Abbruchsignal` | Rückrufe werden nie abgemeldet. |
| N-5 | niedrig | – | `<eskalation ebene_3>` per Injection als Kostenhebel; Grenze A-2 im Orchestrator ziehen. |
| N-6 | niedrig | `anthropic_adapter.py` | Nicht-`APIError`-Ausnahmen gehen ungeschwärzt weiter; Aufrufer müssen `ProtokollFilter`/`schwaerze_ausnahme` nutzen. |

**Freigabe: ja (Auflage M-1, mit N-1, in TASK-055 vor dem Orchestrator TASK-026).**
