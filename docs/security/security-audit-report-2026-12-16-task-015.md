# Security-Prüfung TASK-015 (R10, G8 im Umfang des Tickets) – 2026-12-16

*Abgelegt vom Orchestrator, weil der Auditor keine Dateien schreiben darf. Inhalt zusammengefasst, Wertung unverändert.*

**Urteil:** G8 bestanden für den Umfang von TASK-015 (Auflage A-1, Testseite). Kritisch: keine. Hoch: keine.

**Was wirkt**
- **XDG-Umleitung:** Sie wirkt in jedem Test.
- **Wächter:** greift bei `open`, `io.open`, `Path.open`, `read_text` und `os.open`, ebenso bei relativen Pfaden, `..`-Umwegen, `shutil.copy` und `shutil.rmtree`.
- **Netzsperre:** greift bei `connect`, `connect_ex` und `create_connection`, bei asyncio-Verbindungen, bei asyncio-Datagram mit `remote_addr`, bei urllib und bei SSL.

**Mittel**
- **M-1:** Ein Symlink umgeht den Wächter. Die verbotenen Verzeichnisse werden mit `resolve()` aufgelöst, der geprüfte Pfad nur mit `abspath`. → TASK-036
- **M-2:** Nicht abgedeckt sind `sqlite3.connect`, `_io.open`/`io.FileIO`, `os.remove`, `os.listdir`, `os.stat` und `Path.mkdir`. Vorschlag: `sys.addaudithook` nutzen. → TASK-036

**Niedrig**
- **N-1:** `Path.home()` wird bei jeder Prüfung neu ausgewertet. Die echten Pfade sollten beim Import festgehalten werden. → TASK-036
- **N-2:** Nur `.env` und `*.env` werden erkannt. `.env.*`-Varianten außer `.env.example` und Schreibweisen mit Großbuchstaben kommen durch. → TASK-036
- **N-3:** Die Netzsperre lässt DNS über `getaddrinfo`, UDP-`sendto` ohne `connect` und Unterprozesse durch. → TASK-037
- **N-4:** Der Wächter wirkt erst ab dem Funktions-Fixture. `XDG_STATE_HOME` und `XDG_CACHE_HOME` werden nicht umgelenkt. → TASK-036
- **N-5:** Lieferkette der CI: `setup-python` ist nur per Tag angeheftet, `pip install` läuft ohne Lock und ohne Hashes, pip-audit fehlt. Das Risiko ist begrenzt: Der Job hat keine Secrets, nur `contents: read`, und die Werkzeuge sind reine Entwicklungswerkzeuge. → TASK-038
- **N-6:** `ci/local` führt `$JARVIS_PY` bzw. `.venv/bin/python` aus der lokalen Umgebung aus. Kein Befund, nur ein Hinweis.

**Außerhalb der Reichweite eines In-Process-Wächters**
- Das betrifft Unterprozesse, C-Erweiterungen mit eigenem I/O und Werkzeuge von Agenten außerhalb von pytest. Hier schützen die Deny-Regeln des Menschen.
- Lücken in den Deny-Regeln:
  - `Read` auf `.env.*`-Varianten
  - `~/.config/jarvis/**` außer `*.env`
  - Grep/Glob- und Edit/Write-Werkzeuge auf diese Pfade

  Ergänzen kann diese Regeln nur der Mensch.
