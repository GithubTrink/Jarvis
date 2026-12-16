# ARCH-005 IPC zwischen Kern und Anzeige

- Status: **angenommen** (Empfehlung vom PO am 2026-12-16 angenommen; wird mit Gate G2 nach dem Security-Audit R10 „entschieden“)
- Datum: 2026-12-16
- Ticket: EPIC-002 (P3)
- Grundlage: konzept §10.1 („getrennte Prozesse, lokale Verbindung“); SWR-CORE-022, SWR-UI-001, -002, -007, SWR-CORE-017; Invarianten S2, A6; Profilwert `artifacts.interface_format`

## Kontext
Kern und Anzeige laufen getrennt; Zustandswechsel müssen ≤ 200 ms in der Statusleiste erscheinen; die Verbindung darf nur lokal und nur für den eigenen Benutzer erreichbar sein; jede Seite überlebt den Absturz der anderen.

## Optionen
**A – Unix-Domain-Socket (Stream) mit zeilenweisem JSON (NDJSON)**; Kern = Server (asyncio), Anzeige = Client (`QLocalSocket`, unter Linux ein Unix-Socket).
**B – TCP auf 127.0.0.1** mit JSON oder WebSocket.
**C – D-Bus (Session-Bus).**
**D – Qt Remote Objects / gemeinsame Qt-Bibliothek im Kern.**

## Vergleich

| Kriterium | A | B | C | D |
|---|---|---|---|---|
| Kein offener Netzwerkport | ja | Port lokal, aber für jeden lokalen Prozess/Benutzer erreichbar | ja | je nach Transport |
| Zugriff nur eigener Benutzer | Dateirechte 0600 + Peer-UID-Prüfung | nein (Token nötig) | Session-Bus des Benutzers, aber alle Programme der Sitzung | – |
| Abhängigkeiten | keine (Standardbibliothek + Qt) | keine | `dbus-next` o. Ä. | Qt im Kern |
| Testbarkeit (Fake-Anzeige) | einfach | einfach | mittel | schwer |
| Maschinenlesbares Schema | JSON-Schema | JSON-Schema | Introspektion | – |

## Entscheidungsvorschlag
**A.**
- Pfad: `$XDG_RUNTIME_DIR/jarvis/anzeige.sock`; Verzeichnis `0700`, Socket `0600`, Anlage mit `umask 077`; veralteter Socket beim Start entfernt.
- Kern prüft bei jeder Verbindung die Peer-Anmeldedaten (`SO_PEERCRED`): UID muss die eigene sein, sonst sofort trennen und protokollieren.
- Höchstens **eine** Anzeige-Verbindung; eine neue ersetzt die alte.
- Rahmen: eine JSON-Nachricht je Zeile, UTF-8, maximal 1 MiB je Zeile (größere Nachricht → Verbindung trennen). Pflichtfelder `v` (Protokollversion), `typ`, `id`, `zeit`.
- Beide Richtungen werden gegen `docs/schemas/ipc-nachricht.schema.json` geprüft; ungültige Nachrichten werden verworfen und protokolliert, die Verbindung bleibt (außer bei Rahmenfehlern).
- Nach Verbindungsaufbau sendet die Anzeige `hallo`, der Kern antwortet mit `zustand_voll` (vollständiges Abbild) – danach nur Änderungen. So stellt sich die Anzeige nach jedem Neustart (eigenem oder des Kerns) selbst her.
- Kern blockiert nie auf der Anzeige: Sendepuffer begrenzt (256 Nachrichten), Pegelnachrichten werden bei Rückstau verworfen, Zustandsnachrichten nicht.
- Die Anzeige sendet nur Bedienereignisse (Fenster geschlossen, gescrollt, Maus-„Zurück“) – keine Befehle, die Daten ändern.

## Bedingungen und Folgerungen (unabhängig von der Wahl)
- Schnittstellenartefakt: `docs/schemas/ipc-nachricht.schema.json`, Beschreibung `docs/ipc-api.md`. Python-Typen im Code (z. B. pydantic-Modelle) werden per Test gegen das Schema geprüft (Schema ist führend).
- Vertragstests (Profil `BE.api_contract_tests: true`): jede Nachrichtenart mit gültigem und ungültigem Beispiel.

## Prüfpunkte vor der Freigabe

| # | Prüfpunkt | Stand |
|---|---|---|
| 1 | `ss -ltnup` zeigt keinen Jarvis-Prozess; `ss -lxp` nur den Socket unter `$XDG_RUNTIME_DIR` (Akzeptanz SWR-CORE-022, siehe architecture.md K-04) | offen (Umsetzung) |
| 2 | Latenz Kern-Ereignis → Statusleiste ≤ 200 ms auf xvfb gemessen | offen (Umsetzung) |

## Alternativen, nicht weiterverfolgt
- B: verletzt die Absicht von A6/SWR-CORE-022 (lokaler Port für alle Benutzer erreichbar), bräuchte Authentisierung.
- C: zusätzliche Abhängigkeit, jedes Programm der Sitzung kann mithören bzw. senden.
- D: koppelt Kern an Qt.

## Konsequenzen
- Zu bauen: Server (asyncio), Client (QLocalSocket), Schema-Validierung beider Seiten, Wiederverbindung.
- Spätere weitere Clients (z. B. Handy-App, Stufe 5) bekommen **nicht** diesen Socket, sondern eine eigene, authentisierte Schnittstelle über VPN (SIC-05) – eigene ADR.

## Entscheidung
Tech Lead: ______ · Datum: ______ · Entscheidung: A / B / C / D / weitere Prüfung
