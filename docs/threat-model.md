# Bedrohungsmodell – Jarvis (Stufe 1)

> Gate G2 (P3). STRIDE + Domänenmodell (agent-system: Prompt-Injection/Tool-Missbrauch; desktop: lokale IPC/Anzeige). Status: **draft** (R3, 2026-12-16) – Bestätigung R10 ausstehend.

## 1. System und Vertrauensgrenzen

Komponenten und Flüsse: `docs/architecture.md` §3–§4. Vertrauensgrenzen:

| # | Grenze | Was sie überschreitet |
|---|---|---|
| VG-1 | Raum ↔ Mikrofon | jede Stimme, Fernseher, Radio, eigene Ausgabe (Echo) |
| VG-2 | Kern ↔ Anthropic-API (Internet, TLS) | Prompts mit persönlichen Daten hinaus; Modellantworten herein |
| VG-3 | Kern ↔ Anzeige (Unix-Socket) | Zustand, Langfassung, Bedienereignisse |
| VG-4 | Kern ↔ vom User änderbare Dateien | `MEMORY.md`, Profil, Konfiguration (Inhalte fließen in Prompts) |
| VG-5 | Rechner ↔ Netzlaufwerk | Sicherungskopien persönlicher Daten |
| VG-6 | Lieferkette | Python-Pakete, Modelldateien, PipeWire-Konfiguration |

## 2. Assets

| Asset | Sensitivität | Eigentümer | Speicherort |
|---|---|---|---|
| API-Schlüssel (Guthaben 100 USD/Monat) | kritisch | Creator | `.env` (später KeePassXC) |
| Admin-Schlüssel für Kostenabfrage – **erst Stufe 2, in Stufe 1 nicht vorhanden** (K-05) | kritisch (verwaltet die Organisation) | Creator | `.env` (später KeePassXC) |
| Schlüssel/Guthaben des Ausweichzugangs (falls eingerichtet) | hoch | Creator | `.env` |
| Gedächtnis, Profil, Tageszusammenfassungen | hoch | Creator | `~/.jarvis/brain/` (`memory/`, `verlauf/`) |
| Wortlaut des Dialogs (7 Tage) | hoch | Creator (+ Dritte, über die gesprochen wird) | `verlauf/wortlaut` |
| Raumaudio | hoch | alle Anwesenden | Arbeitsspeicher; Debug: Datei |
| Kostenstand/Budget | mittel | Creator | `zustand.sqlite` |
| Verfügbarkeit des Dialogs | mittel | Creator | – |
| Rechenzeit des Laptops (whisper vs. HUD-Animation) | mittel | Creator | – (R-02) |
| Integrität der Systemregeln (Systemprompt) | mittel | Creator | Code/Konfiguration |

## 3. STRIDE je kritischer Komponente

### Komponente: Modell-Gateway / Prompt-Assembly (ARCH-016, ARCH-017) – VG-2, VG-4

| Kategorie | Bedrohung | Risiko | Gegenmaßnahme | SWR / Ticket |
|---|---|---|---|---|
| **S**poofing | Gefälschter API-Endpunkt (DNS/Proxy) | niedrig | TLS mit Zertifikatsprüfung des SDK, fester Endpunkt, keine Proxy-Umgebung übernehmen ohne Konfiguration | S5 |
| **T**ampering | Eingeschleuste Anweisungen in `MEMORY.md`/Profil/Zusammenfassung ändern Verhalten oder Format | mittel | `<daten>`-Blöcke, Markierungen maskiert, Systemregeln vorn, Schema-Prüfung der Antwort, Testsatz | SWR-CORE-021, -002 |
| **R**epudiation | Kosten oder Antwort nicht nachvollziehbar | niedrig | Anfrageprotokoll je Anfrage, Kostenbuchungen | SWR-MEM-007, CORE-015 |
| **I**nformation Disclosure | Schlüssel in Protokoll/Prompt/Fehlermeldung; persönliche Daten an Anbieter | hoch | Schwärzungsfilter, Variable nach dem Laden entfernen, kein Header-Logging; Datenweitergabe an Anthropic bewusst akzeptiert (DEC-003) | SWR-CORE-020 |
| **D**enial of Service | Guthaben leer durch Schleifen (Neuanforderung, Eskalation, Aufräumen, Verdichtung); nach Umschalten unbegrenzte Kosten beim Ausweichzugang | mittel | eine Neuanforderung max., Eskalation max. 1 Stufe je Anfrage, Obergrenze Hintergrundläufe (DEC-002), Stufe 1 ohne Ausweichzugang → Sperre bei 100 % (P-15); Schätzung zählt sofort gegen die Grenze (Anbieterkosten kommen verzögert) | SWR-CORE-015/016 |
| **E**levation of Privilege | Modell fordert nicht erlaubte Aktion an | niedrig (Stufe 1) | `lokale_aktion` nur aus Enum + Allowlist; keine Werkzeuge | A2 |

