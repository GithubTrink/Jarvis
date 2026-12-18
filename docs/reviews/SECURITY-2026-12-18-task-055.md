# Security-Audit G8 – TASK-055 Modell-Gateway härten

**Datum:** 2026-12-18 · **Commits:** 73e5111, ae49b6d (Basis 8496e8b, Branch `worktree-agent-aef5101effb9f7971`) · **Prüfer:** R10 (eigener Kontext)
**Scope:** `src/jarvis/model/antwort.py`, `anthropic_adapter.py`, `port.py`, `modell-antwort.schema.json` (Paketkopie), `pyproject.toml`, `tests/conftest.py`, `tests/test_modell_haerten.py`. Auflagen aus `SECURITY-2026-12-17-task-018.md` (M-1, N-1..N-4, N-6) und `REVIEW-2026-12-17-task-018.md` (F-01, F-02, F-04).
**Domänen:** agent-system (`process/domains/agent-system/profil.md`; eigene Security-Checkliste liegt dort nicht vor), Invarianten S1–S14, A1–A9.

## Zusammenfassung

| Schweregrad | Anzahl | behoben | offen |
|---|---|---|---|
| kritisch | 0 | – | 0 |
| hoch | 0 | – | 0 |
| mittel | 0 | – | 0 |
| niedrig | 4 | – | 4 |

Alle Auflagen aus TASK-018 sind umgesetzt und mit Tests belegt; M-1 (Voraussetzung für TASK-026) ist erfüllt.

## Prüfungen
| Prüfung | Werkzeug / Methode | Ergebnis |
|---|---|---|
| Secret-Scan | `ci/tools/secret_scan.py` über den Worktree (Exit 0); Diff 8496e8b..ae49b6d auf Schlüsselmuster | ohne Fund; `sk-geheim` in Tests ist Attrappe |
| Abhängigkeiten | Diff `pyproject.toml` | keine neue Abhängigkeit, nur package-data |
| Tests | `.venv/bin/python -m pytest` im Worktree | 902 bestanden |
| Kein echter Modellaufruf / kein Zugriff auf Schlüsseldatei | Lesen der Tests, Leitplanken in `conftest.py` | Tests nutzen `FalscherClient`/`FalscherStrom`, Netzsperre autouse, kein `netz`-Marker; Subprozess-Test mit minimaler Umgebung (nur `PYTHONPATH`, `PATH`), importiert nur `antwort` |
| Parser-Grenzen | eigene Missbrauchsproben (Scratchpad) | s. unten |
| S6 / N-6 Schwärzung | Code + Probe | `AdapterFehler(Klassenname) from None`; `traceback.format_exception` (Schwaerzer/ProtokollFilter) unterdrückt den Kontext |
| A1/A7 | Parser als Grenze für Modellausgabe | eingeschleuste Abschnitte/Marken bleiben Daten, Ergebnis `Ungueltig` |

### Missbrauchsproben (Python 3.12.3, Projekt-venv)
- `meta` mit 20 000 `[`: `meta ist zu lang` (MAX_META 16 000) – keine Ausnahme.
- `meta` = 8 000 × `[` + 8 000 × `]` (genau 16 000 Zeichen): `RecursionError` aus `json.loads` wird gefangen → `zu tief verschachtelt`; auch im Thread und mit gesenktem Rekursionslimit.
- Verschachtelung bis Tiefe ~7 930 in `eskalation`, `lokale_aktion`, `thema`, `schritte` (innerhalb der Längengrenze): `json.loads` gelingt, Schemaprüfung liefert `Ungueltig`, keine Ausnahme.
- `NaN`, `Infinity`, `-Infinity`: abgewiesen (`parse_constant`).
- `meta` mit 2 Mio. Zeichen: sofort `zu lang` (7 ms).
- Laufzeit `_verwerfe`/`_verwerf_laenge` bei 50k/100k/200k Zeichen aus `<`, `<s`, `<sprechtex`, `<eskalation ` in 3er-Stücken: annähernd linear (z. B. 0,32/0,55/1,1 s für `<s`).
- Sprechtext 5 000 Zeichen / zwei Sprechtext-Abschnitte à 3 000: ausgegeben und im Objekt höchstens 4 000.
- Schema: wird per `importlib.resources` aus dem Paket geladen, kein Pfad aus Eingaben, `@cache`; Manipulation setzt Schreibrechte auf das installierte Paket voraus (gleiche Vertrauensstufe wie der Code). Gleichheit mit `docs/schemas` per Test.
- Abbruch: `abmelden` vergleicht gebundene Methoden (`strom.close == strom.close` ist wahr), Entfernen unter Sperre; `abbrechen` ruft Rückrufe außerhalb der Sperre – keine Verklemmung. `finally` meldet auch bei `GeneratorExit` ab.
- `_ist_ueberlastet`: robust gegen fremde Körper (`None`, Text, Liste, falsche Typen) – per Test belegt.

