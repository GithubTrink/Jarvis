# Sicherheitsaudit G8 – TASK-050 (Schwärzung vollständig)

- Datum: 2026-12-18 · Prüfer: Security-Auditor (frischer Kontext) · Umfang: Commit abe96de, Nachprüfung b8b48cc (Basis 2d666b5)
- Grundlage: Auflagen M-2, M-3, N-1..N-3 (G8 zu TASK-017) und F-01, F-02 (`REVIEW-2026-12-17-task-017.md`)
- Hinweis: Der Auditor schreibt keine Dateien; dieser Bericht wurde von der Hauptsession aus seinen Rückmeldungen angelegt.

## Geprüft
- Diff, Ticket und Auflagen gelesen; Gesamtsuite im Worktree (1003, nach der Nacharbeit 1013 bestanden); `ci/tools/secret_scan.py`: 0; in den Tests nur Platzhalter („sk-ant“ + „-“ + erfundene Werte); eigene Prüfskripte ohne Modellaufruf, ohne Zugriff auf die Schlüsseldatei.

## Was hält
- `extra=`-Felder (auch verschachtelt, bytes, Mengen, doppelte dict-Schlüssel nach dem Schwärzen), Formatfehler (werfen nie, auch bei werfendem `__str__`/`__repr__`), zyklische/tiefe Zusatzfelder (nur feste Ersatzzeile), dict-Argumente, `stack_info`, `exc_text`.
- Leerraum/Zeilenumbruch im Schlüssel, Präfixe ab 16 Zeichen, base64-Formen; einheitliche Marke `[GESCHWÄRZT]`.
- Hooks: `sys.excepthook`, `threading.excepthook`, asyncio-Fehler (Standard-Handler und Protokoll); Filter an Root, `lastResort` und später erzeugten Handlern.
- Laufzeit mit echtem Schlüsselmuster: 1,1 MB in 0,055 s; Störeingaben linear.

## Befunde
| ID | Schwere | Stelle | Inhalt | Stand |
|---|---|---|---|---|
| M-1 | mittel | `absicherung.installiere` | `sys.unraisablehook` nicht abgedeckt (Ausnahme in `__del__` ungeschwärzt auf stderr), ebenso Warnungen aus Bibliotheken. | **behoben** in b8b48cc: Hook gesetzt und in `rueckgaengig` wiederhergestellt; Warnungen über schwärzendes `warnings.showwarning` (statt `captureWarnings`, das Warnungen verschluckte) – vom Auditor als gleichwertig/besser bewertet; längstes Restbruchstück 2 Zeichen |
| M-2 | mittel | `_vollmuster`, `_praefixmuster`, `_MUSTER` | Umbrochener Schlüssel in maskierter Form (`repr`/JSON, wörtlich `\n`) nur teilweise geschwärzt. | **behoben**: Lücke `(?:\s\|\\[nrt])*`; Umbruch nach 11/16/40/80 Zeichen als repr, JSON, JSON mit `\r\n`, roh: höchstens 1 Zeichen bleibt (registrierter Schlüssel) |
| N-1 | niedrig | `_vollmuster`/`_praefixmuster` | ReDoS bei registrierten Werten mit Leerraum (kubisch). | **behoben**: Leerraum im Wert vor dem Mustersbau entfernt; 40 000 Leerzeichen in 0,008 s |
| N-2 | niedrig | `schwaerzung.py` | Nicht abgedeckt: End-/Mittelstücke ab 16 Zeichen, base64 mit Versatz (Basic-Auth), hex, UTF-16-bytes. | Backlog TASK-076 / Restrisiko |
| N-3 | niedrig | `ProtokollFilter` | Standardfelder (`threadName`, `name`, `funcName`, `pathname`, `taskName`) nicht geschwärzt. | Backlog TASK-076 |
| N-4 | niedrig | Bauart | Umgehung über `handler.filters = []`, direkten `emit()`-Aufruf oder Handler ohne `Handler.__init__`. | Dokumentieren; Architekturtest in TASK-028 |
| N-5 | niedrig | `rueckgaengig`, `_aktiv` | Zwei Installationen mit zwei Schwärzern: Rücknahme in falscher Reihenfolge lässt Hooks der ersten aktiv. | Backlog TASK-076 |
| N-6 | niedrig | Verdrahtung | `installiere()`/`behandle_loop()` werden in `src/` nirgends aufgerufen. | **Auflage**: spätestens mit TASK-028 bzw. dem Start-Ticket einbinden, mit Test |
| N-7 | niedrig | `_LEER` + `_vollmuster`/`_praefixmuster` | Enthält ein registrierter Wert selbst einen Backslash vor n/r/t, wird die neue Lücke mehrdeutig (Probe: 53,8 s bei 40 000 Folgen). Derzeit nicht ausnutzbar (nur der API-Schlüssel ohne Backslash ist registriert). | Backlog TASK-076 |
| N-8 | niedrig | `_MUSTER` | Unregistrierter Schlüssel mit JSON-maskiertem `\r\n` (zwei Folgen hintereinander): nur der Teil bis zum Umbruch geschwärzt. Registrierter Schlüssel nicht betroffen. | Backlog TASK-076 |

## Urteil
Erstes Urteil: G8 bestanden mit zwei mittleren Funden, die vor dem Merge behoben werden sollten. Nach der Nacharbeit und erneuter Probe: **G8: bestanden.** Keine kritischen oder hohen Befunde.