### Komponente: Audioeingang / Dialogsteuerung (ARCH-010, ARCH-013) – VG-1

| Kategorie | Bedrohung | Risiko | Gegenmaßnahme | SWR / Ticket |
|---|---|---|---|---|
| **S**poofing | Fremde Stimme/Fernseher gibt Befehle oder Fragen | mittel (Stufe 1: nur Kosten, Unterhaltung) | bewusst akzeptiert (E-47); Mute; Stufe 1 ohne Aktionen | SIC-09 |
| **T**ampering | Eigene Ausgabe als Eingabe (Echo) → Selbstgespräch, Kostenschleife | mittel | echo-cancel Pflicht, Kern hört nicht ohne echo-cancel-Quelle, Echo-Test | SWR-VOICE-003, K-02 |
| **R**epudiation | – | – | Wortlaut 7 Tage | – |
| **I**nformation Disclosure | Raumaudio wird gespeichert oder verlässt das Haus | hoch | Audio nur im Speicher, Debug sichtbar angezeigt, lokale Erkennung, Mute → nur Vosk | SWR-VOICE-008, CORE-008 |
| **D**enial of Service | Dauerlärm hält Jarvis in „zuhören/erkennen“, CPU-Last | niedrig | VAD-Mindestdauer, Mute, max. Äußerungslänge (30 s) | – |
| **E**levation of Privilege | – (keine Rechte in Stufe 1) | – | – | – |

### Komponente: IPC-Server / Anzeige (ARCH-025, ARCH-026) – VG-3

| Kategorie | Bedrohung | Risiko | Gegenmaßnahme | SWR / Ticket |
|---|---|---|---|---|
| **S**poofing | Anderer lokaler Prozess/Benutzer verbindet sich als Anzeige | niedrig | Socket in `$XDG_RUNTIME_DIR` 0700/0600, `SO_PEERCRED`-UID-Prüfung; Prozesse desselben Benutzers sind vertrauenswürdig (Restrisiko) | SWR-CORE-022 |
| **T**ampering | Manipulierte Nachrichten an den Kern | niedrig | Schema-Validierung, Anzeige darf nur Bedienereignisse senden | S2 |
| **R**epudiation | – | – | Abweisungen protokolliert | – |
| **I**nformation Disclosure | Mitlesen von Langfassung/Verlauf über den Socket | niedrig | wie Spoofing; kein TCP | SWR-CORE-022 |
| **D**enial of Service | Übergroße/viele Nachrichten, langsame Anzeige blockiert Kern | mittel | 1-MiB-Grenze, begrenzter Sendepuffer, Kern blockiert nie | ARCH-005 |
| **E**levation of Privilege | Modelltext mit HTML/Links lädt lokale Dateien oder öffnet URLs in der Anzeige | mittel | Markdown → bereinigtes HTML in Python (`MarkdownNoHTML`, ohne Bilder/Links), QML nur `Text.RichText`, QML-Netzzugriff gesperrt, QML-Dateien nur aus dem Paket (ARCH-004) | SD-02 (Nachtrag 2026-12-18, Auto-Kritiker AUTO-003, TASK-033: stattdessen Python-Blockmodell mit reinem Klartext, QML nur `Text.PlainText`) |

### Komponente: Persistenz und Sicherung (ARCH-019 … -022) – VG-4, VG-5

