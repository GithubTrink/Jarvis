# Security-Audit G8 – TASK-054 IPC-Server härten

Datum 2026-12-18 · Gegenstand: `git diff main...worktree-agent-ae06e374cde5a94e5` (Commit fcac921: `server.py`, beide Schemakopien, `ipc-api.md`, `tests/test_ipc_haerten.py`) · Maßstab: SECURITY-2026-12-17-task-019 (M-1, N-1–N-3), `security-decisions.md`, `threat-model.md` VG-3, S2/S6/S7 · Prüfer: R10 (Security-Auditor, nur lesend; Bericht von der Hauptsitzung abgelegt).

**URTEIL: G8 bestanden.** Kein kritischer, hoher oder mittlerer Befund. M-1 erfüllt, N-1 bis N-3 behoben.

## Geprüft und erfüllt
- **Tests:** `test_ipc_haerten.py` und `test_ipc.py` 123/123 grün; Secret-Scan über den Branch ohne Fund; keine neuen Abhängigkeiten (`fcntl`, `errno` Standardbibliothek).
- **Übergröße beim Senden (M-1):** Bytelänge nach `json.dumps(...).encode()` gegen `max_zeile`; Übergröße verworfen, ohne Inhalt protokolliert. Ungünstigster Fall von `zustand_voll` (alle Felder voll, 4-Byte-Zeichen) nachgerechnet: 1.005.795 B, 42.781 B Reserve unter 1 MiB.
- **Steuerzeichen:** C0, DEL, C1, einzelne Surrogate gefiltert, **vor** Schwärzung und Schema. Proben `sk-\x01ant-…`, `…\x85…`, `sk-\ud800ant-…` ergeben `[GESCHWÄRZT]`; die Reihenfolge ist richtig (umgekehrt wäre es eine Lücke).
- **flock:** Sperrdatei `O_NOFOLLOW|O_CREAT`, 0600, nicht vererbbar (CLOEXEC); Symlink → ELOOP, Abbruch ohne Anlegen des Ziels; Sperre vor `_binde`.
- **Socket ersetzen:** nur bei `ECONNREFUSED`, sonst `IpcFehler`; fremde Dateiarten werden nie gelöscht. TOCTOU nur im eigenen 0700-Verzeichnis (derselbe Benutzer), Restrisiko wie TASK-019 akzeptiert.
- **Eigener Socket (N-1 aus TASK-019):** Löschen nur bei passendem (Gerät, Inode), auch beim Scheitern von `start_unix_server`; Inode-Wiederverwendung durch die gehaltene Sperre ausgeschlossen.
- **XDG_RUNTIME_DIR (N-3 aus TASK-019):** per `lstat`: vorhanden, Verzeichnis, kein Link, eigener Benutzer, keine Gruppen-/Fremdrechte.
- **Drosselung (N-2 aus TASK-019):** Trennung nach mehr als 20 abgewiesenen Nachrichten (höchstens 21 Warnungen je Verbindung); gültige Nachrichten zählen nicht.
- **anzeige_fehler:** `art` über `_lesbar` (`^[a-z_]{1,40}$`), `bezug_id` ganze Zahl ≥ 0; keine Inhalte im Protokoll (S6).

## Befunde
| ID | Schwere | Fundstelle | Befund | Empfehlung |
|---|---|---|---|---|
| N-1 | niedrig | Schema `zustand_voll.fenster.items` | Ohne `additionalProperties: false`: beliebige Zusatzfelder schemagültig, Größe nicht begrenzt (Probe 3 MB schemagültig, wird dann verworfen, Anzeige ohne Abbild); Schlüssel nicht gefiltert. | `additionalProperties: false` mit Test |
| N-2 | niedrig | `server.py` `_einreihen` | `number` lässt NaN/±Inf zu (z. B. `kosten.rest_usd`); `json.dumps` schreibt `NaN` (ungültiges JSON) → Anzeige trennt und verbindet in Schleife. Sehr große ganze Zahlen werfen `ValueError` aus `pruefe`/`dumps`, die Ausnahme verlässt `sende()`. | `allow_nan=False`, Prüfung und Serialisierung in `try`, verwerfen und protokollieren; Test mit NaN |
| N-3 | niedrig | `tests/test_ipc_haerten.py` | Kein Regressionstest für die Reihenfolge Filter → Schwärzung. | Test `sk-\x01ant-…` → `[GESCHWÄRZT]` |
| N-4 | niedrig (vorher vorhanden, TASK-050) | `sec/schwaerzung.py` | Unsichtbare Formatzeichen (U+200B, U+00AD) im Schlüssel umgehen das Muster. | Beim Schwärzer behandeln |

## Hinweise (keine Befunde)
- Sperrdatei als Symlink → roher `OSError` statt `IpcFehler` (sicherer Abbruch, uneinheitliche Meldung).
- Die Probe-Verbindung blockiert den Start bis zu 1 s; verdrängt die Anzeige einer älteren Instanz ohne Sperre.
- Ablehnungszähler gilt je Verbindung, nicht je Zeitraum; nur derselbe Benutzer kann das ausnutzen, vertretbar.
- `modell-antwort.schema.json` erlaubt für `anzeige` 4000 Zeichen; die spätere Abbildung (TASK-035) muss auf 1000 kürzen oder ablehnen.
- Ein relativer `XDG_RUNTIME_DIR` wird laut Code nicht abgewiesen (Probe vom Auto-Modus blockiert).
- Offen: Systemtest mit `ss` und Socket 0600 (TASK-035).

**Freigabe: ja.** N-1 und N-2 vor TASK-032 bzw. TASK-035 als Ticket nachziehen.
