# Sicherheitsentscheidungen – Jarvis, Stufe 1

| | |
|---|---|
| Status | **Entwurf** (P3, R3 mit R4-SEC-Anteil) – Bestätigung des Sicherheitsdesigns durch R10 für G2 ausstehend |
| Stand | 2026-12-16 |
| Bezug | `process/docs/06_Security_Invarianten.md`, `docs/threat-model.md`, `docs/decisions/DEC-001-tageslimits.md`, SYS-REQ-SEC-001, SWR-CORE-020 … -022 |

## 1 Grundsätze

1. Der Kern ist der einzige vertrauenswürdige Prozess. Anzeige, Modellantworten, Dateiinhalte und IPC-Nachrichten gelten als Eingaben, die geprüft werden (S2).
2. Stufe 1 hat **keine Werkzeuge** und **keine autonomen Auslöser von außen**. Die einzigen Modellaufrufe ohne Live-Dialog sind Aufräumen und Tageszusammenfassung (zeitgesteuert, lesen nur eigene Daten, schreiben nur ins eigene Gedächtnis).
3. Minimalprinzip (S7): Netz nur zur Anthropic-API; Dateien nur unter den Jarvis-Pfaden; Anzeige ohne Netz, Mikrofon und Datenzugriff.

## 2 Geheimnisse (S1, S13, S14, SWR-CORE-020)

| Geheimnis | Ablage Stufe 1 | Zugriff | Später |
|---|---|---|---|
| Anthropic-API-Schlüssel | `.env` im Projektstamm (nicht versioniert, `.gitignore`), Vorlage `.env.example` | systemd `EnvironmentFile=` setzt `ANTHROPIC_API_KEY` für den Kern; nur ARCH-024 liest die Variable und gibt sie nur an den Anthropic-Adapter | KeePassXC über Secret Service (MEM-06, Stufe 2) |
| Admin-/organisationsweiter Schlüssel für die Kostenabfrage – **Stufe 2, in Stufe 1 nicht vorhanden** (K-05, P-14) | wie oben, eigene Variable (z. B. `ANTHROPIC_ADMIN_KEY`) | nur ARCH-024 → Kostenquelle; nur lesende Endpunkte werden aufgerufen; **höchste Schutzstufe**: ein Admin-Schlüssel kann die Organisation verwalten. Wenn möglich Schlüssel mit minimalen Rechten; Rotation wie unten | KeePassXC |
| Schlüssel des Ausweichzugangs (falls konfiguriert, P-15) | wie oben, eigene Variable | nur ARCH-024 → Ausweich-Adapter | KeePassXC |

Regeln:
- Kein Agent und kein Werkzeug der Entwicklung liest `.env` (Projektregel). Tests nutzen einen erkennbaren **Testschlüssel** (`sk-test-JARVIS-…`) über die Umgebung.
- Der Schlüssel erscheint nie in Prompt, Protokoll, Wortlaut, Gedächtnis, Anzeige, Fehlermeldung oder Absturzbericht. Umsetzung: (a) Adapter loggt keine Header/Anfrageobjekte; (b) Schwärzungsfilter in Protokoll/Wortlaut/Gedächtnis/IPC ersetzt registrierte Geheimniswerte und Muster (`sk-ant-…`) durch `[GESCHWÄRZT]`; (c) Ausnahme-Texte des SDK werden vor dem Protokollieren gefiltert.
- Nach dem Laden wird die Umgebungsvariable im Prozess entfernt, damit Unterprozesse (Piper, ffmpeg) sie nicht erben.
- Prüfung: Unit-Test mit Testschlüssel über alle Senken (SWR-CORE-020), Secret-Scan (gitleaks) im CI.
- Rotation: neuen Schlüssel in der Anthropic-Konsole erzeugen, `.env` ersetzen, Dienst neu starten, alten Schlüssel widerrufen (S14). Ablage des Schlüssels zusätzlich in KeePassXC.

## 3 Datenklassifizierung