| Kategorie | Bedrohung | Risiko | Gegenmaßnahme | SWR / Ticket |
|---|---|---|---|---|
| **S**poofing | – | – | – | – |
| **T**ampering | Gedächtnis durch eingeschleuste Inhalte dauerhaft „vergiftet“ (Aufräumen übernimmt Anweisung ins Gedächtnis) | mittel | Aufräumer-Prompt behandelt Dialog als Daten; Journal mit Quelle; Einträge sichtbar markiert und entfernbar; Testfall PI-12 | P-07 (PO 2026-12-16: Stufe 1 direkt `approved`) |
| **R**epudiation | Herkunft eines Gedächtniseintrags unklar | niedrig | Journal (append-only, Quelle, Status) | Profil §3 |
| **I**nformation Disclosure | Sicherung unverschlüsselt auf dem Netzlaufwerk; andere Benutzer lesen Datenverzeichnis | mittel | Rechte 0700/0600; Verschlüsselung der Sicherung PO-Entscheidung (P-09) | SWR-MEM-005 |
| **D**enial of Service | Datenbank beschädigt → Kosten/Zustand weg | niedrig | WAL, `synchronous=FULL` für Buchungen, nächtliche Sicherung, Index neu aufbaubar | ARCH-006 |
| **E**levation of Privilege | SQL-Injection über Suchtext | niedrig | nur parametrisierte Abfragen; FTS5-Suchausdruck aus Text maskiert | S3 |

## 4. Domänenmodell

### 4.1 agent-system: Prompt-Injection und Werkzeugmissbrauch

| Vektor | Stufe 1 | Maßnahme |
|---|---|---|
| Direkte Injection per Sprache („Ignoriere deine Regeln …“) | Sprecher gilt als Creator → das ist eine Anweisung des Users, kein Angriff; Fernseher/Fremde: Restrisiko (E-47) | Stufe 1 hat keine Aktionen; Antwortformat und Kostenregeln wirken im Kern, nicht im Prompt |
| Indirekte Injection über Dateien (MEMORY.md, Profil, Zusammenfassungen, Verlaufsauszug) | ja | Daten-Kennzeichnung, Maskierung, Schema-Prüfung, Testsatz (14 Fälle) |
| Injection, die das Antwortformat bricht (`</sprechtext>`, gefälschtes `<meta>`) | ja | Maskierung im Prompt, Parser nimmt nur die ersten Abschnitte in fester Reihenfolge, Schema |
| Injection, die Kosten treibt („antworte 10 000 Wörter“, „eskaliere immer zu Opus“) | ja | `max_tokens` je Ebene, Eskalation nur einmal je Anfrage, Eskalationskriterien im Kern konfigurierbar |
| Injection, die Geheimnisse erfragt | Schlüssel ist nie im Prompt | nichts zu erfragen; Schwärzung als zweite Linie |
| Gedächtnisvergiftung über Aufräumen | ja | Journal, Markierung, Testfall |
| Werkzeugmissbrauch | keine Werkzeuge | ab Stufe 2: Rechteprüfung im Kern, fremde Inhalte → Rückfrage (SIC-03/04) |
| Bösartige Werkzeugbeschreibungen (MCP) | – | ab Stufe 2: Prüfung nach konzept §6.1, feste Versionen |

### 4.2 desktop (PySide6 statt Electron/Tauri)

Electron-Vektoren (nodeIntegration, contextIsolation, preload) entfallen. Entsprechungen: Prozess-Trennung Kern/Anzeige, Validierung aller IPC-Nachrichten im vertrauenswürdigen Prozess, Anzeige ohne aktive Inhalte (kein HTML/JS/Links), kein `eval`, Geheimnisse nicht im Code/Repo, keine Verteilung → Signing/Update entfällt bis auf Weiteres.

## 5. Datenschutz

