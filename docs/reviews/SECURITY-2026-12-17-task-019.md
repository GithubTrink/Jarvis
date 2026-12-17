# Security-Audit G8 – TASK-019 IPC-Server Kern ↔ Anzeige

| | |
|---|---|
| Datum | 2026-12-17 |
| Gegenstand | Commit f8946db: `src/jarvis/ipc/server.py`, `schema.py`, `ipc-nachricht.schema.json`, `tests/test_ipc.py` |
| Maßstab | Auflagen A-4, A-9 (REVIEW-2026-12-16-security-g2), ARCH-005, `docs/ipc-api.md`, threat-model VG-3 |
| Prüfer | Security-Auditor (R10), nur lesend; Bericht übertragen von der Hauptsitzung |
| Ergebnis | **Bestanden mit Auflage** – keine kritischen oder hohen Befunde; M-1 vor TASK-032 beheben (TASK-054) |

## Erfüllt
- Verzeichnis 0700, Symlink- und Eigentümerprüfung per `lstat`; Socket unter `umask 077`, danach 0600; fremde Datei am Socket-Pfad wird nicht gelöscht. TOCTOU nur innerhalb des eigenen 0700-Verzeichnisses (Restrisiko gleicher Benutzer, akzeptiert).
- `SO_PEERCRED` korrekt ausgewertet, vor jedem Lesen und vor dem Ersetzen einer Verbindung; nicht lesbare Angabe → Abweisung.
- Eingang: 1-MiB-Zeilengrenze, `RecursionError` abgefangen, Allowlist mit 4 Arten, `unevaluatedProperties: false`, eigene `date-time`-Prüfung (FormatChecker prüft ohne Zusatzpaket nicht) – A-4 erfüllt.
- Ausgang: ganze Nachricht vor der Schemaprüfung geschwärzt – A-9 für IPC erfüllt.
- Protokoll ohne Inhalte; `typ` nur bei Muster `^[a-z_]{1,40}$`.

## Befunde
| ID | Schwere | Fundstelle | Befund | Folge |
|---|---|---|---|---|
| M-1 | mittel | `server.py:247-265` | Kern sendet Zeilen über 1 MiB (gültiges `zustand_voll` bis 2,2 MB; Steuerzeichen als `\u0001` versechsfacht). Eine vertragstreue Anzeige trennt und hängt in einer Schleife; auslösbar über Modellausgaben. | TASK-054 |
| N-1 | niedrig | `server.py:135-142`, `:121` | Zweite Instanz löscht den Socket einer laufenden. | TASK-054 |
| N-2 | niedrig | `server.py:216-219` | Ungebremste Warnungen bei abgewiesenen Nachrichten. | TASK-054 |
| N-3 | niedrig | `server.py:40-47` | `XDG_RUNTIME_DIR` selbst nicht geprüft; fehlend → `FileNotFoundError`. | TASK-054 |

Hinweise: `sende()` ist nicht threadsicher (Audio-Thread muss `call_soon_threadsafe` nutzen – Integration); gekürzte Schlüsselreste unter 10 Zeichen nach `sk-ant-` sind eine Grenze des Schwärzers (TASK-050).

**Freigabe: ja (unter Auflage M-1 in TASK-054 vor TASK-032).**
