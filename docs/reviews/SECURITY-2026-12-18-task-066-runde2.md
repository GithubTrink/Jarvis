# Security-Audit-Bericht – Jarvis · TASK-066 Runde 2 (`spikes/echt-messen`)

**Datum:** 2026-12-18 · **Commit:** 54a5c7a · **Prüfer:** R10 (Subagent; Bericht von der Hauptsitzung abgelegt) · **Grundlage:** SECURITY-2026-12-17-task-066, `06_Security_Invarianten.md` (S5, S7, S13, A4)

Die Schlüsseldatei wurde nicht gelesen. Alle Versuche liefen in Kopien im Scratch-Verzeichnis, mit Stub-Python und ohne Schlüsseldatei.

## Status der Funde aus Runde 1
| Fund | Status | Nachweis |
|---|---|---|
| SEC-F-01 hoch | behoben (Grundfall) | `JARVIS_PY` gilt nur noch für „probe“; „messen“ bricht bei unversioniertem oder geändertem Code ab; Tests vorhanden. Gezielte Umgehungen: SEC-F-07, SEC-F-08 |
| SEC-F-02 mittel | behoben, Rest niedrig | Alle 14 Varianten abgewiesen; Restlücken: SEC-F-09 |
| SEC-F-03 mittel | behoben | `env -i` mit Allowlist; `src/` setzt keine `base_url` |
| SEC-F-04 niedrig | behoben, nicht getestet | Testleitplanke verbietet die Schlüsseldatei; die Übergabe prüft erst der erste echte Lauf |
| SEC-F-05 niedrig | behoben | `readlink -f`, `CDPATH=''`, `cd -P` |
| SEC-F-06 niedrig | behoben | 26 Tests, Modus 100755 |

## Neue Befunde
### SEC-F-07 Die Aufruferumgebung steuert die Shell des Skripts vor `env -i` (mittel)
- `env -i` wirkt erst spät. Davor kommen `git`, `grep`, `tail`, `sed`, `awk`, `env` über den PATH des Aufrufers; außerdem wirken `BASH_ENV` und exportierte Funktionen.
- Mit eigenem `git` im PATH, `BASH_FUNC_git%%` oder einer DEBUG-Falle über `BASH_ENV` erreicht geänderter Code die Schlüsselphase; die Falle sieht die Variablen des Skripts, also auch den Schlüsselwert. `set +x` schützt nicht.
- Empfehlung: Am Anfang `PATH=/usr/bin:/bin`; bei „messen“ abbrechen, wenn `BASH_ENV`/`ENV` gesetzt sind oder exportierte Funktionen existieren; Schlüsselzeile ohne fremde Programme lesen.
- Akzeptanz: Tests mit fremdem `git` im PATH, `BASH_FUNC_git%%`, `BASH_ENV` → rc 2 vor der Schlüsselphase.

### SEC-F-08 Die Prüfung „unverändert gegenüber HEAD“ ist umgehbar (mittel)
- Umgehungen: `git update-index --assume-unchanged` / `--skip-worktree`; `GIT_DIR`/`GIT_WORK_TREE` auf ein Schatten-Repo; veraltete `__pycache__/*.pyc` mit passender Größe und Zeit; eine `json.pyc` im Spike-Ordner. `.gitignore` blendet `*.pyc` und `__pycache__/` aus, `git status --porcelain` zeigt Ignoriertes nicht.
- Die venv ist ignoriert und beschreibbar (`.pth`-Dateien führen beim Start Code aus). Nicht ausnutzbar: `sitecustomize`/`usercustomize` (Benutzer-site in der venv aus, `PYTHONPATH` entfernt `env -i`).
- Empfehlung: `src` und Spike-Ordner aus HEAD exportieren (`git archive`) und von dort starten; Python mit `-E -s -B -X pycache_prefix=<frisches Verzeichnis>`; `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE` entfernen; `git ls-files -v` auf Kleinbuchstaben/`S` prüfen; venv als Restrisiko festhalten.
- Akzeptanz: Tests mit assume-unchanged, `GIT_DIR`, ignorierter `.pyc` → rc 2 bzw. wirkungslos.

### SEC-F-09 Restliche Lücken der Kostengrenzen-Prüfung (niedrig)
- Durch kommen `kasse.grenze = 99`, `Kasse(p, pr, l, 99)`, `def __init__(self, grenze: float = 99)`, `Kasse(…, **{"grenze": 99})`. Jede Änderung steht im Commit, sobald SEC-F-08 geschlossen ist.
- Empfehlung: `grenze` in jeder Form außer in der Kassendefinition verbieten oder die Kasse prüft `grenze <= KOSTEN_GRENZE_USD` selbst.

## Restrisiken (Entscheidung PO)
- Löschen von `docs/spikes/SPIKE-063-kosten.csv` setzt die Gesamtsumme zurück.
- Der Messprozess hat volle Benutzerrechte und kann Verzeichnisse außerhalb des Projekts lesen (keine Sandbox).
- Code, den der Agent schreibt, sieht den Schlüssel; technisch begrenzt nur ein eigener Spike-Schlüssel mit Ausgabenlimit.
- Die Schlüsselübergabe ist nicht automatisch getestet.

## Ergebnis
SEC-F-01 ist im Grundfall behoben (Debug-Dump oder `JARVIS_PY` genügen nicht mehr). Wer den Schlüssel gezielt erreichen will, muss Prüfungen aushebeln (SEC-F-07/-08), das ist gleichwertig zum Umgehen der Agenten-Sperren selbst. Empfehlung: SEC-F-07 und SEC-F-08 vor dem ersten echten Lauf beheben.

**URTEIL: G8 bestanden** (kein kritischer oder hoher Fund offen; zwei mittlere vor dem ersten echten Lauf).