| Daten | Zweck | Speicherort | Aufbewahrung | Löschung | Übermittlung |
|---|---|---|---|---|---|
| Raumaudio | Erkennung | Arbeitsspeicher | Sekunden | sofort nach Erkennung | nie |
| Erkannter Text, Antworten (Wortlaut) | Dialog, Verlauf | lokal | 7 Tage | automatisch | Anthropic (Prompt-Kontext) |
| Tageszusammenfassungen, Gedächtnis, Profil | Langzeitgedächtnis | lokal + Sicherung | dauerhaft | von Hand bzw. auf Zuruf (ab Stufe 4) | Anthropic (Prompt-Kontext), Netzlaufwerk |
| Anfrageprotokoll (ohne Inhalte) | Nachvollziehbarkeit, Kosten | lokal | 7 Tage | automatisch | nie |

Betroffene: Creator und Personen, über die gesprochen wird oder die im Raum sprechen. Nutzung im privaten Haushalt. Die Weitergabe an Anthropic zur Verarbeitung ist durch SYS-REQ-SEC-001 vorgesehen; die Abweichung von Invariante S13 („keine personenbezogenen Daten Dritter an Cloud-Modelle“) ist in DEC-003 entschieden. Aufbewahrungs- und Nutzungsbedingungen des Anbieters für API-Daten prüft der PO (nicht Teil dieses Dokuments).

## 6. Restrisiken

| Risiko | Begründung der Akzeptanz | Entscheidung (DEC) |
|---|---|---|
| Jede Stimme gilt als Creator (Fernseher, Gäste) | Stufe 1 ohne Aktionen; Folge nur Kosten/Unterhaltung; Mute | E-47 (konzept §14) |
| Keine Tageslimits | Monatsbudget mit Sperre als harte Grenze; keine Werkzeuge | DEC-001, DEC-002 |
| Admin-Schlüssel auf dem Laptop (Kostenabfrage) | entfällt in Stufe 1: Dauerbetrieb mit Schätzung; Admin-Schlüssel erst mit dem Abgleich in Stufe 2 | K-05, PO 2026-12-16 |
| Persönliche Daten (auch Dritter) gehen an Anthropic und ab Stufe 1a an freie OpenRouter-Modelle (Gedächtnis-KI; können protokollieren oder trainieren) | Kernfunktion; privater Haushalt; Empfängerbeschränkung widerrufen 2026-12-19 | DEC-003, DEC-005, DEC-006, TASK-109 |
| Sicherung unverschlüsselt auf dem Netzlaufwerk | Ziel `~/NetworkDrives/Projekte/Backup/Jarvis`: zweite interne Platte, kein Cloud-Mount; schützt gegen Ausfall der Systemplatte, nicht gegen Diebstahl/Brand; NTFS ohne wirksame Dateirechte (Einzelnutzer-Laptop) | Ziel PO 2026-12-16; kein Wortlaut in der Sicherung (PO 2026-12-16) |
| Prozesse desselben Benutzers können den Socket nutzen und das Datenverzeichnis lesen | Betriebssystemgrenze ist der Benutzer; Entwicklungsagenten laufen unter demselben Benutzer (process/docs/06 OP-F10) | akzeptiert für Stufe 1 (R10 und PO 2026-12-16) unter Auflage A-1: Deny-Regeln für Agenten auf `.env*` und Datenverzeichnis, Tests nur mit temporären XDG-Pfaden |
| Restecho löst VAD aus → Selbstunterbrechung | wird im Echo-Test gemessen | ARCH-001 Prüfpunkt 1a |

## Ergänzung 2026-12-19 (Stufe 2): Bash-Kommandos
- Nach Entscheidung des PO sind nur `sudo`, `shutdown` und `reboot` kritisch (SIC-25); alle anderen Kommandos laufen selbstständig. Restrisiko: irreversible Wirkung (`rm -rf`, `dd`, `mkfs`, rekursives `chmod`, erzwungenes Pushen, Skripte aus dem Netz ausführen), Datenabfluss über `curl` oder `scp`, Befehle aus Fremdinhalten (Prompt-Injection über Dateien, Mails, Webseiten, Kommandoausgaben). Gegenmaßnahmen: Ausgaben sind Daten (SIC-03), Protokoll jedes Kommandos, Zeitlimit und Ausgabegrenze, Mute und Stopp; Wurzelordner und Sperrliste sind für Bash nicht erzwingbar. Bei Quellen aus Fremdinhalten ist die Bewertung vor Stufe 3 (Mails und Aufträge von außen) zu wiederholen.
