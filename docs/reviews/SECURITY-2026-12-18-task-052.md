# Security-Audit G8 – TASK-052 (Testwächter vervollständigen)

Datum: 2026-12-18 · Auditor: msdp:security-auditor · Prüfgegenstand: Commit 4d70752 (Diff 38b632b..4d70752), `tests/leitplanken.py`, `tests/test_leitplanken_vervollstaendigen.py`. Bericht vom Auditor als Text geliefert, hier abgelegt von der Hauptsession.

## Vorgehen
- Diff gelesen, Ticket gegengelesen; über 50 Umgehungsversuche mit Python 3.12.3 (`ECHTE_PFADE` auf ein gefälschtes Verzeichnis im Scratchpad umgebogen, gefälschte Resolver hinter der Sperre).
- Wächtertests (`-k leitplank`): 102 bestanden.
- Echte Daten und `.env` nicht angefasst. Ausrutscher: Die Probe `_socket.getaddrinfo("example.invalid")` löste eine echte DNS-Anfrage für eine reservierte, nicht existierende Domain aus; keine Daten übertragen.

## Was hält
`..`, doppelte Schrägstriche, relatives `open`, Symlink auf Verzeichnis (`open`/`rename`), `os.replace`, `shutil.copy`/`move`, `os.open` mit `O_TRUNC`, `os.truncate`, `os.lchown`; SQLite: `file:///`, `file://localhost`, `..` und Symlink in der URI, `%2F`, Teil-/Vollkodierung, `Path`, `bytes`, relative URI; Netz: `getaddrinfo(host=)`, `create_connection`, `gethostbyaddr`/`getnameinfo` auf fremde Adressen, `getfqdn()`, asyncio `loop.getaddrinfo`/`open_connection`, UDP `sendto`.

## Befunde
Kritisch: keine. Hoch: keine.

- **M-1 (mittel):** Relative Pfade umgehen die Prüfung bei `chmod`, `chown`, `utime`, `symlink`, `link`, `rename`, `remove`, `rmdir`, `mkdir`. Python meldet ohne `dir_fd` den Wert `-1` im Audit-Ereignis; `_pruefe_mit_fd` (`tests/leitplanken.py:143`) wertet das als echten Deskriptor. TASK-052 überträgt den Fehler auf die neuen Ereignisse; bei `rename`/`remove`/`rmdir`/`mkdir` besteht er seit TASK-036. Lösung: nur `isinstance(dir_fd, int) and dir_fd >= 0` als Deskriptor werten; Test mit `monkeypatch.chdir` auf gefälschtes Elternverzeichnis und relativem Pfad.
- **M-2 (mittel):** `shutil.rmtree` auf ein Elternverzeichnis löscht echte Daten (Kinder werden über `dir_fd` und reine Namen gelöscht, nicht mitgeprüft). Lösung: auch sperren, wenn ein echter Pfad unterhalb des Ziels liegt (`echt.is_relative_to(pfad)`).
- **N-1 (niedrig):** Offener Deskriptor auf das Elternverzeichnis plus relativer Name umgeht die Prüfung (`open` liefert `dir_fd` nicht im Ereignis). Als Grenze im Docstring nennen.
- **N-2 (niedrig):** `os.mkfifo`/`os.mknod` lösen in 3.12 kein Audit-Ereignis aus; `os.setxattr`/`removexattr` werden nicht ausgewertet. Auswerten bzw. als Grenze dokumentieren.
- **N-3 (niedrig):** IP mit angehängtem `%Zone` schlüpft durch (`_lokaler_name` Z. 271, `_loopback_oder_localhost` Z. 290 schneiden ab `%` ab). Zone nur bei IPv6 zulassen, über `ipaddress.ip_address`.
- **N-4 (niedrig, bekannte Grenze):** `_socket.*`, früh gebundene Imports (`from socket import getaddrinfo`), Unterprozesse umgehen die Netzsperre. Empfehlung: zusätzlich Audit-Ereignisse `socket.getaddrinfo`, `gethostbyname`, `gethostbyaddr`, `getnameinfo`, `connect`, `sendto` auswerten.

## Abweichung `os.symlink` (nur Ziel geprüft)
Vertretbar: ein Verweis auf echte Daten ist für sich harmlos, jeder Zugriff darüber wird per `realpath` gesperrt (Probe bestätigt). Offen nur zusammen mit M-1 und bei Unterprozessen; als Entscheidung im Ticket festhalten.

## Akzeptanzkriterien
Alle drei durch Tests belegt. Keine Geheimnisse, keine neuen Abhängigkeiten.

## Urteil
G8: bestanden – mit Auflage: M-1 und M-2 widersprechen dem Ticketziel „keine schreibende Operation auf echte Daten“; empfohlen noch in TASK-052 zu beheben, spätestens als eigenes Ticket vor TASK-029/-030/-031. N-1..N-4 als Folgeticket oder Docstring-Grenze.
