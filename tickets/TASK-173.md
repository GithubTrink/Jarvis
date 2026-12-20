---
id: TASK-173
type: TASK
title: "Unix-Socket des IPC: Peer-Prüfung (SO_PEERCRED) und `ss`-Nachweis (SWR-CORE-022)"
level: B
parent: STORY-013
depends_on: []
sprint: null
release: "0.1.0"
status: review
owner: R4-BE
change:
  reason: improvement
  trigger: "Abnahmeübersicht 2026-12-20"
  summary: "docs/reviews/ABNAHME-STUFE-1-2026-12-20.md"
history:
  - { ts: 2026-12-20T20:30:00Z, by: R4, event: created, to: ready, note: "aus docs/reviews/ABNAHME-STUFE-1-2026-12-20.md; PO-Delegation 2026-12-20 (Zeit geschätzt)" }
  - { ts: 2026-12-20T21:00:00Z, by: R4-BE, event: status, from: ready, to: in-arbeit, note: "Test zuerst" }
  - { ts: 2026-12-20T21:30:00Z, by: R4-BE, event: status, from: in-arbeit, to: review, note: "Peer-Prüfung und Betriebsprüfung umgesetzt; M6 und Prüfungen offen" }
---

## Beschreibung
- **Ziel:** Unix-Socket des IPC: Peer-Prüfung (SO_PEERCRED) und `ss`-Nachweis (SWR-CORE-022)
- **Quelle:** docs/reviews/ABNAHME-STUFE-1-2026-12-20.md
- **Abgrenzung:** nur die genannten Lücken; keine neue Funktion.

## Akzeptanzkriterien
- [x] Der IPC-Server weist Verbindungen fremder Benutzer per Peer-Prüfung ab (Test), zusätzlich zu den Dateirechten 0600
- [x] Skript oder Test für die Betriebsprüfung `ss -ltnup` und `ss -lx` mit Auswertung (kein lauschender TCP/UDP-Port, Socket 0600 unter $XDG_RUNTIME_DIR)
- [ ] `ci/local` grün; Kritiker (und bei Sicherheitsbezug Security-Auditor) geben frei

## Notizen & Entscheidungen
- 2026-12-20: angelegt; PO-Delegation 2026-12-20: Freigabe zur Umsetzung.
Entscheidung: Peer-Prüfung umsetzen (billig, schließt die Lücke), statt nur Dateirechte gelten zu lassen. Verwandt: TASK-054.

## Umsetzung und Nachweis
- Test zuerst: neue Tests in `tests/test_ipc.py` (fremde UID abgewiesen und bestehende Anzeige bleibt; unbekannte UID abgewiesen; eigene UID mit echtem `SO_PEERCRED` angenommen; `peer_uid` mit socketpair/TCP) gegen den alten Server rot (3 failed: `peer`-Parameter und `peer_uid` fehlten; ImportError/TypeError).
- Umsetzung `src/jarvis/ipc/server.py`: `peer_uid(sock)` liest `SO_PEERCRED` (negative UID oder Fehler: `None`); `AnzeigeServer(peer=…, erlaubte_uid=os.getuid())` weist in `_bediene` vor jeder Zustandsänderung ab (`transport.abort()`, Warnung mit UID, keine Nachricht, bestehende Verbindung bleibt). Fail-closed bei unbekannter UID. Dateirechte 0700/0600 bleiben unverändert.
- Betriebsprüfung: `src/jarvis/ipc/betriebspruefung.py` (`python -m jarvis.ipc.betriebspruefung [--pid N]`, nur lesend: `ss -ltnup`, `ss -lx`, `stat`; Exit 0/1/2) mit `tests/test_ipc_betriebspruefung.py` (10 Tests, Fake-Ausgabe, kein echtes `ss`): kein lauschender TCP/UDP-Port des Jarvis-Prozesses, Socket lauscht genau einmal, Socket 0600, Verzeichnis 0700, Besitzer = eigene UID.
- Ergebnis: `tests/test_ipc.py` + `tests/test_ipc_betriebspruefung.py` + `tests/test_anzeige_ipc_client.py` + `tests/test_app.py` grün; `ruff check` für die geänderten Dateien grün.
- Offen: Messlauf M6 (laufender Jarvis, Skript auf dem Zielrechner ausführen, Ausgabe ins Ticket); `ci/local`/Kritiker/Security-Auditor stehen aus. TASK-054 (letztes Kriterium) kann nach M6 darauf verweisen.

## Korrekturrunde 1 (Security und Kritiker, 2026-12-20)
Status bleibt `review`. Beleg „Test zuerst“: Neue Tests in `tests/test_ipc_betriebspruefung.py` vor der Änderung (ohne `ermittle_pids`/„PID unbekannt“ rot).
- **SEC-F-81 / F-04:** Ohne `--pid` ermittelt die Prüfung die PIDs rein lesend aus `/proc/*/cmdline` (`-m jarvis` bzw. `-m jarvis.…`, nur eigene UID, die Prüfung selbst ausgenommen; Test mit Fake-/proc-Baum). Der Prozessname „jarvis“ zählt nicht mehr (`ss` zeigt `python3`). Ist keine PID zu finden, ist das Ergebnis „PID unbekannt“ (Exit 1) statt „OK“. Der alte Test `…zaehlt_der_prozessname_jarvis` prüfte eine Ausgabe, die es so nicht gibt, und ist durch `test_ohne_pid_ist_das_ergebnis_unbestimmt_und_nie_ok` ersetzt.