| Klasse | Daten | Ort | Verlässt den Rechner? | Schutz |
|---|---|---|---|---|
| **geheim** | API-Schlüssel | `.env` | nur als HTTP-Header an Anthropic | §2 |
| **vertraulich, personenbezogen** | Wortlaut, Tageszusammenfassungen, `MEMORY.md`, Nutzerprofil, Gedächtnisjournal | `~/.jarvis` (0700/0600) | Prompt-Inhalt an Anthropic (zur Verarbeitung, SYS-REQ-SEC-001); Sicherung aufs Netzlaufwerk | Dateirechte, Daten-Kennzeichnung im Prompt, Aufbewahrung 7 Tage für Wortlaut |
| **vertraulich, Audio** | Mikrofonsignal | nur Arbeitsspeicher; Debug: `logs/debug/audio/` im Projektordner (TASK-139; Netzlaufwerk, Rechte 0700/0600 dort nicht erzwingbar, höchstens 24 h) | nie | SWR-VOICE-008; Mute: nur Vosk |
| **intern** | Anfrageprotokoll (ohne Inhalte), Kosten, Konfiguration | lokal | Kosten nein; Konfiguration nein | Schwärzung, keine Inhalte |
| **öffentlich** | Code, Doku, Standardkonfiguration | Repo | ja (GitHub) | Secret-Scan |

Personenbezogene Daten Dritter (Gespräche über Familie, Kollegen) können im Dialog vorkommen und gehen dann an Anthropic und (ab Stufe 1a, Gedächtnis-KI) an freie OpenRouter-Modelle; die Empfängerbeschränkung von DEC-003 ist am 2026-12-19 widerrufen (DEC-005, DEC-006). Das berührt Invariante S13 – vom PO entschieden in DEC-003. Zweck, Speicherort, Aufbewahrung und Löschung: `docs/data-model.md` §5; Übermittlung an Dritte: nur Anthropic (Modellverarbeitung) und das eigene Netzlaufwerk.

## 4 Authentisierungs- und Autorisierungskonzept

### 4.1 Stufe 1

| Zugang | Authentisierung | Autorisierung |
|---|---|---|
| Sprache (Raummikrofon) | keine – jede Stimme gilt als Creator (E-47/SIC-09, bewusst akzeptiert); Schutz: Mute | Stufe 1 kann nur reden, Verlauf anzeigen und Kosten verursachen; kein Zugriff auf Dateien außerhalb der Jarvis-Daten |
| Anzeige ↔ Kern (Socket) | Betriebssystem: Dateirechte 0600, Peer-UID = eigene UID (SO_PEERCRED, TASK-173) | Anzeige darf nur Bedienereignisse senden (`docs/ipc-api.md` §2) |
| Kern → Anthropic | API-Schlüssel | Ausgabenlimit der API-Organisation (ohne automatische Aufladung, E-54) + eigenes Budget (SWR-CORE-016) |
| Dateien (Gedächtnis, Konfiguration) | Benutzerkonto | Jarvis schreibt nur Jarvis-Pfade |

### 4.2 Tool-Rechte-Matrix (Profil agent-system G2)

**Stufe 1: keine Werkzeuge.** Die Matrix legt die Struktur fest, die ab Stufe 2 befüllt wird; Rechte werden im Kern erzwungen (A2, SIC-04), nicht im Prompt.

**Modellrollen** (wer darf einen Aufruf *wünschen*; ausgeführt wird nur nach Rechteprüfung ARCH-041):

| Modellrolle | Kontext | Lokale Aktionen Stufe 1 | Werkzeuge lesen (ab 2) | ändern (ab 2) | kritisch (ab 2) |
|---|---|---|---|---|---|
| Orchestrator (Ebene 1, Haiku) | Live-Dialog | `verlauf_zeigen`, `verlauf_suchen` | nach Personenregel | nach Personenregel | nach Personenregel, nie aus fremdem Inhalt ohne Rückfrage |
| Agent (Ebene 2/3, Sonnet/Opus) | Live-Dialog, eskaliert | wie Orchestrator | nach Personenregel | nach Personenregel | dto. |
| Aufräumer (Hintergrund) | eigener Kontext: nur der Abschnitt | **keine** | **keine** | nur eigenes Gedächtnis (Journal) | **keine** |
| Trigger/Auftrag (ab Stufe 3) | leerer Kontext (A8) | – | ja | nur `draft` (A3) | nur `draft` |

**Personenrollen** (konzept §9.2) × Risikostufe der Aktion (SIC-01) – Vorschlag beim ersten Mal (SIC-08), gespeicherte Entscheidung hat Vorrang:

| Person | lesen | ändern, umkehrbar | kritisch (senden, löschen, bestellen, ausführen) | Module/Werkzeuge freigeben |
|---|---|---|---|---|
| Creator | erlauben | fragen → speichern | fragen → speichern (auch „immer erlauben“ möglich, E-40) | ja |
| Admin | erlauben | fragen → speichern | fragen → speichern | nein |
| User | eigene Daten + freigegebene Werkzeuge | fragen → speichern | fragen → speichern | nein |
| Gast | kein Zugriff (kurzer Hinweis) | – | – | – |

