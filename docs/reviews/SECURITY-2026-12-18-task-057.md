# Sicherheitsaudit G8 – TASK-057 (Audioeingang härten)

- Datum: 2026-12-18 · Prüfer: Security-Auditor (frischer Kontext) · Umfang: Commit e6ec24b, Nachprüfung 5d4f6f2 (Basis 2d666b5)
- Grundlage: `REVIEW-2026-12-17-task-020.md` F-01..F-06, Auflage A-9 (`starte()`)
- Hinweis: Der Auditor schreibt keine Dateien; dieser Bericht wurde von der Hauptsession aus seinen Rückmeldungen angelegt.

## Geprüft
- Diff, Ticket und `sec/umgebung.py` gelesen; Tests im Worktree (`test_audio_in_haerten.py`, `test_audio_in.py`, `test_debug_audio.py`): 65, nach der Nacharbeit 72 bestanden.
- `pactl` (Version 16.1) auf dem Laptop direkt aufgerufen, um die Sprache der Ausgabe zu prüfen; eigene Prüfskripte für den Parser bei deutscher Ausgabe und den Fehlerpfad in `laufen()`; Repo und Worktree auf Audiodateien durchsucht.

## Was hält
- `pactl`-Aufruf: Argumentliste ohne Shell, keine Eingaben von außen, Zeitlimit 5 s, über `starte()` mit minimaler Umgebung (A-9).
- Fail-closed: Fehler, fehlender eigener Strom (nach 5 Versuchen) oder `quelle_name=None` ergeben `ok=False`; zwischen Stromstart und bestandener Prüfung wird kein Block verarbeitet; bei Fehlschlag wird geschlossen und `echo_fehlt` gemeldet.
- Löschen: Dateinamen nur aus `iterdir()` des festen Verzeichnisses (kein Pfad-Traversal), Symlinks nur als Link entfernt, neue Dateien mit `O_CREAT|O_EXCL` und 0600, Verzeichnis 0700, fremde Dateinamen übersprungen, `_loeschen` unter Sperre mit `missing_ok`.
- Race „Debug aus“ beim Speichern geschlossen (Flag vor `alle_loeschen()`, erneute Prüfung nach `speichern()`); Mute: im Mute beginnende oder endende Äußerungen werden nicht mitgeschnitten; 24-h-Grenze hält über einen Neustart.
- Keine Aufnahmen im Repo; Tests leiten `XDG_DATA_HOME` per autouse-Fixture in tmp um.

## Befunde
| ID | Schwere | Stelle | Inhalt | Stand |
|---|---|---|---|---|
| M-1 | mittel | `audio_in.py` `laufen()`, `SounddeviceQuelle.bloecke()` | Nach einer Ausnahme (VAD, Gerät, Parser) wurde die Quelle nicht geschlossen; der `InputStream` lief weiter (Mikrofon aktiv, ca. 230 MB/h Puffer). | **behoben** in 5d4f6f2 (`finally: schliessen()`, `try/finally` in `bloecke()`); Proben für VAD-Fehler, fehlgeschlagene Bindung und Generator-Abbruch: Strom gestoppt und geschlossen |
| M-2 | mittel (Funktion) | `_source_output_quellen`, `bindung_pruefen` | `starte()` gibt `LANG` weiter; auf dem Laptop (`de_DE.UTF-8`) antwortet `pactl` deutsch, der Parser fand nichts, die Prüfung scheiterte immer (fail-closed, aber Zuhören unmöglich). | **behoben** in 5d4f6f2 (`LC_ALL=C` für beide pactl-Aufrufe, Test mit nachgebauter deutscher Ausgabe) |
| N-1 | niedrig | `bindung_pruefen` | Bindung nur einmal beim Start geprüft; Wechsel der Quelle im Betrieb bleibt unbemerkt. | Backlog TASK-073 |
| N-2 | niedrig | `laufen()` | `getattr(…, "bindung_pruefen", None)` ist fail-open für Quellen ohne die Methode. | Backlog TASK-073 |
| N-3 | niedrig | `laufen()` → `aufraeumen()` | Aufruf außerhalb von `try`; Fehler beendete den Thread still. | **behoben** in 5d4f6f2 |
| N-4 | niedrig | Ereignis `fehler` | Text enthält `str(fehler)` (Pfade, Gerätenamen), keine Audio-Inhalte. | Backlog TASK-073 |
| N-5 | niedrig | `_source_output_quellen` | `application.process.id` setzt der Client selbst; gleicher Benutzer, außerhalb des Bedrohungsmodells. | zur Kenntnis |
| N-6 | niedrig (vorher vorhanden) | `bloecke()` | `PULSE_SOURCE` wird prozessweit gesetzt; `starte()` filtert die Variable für Kindprozesse. | Backlog TASK-073 |

## Urteil
Erstes Urteil: G8 zurück (M-1, M-2). Nach der Nacharbeit und erneuter Probe: **G8 bestanden.** Gerätetest am echten Mikrofon (Kriterium 5) steht beim PO aus.