## Befunde

### SEC-F-01 Offener Sprechtext-Abschnitt umgeht die 4000-Zeichen-Kappung um bis zu 12 Zeichen
- Kategorie: Robustheit / N-2
- Schweregrad: niedrig
- Beleg: `src/jarvis/model/antwort.py:213-214` – in `ende()` wird der Restpuffer bei offenem Abschnitt ohne `_gib` angehängt. Probe: `<sprechtext>` + 5 000 × `a` + `</sprechtex` in 7er-Stücken → `Ungueltig.sprechtext` hat 4 011 Zeichen.
- Beschreibung: Der Rest ist höchstens ein Anfang von `</sprechtext>` (≤ 12 Zeichen); kein praktischer Schaden, aber die Zusage „höchstens 4000“ gilt für `Ungueltig.sprechtext` nicht exakt.
- Empfehlung: Rest im Abschnitt `sprechtext` ebenfalls kappen (oder über `_gib` leiten, ohne Ereignis).
- Akzeptanzkriterium: Test mit offenem Abschnitt, `len(ergebnis.sprechtext) <= 4000`.
- Status: offen (Backlog)

### SEC-F-02 `RecursionError` nur um `json.loads`, nicht um die Schemaprüfung
- Kategorie: Robustheit / M-1 (Restpunkt)
- Schweregrad: niedrig
- Beleg: `antwort.py:232-241` – `pruefe(objekt)` (jsonschema, erzeugt Meldungen mit `repr` des Werts) liegt außerhalb des `try`. Unter 3.12.3 nicht auslösbar (Tiefe durch MAX_META auf ~7 930 begrenzt, Proben oben ohne Ausnahme), hängt aber an der C-Rekursionsgrenze der Python-Version.
- Empfehlung: `pruefe` ebenfalls in `except RecursionError` fassen oder vorab die Verschachtelungstiefe begrenzen (z. B. 32).
- Akzeptanzkriterium: Test mit Tiefe knapp unter der `json`-Grenze in einem Feld wie `eskalation` ergibt `Ungueltig`, auch bei gesenktem Rekursionslimit.
- Status: offen (Backlog)

### SEC-F-03 `Ungueltig.grund` enthält Modell-/Gesprächsinhalt in voller Länge
- Kategorie: S6
- Schweregrad: niedrig
- Beleg: `antwort.py:66, 235, 241` – jsonschema-Meldungen enthalten den `repr` des fehlerhaften Werts; Probe: `grund` bis ~15 900 Zeichen.
- Beschreibung: Kein Geheimnis (der Schlüssel gelangt nicht in die Modellausgabe), aber Inhalte des Gesprächs können über `grund` in Protokolle gelangen.
- Empfehlung: Beim Protokollieren im Orchestrator (TASK-026) `grund` kürzen (z. B. 200 Zeichen) und nur über den `ProtokollFilter` ausgeben.
- Akzeptanzkriterium: Orchestrator-Test: protokollierter Grund ≤ Grenze.
- Status: offen, an TASK-026 weitergeben

### SEC-F-04 `AdapterFehler` hält die Originalausnahme weiter in `__context__`; Conftest entfernt nur drei GIT-Variablen
- Kategorie: S6 / Testumgebung
- Schweregrad: niedrig
- Beleg: `anthropic_adapter.py:100, 131` – `raise ... from None` setzt `__suppress_context__`, `__context__` bleibt gesetzt (Test prüft nur `__cause__`/`__suppress_context__`, `test_modell_haerten.py:172-173`). Die Standard-Tracebacks (auch `schwaerze_ausnahme`, `ProtokollFilter`) geben den Kontext nicht aus; Werkzeuge, die `__context__` selbst durchlaufen oder lokale Variablen erfassen, schon. – `tests/conftest.py:33-34` entfernt `GIT_INDEX_FILE`, `GIT_DIR`, `GIT_WORK_TREE`; weitere vom Hook ggf. geerbte Variablen (`GIT_COMMON_DIR`, `GIT_OBJECT_DIRECTORY`, `GIT_CONFIG_PARAMETERS`) bleiben. Die Änderung selbst ist rein schützend und senkt kein Prüfniveau.
- Empfehlung: Hinweis in der Docstring von `AdapterFehler` bzw. Regel „Ausnahmen nur über Schwaerzer protokollieren“; im Conftest optional alle `GIT_*` außer `GIT_EXEC_PATH` entfernen.
- Akzeptanzkriterium: keine – Hinweis.
- Status: offen (Backlog, optional)

## Ergebnis
**G8:** Go (bestanden). Keine kritischen, hohen oder mittleren Befunde; Auflage M-1 erfüllt, TASK-026 nicht mehr blockiert. Restrisiken: SEC-F-01/-02/-04 Backlog, SEC-F-03 als Vorgabe an TASK-026.