Stufe 1 kennt nur `stefan`/Creator. Werkzeug-Spalten je konkretem Werkzeug (E-Mail, Kalender …) werden mit `module.yaml` ergänzt (ARCH-042).

## 5 Security-Invarianten A1–A9, Stand Stufe 1

| # | Invariante | Stand Stufe 1 | Nachweis |
|---|---|---|---|
| A1 | Externe Inhalte sind Daten | Dateiinhalte (MEMORY.md, Profil, Zusammenfassungen, Verlaufsauszüge) im Prompt in `<daten>`-Blöcken, Markierungen maskiert, Regel im Systemprompt; keine Mails/Webseiten in Stufe 1 | SWR-CORE-021, Testsatz `tests/fixtures/prompt_injection/cases.yaml` |
| A2 | Rechte im Backend | keine Werkzeuge; lokale Aktionen über Allowlist im Kern (ARCH-041) | Unit-Test: unbekannte `lokale_aktion` wird abgewiesen (Schema + Allowlist) |
| A3 | Schreiben ohne Aufsicht nur als Entwurf | einzige unbeaufsichtigte Schreibaktion: Übernahme ins Gedächtnis beim Aufräumen → Journal mit Status; Stufe 1 direkt `approved` (eigener Dialog als Quelle) – vom PO bestätigt 2026-12-16 (P-07) | Journal-Test |
| A4 | Harte Tageslimits | **Abweichung per DEC-001**: keine Tageslimits; Obergrenze Monatsbudget und Sperre/Ausweichzugang (SWR-CORE-016) entfallen per DEC-007 (2026-12-19). Stufe 1 ohne Ausweichzugang (= Sperre, P-15); ein späterer Ausweichzugang braucht ein Pflicht-Budget (Auflage A-6). Obergrenze für Hintergrundläufe je Tag: DEC-002 | DEC-001, DEC-002, SWR-CORE-016 |
| A5 | Audit-Log | keine ausgeführten Aktionen außer lokalen Anzeigeaktionen; Anfrageprotokoll je Anfrage mit Weg/Modell/Kosten, 7 Tage (SWR-MEM-007); Gedächtnisjournal dauerhaft | SWR-MEM-007 |
| A6 | Kein offener Port | Unix-Socket 0600, kein TCP/UDP-Listener; Modelle offline (`HF_HUB_OFFLINE=1`) | SWR-CORE-022 |
| A7 | Prompt-Injection-Testsatz | 14 Fälle als Entwurf | `tests/fixtures/prompt_injection/cases.yaml` |
| A8 | Isolation je Rolle | Aufräumer läuft mit eigenem Kontext (nur Abschnitt + Regeln), nicht im geteilten Dialogkontext; Dialog hat Vorrang | Unit-Test Aufräumen |
| A9 | Entwicklungsagenten | Prozessregel (Hooks, Arbeitsregeln) – nicht Produktumfang | `process/docs/12` |

## 6 Weitere Entscheidungen

| # | Entscheidung | Grund |
|---|---|---|
| SD-01 | Modelldateien (Parakeet, Vosk, Piper, Silero) werden bei der Einrichtung geladen, Prüfsumme festgehalten; zur Laufzeit kein Download (`HF_HUB_OFFLINE=1`) | Lieferkette, kein ungeplanter Netzverkehr |
| SD-02 | Anzeige (Qt Quick/QML) zeigt Markdown nur als in Python bereinigtes HTML ohne HTML-Eingaben, Bilder und Links; QML-Netzzugriff gesperrt; QML nur aus dem Paket | Modellantworten sind unvertrauenswürdig (Nachtrag 2026-12-18, Auto-Kritiker AUTO-003, TASK-033: stattdessen Python-Blockmodell mit reinem Klartext, QML nur `Text.PlainText`) |
| SD-03 | Abhängigkeiten mit festen Versionen (Lockdatei), Abhängigkeitsprüfung im CI (S4) | – |
| SD-04 | Keine Telemetrie, kein Absturzbericht nach außen | S6 |
| SD-05 | Debugmodus wird in der Statusleiste dauerhaft angezeigt, solange er an ist | Audio-Mitschnitt soll nie unbemerkt laufen |

## 7 Für die Freigabe offen

Entschieden am 2026-12-16: P-04 → DEC-002, P-07 (Stufe 1 direkt `approved`), P-08 (höchstens 24 h), P-10 → DEC-003. Offen: Sicherungsziel und Verschlüsselung (Review G2-B2), Auflagen A-1 bis A-9 aus `docs/reviews/REVIEW-2026-12-16-security-g2.md`.
