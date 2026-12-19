# Architektur – Jarvis, Ausbaustufe 1 und 1a

| | |
|---|---|
| Status | **Entwurf** (P3, R3) – wartet auf G2 (Freigabe Mensch bzw. Auto-Kritiker, Bestätigung Sicherheitsdesign durch R10) |
| Stand | 2026-12-16 |
| Grundlage | `requirements/system.yaml`, `requirements/software.yaml` (Baseline Stufe 1, 46 SWR, **G1 freigegeben 2026-12-16**, Status approved) · **G2 freigegeben 2026-12-16**, `docs/discovery/konzept.md`, `docs/adr/ARCH-001-spracherkennung.md` |
| Zugehörig | ADRs `docs/adr/ARCH-001` … `ARCH-010`, `docs/ipc-api.md`, `docs/schemas/`, `docs/threat-model.md`, `docs/security-decisions.md`, `docs/data-model.md`, `docs/model-setup.md`, `docs/third-party.md`, `tests/fixtures/prompt_injection/cases.yaml` |

> **Stufe 1a (PO 2026-12-19, DEC-005/DEC-006, ARCH-011 Entwurf, `docs/discovery/stufe-1a-konzept.md`):** Dateiausgabe (ARCH-051), Gedächtnis-KI als eigener Prozess mit freien OpenRouter-Modellen (ARCH-052/053), Gedächtnis-Schreiber (ARCH-054), Tag-Register (ARCH-055), Themenabruf (ARCH-056), Themenbaum als Obsidian-Vault `~/.jarvis/brain/` (mit `memory/` und `verlauf/`). G2 für 1a steht aus. Stufe 2 erhält zusätzlich Datei-Aktionen unter `/home/stefantrinkert/` mit Sperrliste und Bash-Kommandos (SIC-24/-25, ARB-08/-09).

> Hinweis: Neu mit G1 sind SWR-UI-008 (Scrollen per Sprache) und SWR-UI-009 (Meldungsbanner), in die Zuordnungstabelle §6 eingetragen; SWR-CORE-015 ist reiner Schätzbetrieb.

## 1 Leitlinien

1. **Kleiner Kern, Adapter außen.** Alles, was eine Fremdbibliothek oder einen Dienst kapselt (Mikrofon, Whisper, Vosk, Piper, Claude, Dateisystem-Uhr), liegt hinter einer eigenen Schnittstelle (Port) mit Fake-Implementierung für Tests (Dependency Inversion).
2. **Steuerung ist eigener Code** (Profil agent-system §3): Dialogzustand, Modellwahl, Kosten, Gedächtnis, Rechte liegen im Kern – unabhängig vom Modell-SDK (ARCH-002).
3. **Zustandsautomat statt `if`-Kaskade** für Dialog und Antwortmodus (§4).
4. **Zwei Prozesse**: Kern (Audio, Dialog, Modelle, Daten) und Anzeige (nur Darstellung). Verbindung nur lokal über Unix-Domain-Socket (ARCH-005). Fällt die Anzeige aus, läuft der Dialog.
5. **Testbar ohne Außenwelt**: Fake-Modell, aufgezeichnete Audiodateien, simulierte Uhr, virtueller Desktop (xvfb).
6. **Billig zuerst**: Befehl (lokal) vor Haiku vor Sonnet/Opus.
7. **Zwei Spuren** (ARCH-010, DEC-004, PO 2026-12-18): Die schnelle Spur (Kern, Haiku, Messages-API) bleibt für Dialog, Gedächtnis und Anzeige. Alles mit Werkzeugen läuft in einer **Arbeitsspur** (Agent SDK als eigener Hintergrundprozess, eigene Konfiguration); Rechteprüfung und Fragen per Stimme/Klick bleiben im Kern als Rückruf. Die Übergabestelle ist der Port `Arbeitsspur` (ARCH-050).
8. **Gedächtnis-KI getrennt** (Stufe 1a, ARCH-011, DEC-006): Ordnen von Verlauf und Gedächtnis übernimmt ein eigener Hintergrundprozess, gekoppelt nur über Dateien, mit freien Modellen (nur Hintergrund) und eigenem Schlüssel; der Dialog wartet nie darauf, der Kern behält das bisherige Verfahren als Rückfall. Änderungen am Gedächtnis laufen nur über den prüfenden Schreiber mit Journal und Rücknahme.

## 2 Kontext und Zielumgebung

| Punkt | Festlegung |
|---|---|
| Rechner | Laptop i7-8565U (4 Kerne/8 Threads, AVX2), 31 GB RAM, keine GPU |
| System (geprüft 2026-12-16) | Zorin OS (GNOME) mit **X11**-Sitzung, Python 3.12.3, SQLite 3.45.1 (FTS5 vorhanden), PipeWire 1.0.5, systemd 255, drei Monitore (HDMI-1, DVI-I-1-1, DVI-I-2-2) |
| Audio | Raummikrofon → PipeWire `module-echo-cancel` (WebRTC) → Jarvis; Ausgabe über Monitorlautsprecher als Referenz der Echo-Unterdrückung (ARCH-001) |
| Zielplattform | nur dieser Rechner (Linux x86_64). Keine Verteilung, kein Installer, kein Auto-Update in Stufe 1 (Desktop-Profil G9-Punkte Signing/Updater entfallen bis auf Weiteres; siehe §9) |
| Externe Dienste | Anthropic-API über HTTPS (Modell-Gateway, Dialog). **Ab Stufe 1a zusätzlich OpenRouter** (freie Modelle, nur Gedächtnis-Prozess, nur Hintergrund; DEC-005/DEC-006, eigener Schlüssel). Keine weiteren Netzverbindungen zur Laufzeit; Modelldateien liegen lokal (Hugging-Face-Zugriff zur Laufzeit gesperrt, ARCH-006/threat-model) |

## 3 Komponenten

Kennungen: **ARCH-001 … ARCH-009 sind ADRs**, **ARCH-010 … ARCH-039 Komponenten der Stufe 1**, **ARCH-040 … ARCH-049 reservierte Erweiterungspunkte** (Stufe 2+, nicht gebaut). Domäne nach `engineering.roles` des Profils (UX, FE, BE, INT, SEC); ALG/DATA sind im Profil nicht aktiv – Prompt-Logik und Datenhaltung liegen deshalb bei BE (siehe Offene Punkte P-12).

| ID | Komponente | Paket (Vorschlag) | Domäne | Aufgabe | Budget (Zeit / Speicher) |
|---|---|---|---|---|---|
| ARCH-010 | Audioeingang | `jarvis.voice.audio_in` | BE | liest die echo-bereinigte PipeWire-Quelle (16 kHz mono, 32-ms-Blöcke), Silero-VAD, schneidet Äußerungen aus, meldet „Sprachbeginn“/„Sprachende“; im Debugmodus Mitschnitt | VAD je Block < 5 ms; Sprachbeginn-Meldung ≤ 100 ms nach Sprachbeginn; Sprachende-Nachlauf (Hangover) konfigurierbar, Start 400 ms / ≤ 50 MB |
| ARCH-011 | Spracherkennung | `jarvis.voice.stt` | INT | Port `Erkenner.erkenne(audio) → Text`; Adapter Parakeet TDT 0.6B v3 int8 mit Vorab-Erkennung an Sprechpausen und Steuerwort-Abgleich (ARCH-001, Nachtrag 2026-12-17); Adapter Vosk klein mit fester Wortliste nur im Mute | Parakeet ≤ 0,8 s nach Sprechende (gemessen 0,47–0,50 s Median) / ≤ 1,5 GB; Vosk ≤ 0,1 s / ≤ 300 MB |
| ARCH-012 | Sprachausgabe | `jarvis.voice.tts` | INT | Port `Sprecher`; Adapter Piper `de_DE-thorsten-medium`; satzweise Synthese, Wiedergabe mit kleinem Puffer, Lautstärke, Pegelwerte für die Anzeige, sofortiges Abbrechen | erster Satz synthetisiert ≤ 0,3 s (zu messen); Abbruch ≤ 0,1 s; Ausgabepuffer ≤ 100 ms / ≤ 150 MB |
| ARCH-050 | Arbeitsspur (ab Stufe 2) | `jarvis.arbeit` (`port.py`, `agent_sdk_adapter.py`, `fake.py`) | INT (mit SEC) | Port `Arbeitsspur`: Auftrag hinein (Text, Kontext, Rechteprofil); Fortschritt, Rechte-Rückfrage, Ergebnis, Fehler heraus; Abbruch per „Stopp“. Adapter startet die Claude-Code-Laufzeit als Unterprozess mit eigener Konfiguration (nichts aus `~/.claude`), Version festgenagelt; Serverliste und Rechte-Regeln erzeugt der Modul-Loader. Fake für Tests. Anbieter-SDK `claude-agent-sdk` nur im Adapter | Antwort der schnellen Spur auf „Ich kümmere mich darum“ < 2 s; Arbeitszeit annehmbar, weil angesagt und angezeigt (SPIKE-104 misst) |
| ARCH-051 | Dateiausgabe (Stufe 1a) | `jarvis.core.ausgabe` | BE (mit SEC) | lokale Aktion `datei_schreiben` im Kern: Name bilden, Grenzen prüfen, nur neue Dateien, atomar schreiben, Journal; PDF über kurzlebigen Hilfsprozess; Ausgabeordner `NetworkDrives/Data/JarvisOut` (SIC-13–15) | Markdown < 50 ms; PDF ≤ 5 s außerhalb des Dialogpfads |
| ARCH-052 | Gedächtnis-Arbeiter (Stufe 1a) | `jarvis.gk` (`python -m jarvis.gk`) | BE | eigener Prozess; nimmt Aufträge aus dem Auftragsordner, plant mit dem Modell, übergibt Operationen an den Schreiber; Tagesgrenzen (SIC-21) | ≤ 150 MB; kein Einfluss auf die Antwortzeit |
| ARCH-053 | Freier Modellzugang (Stufe 1a) | `jarvis.model.openai_kompatibel_adapter`, `jarvis.gk.katalog` | INT | zweiter Adapter hinter dem Port: Modellliste, Filter „frei“, Verfügbarkeit, Auswahl nach Rangliste (`gedaechtnis_ki.yaml`), Rückfall, Grenzwerte, Fehlerdeutung | Verbindung 10 s, Antwort 60 s |
| ARCH-054 | Gedächtnis-Schreiber (Stufe 1a) | `jarvis.core.gedaechtnis_schreiber` | BE (mit SEC) | einzige Schreibstelle im Gedächtnisbaum: prüft Operationen, bildet Dateinamen, atomar, Journal, Vorzustand, Rücknahme (SIC-19, SIC-22) | je Operation < 50 ms |
| ARCH-055 | Tag-Register (Stufe 1a) | `jarvis.core.tags` | BE | Normalform, Synonyme, Hierarchie, Zähler; Tag-Vorrat für den Prompt (MEM-13) | Normalisieren < 1 ms |
| ARCH-056 | Themenabruf (Stufe 1a) | `jarvis.core.themen` | BE | wählt zu einer Äußerung passende Themendateien über Tags; Kurzfassung in den veränderlichen Prompt-Teil (MEM-17) | < 20 ms ohne Modell |
| ARCH-013 | Dialogsteuerung | `jarvis.core.dialog` | BE | Zustandsautomat (§4), Antwortmodi, Schrittführung, Zwischenmeldung nach 3 s (nur Anzeige, „Ich denke …“, nicht gesprochen), Unterbrechen, Moduswechsel-Ansage, Pausen-Timer für das Aufräumen | Zustandswechsel < 10 ms |
| ARCH-014 | Befehlserkennung | `jarvis.core.befehle` | BE | erkennt Befehle aus erkanntem Text (Normalisierung, Befehlsliste aus Konfiguration, Varianten), ohne Modell | < 10 ms je Text |
| ARCH-015 | Orchestrator | `jarvis.core.orchestrator` | BE | ordnet jede Eingabe Befehl oder Modell zu; Modellwahl Haiku → Sonnet/Opus nach konfigurierbaren Kriterien und Unsicherheitsmarke; prüft Antwort gegen Schema (ARCH-003), fordert einmal neu an; Offline-Meldung; bei 100 % Monatsguthaben Umschalten auf den konfigurierten Ausweichzugang mit Ansage, ohne Ausweichzugang Sperre | eigene Logik < 20 ms (ohne Modell) |
| ARCH-016 | Prompt-Assembly | `jarvis.core.prompt` | BE (mit SEC) | baut den Prompt aus Bausteinen mit festem Token-Budget, kennzeichnet Datei- und Verlaufsinhalte als Daten (`<daten>`-Blöcke mit Maskierung), kürzt nach Regel (`docs/model-setup.md` §3) | < 20 ms |
| ARCH-017 | Modell-Gateway | `jarvis.model` (`port.py`, `anthropic_adapter.py`, `fake.py`) | INT | einzige Stelle mit Anbieter-SDKs; Adapter `anthropic` (Haupt), `ausweich` (konfigurierbar, z. B. OpenRouter oder lokal; ARCH-002), `fake`; Streaming, Abbruch, Zeitlimits, Fehlerklassen (offline, Rate-Limit, Auth), Tokenzählung; Kostenabfrage beim Anbieter über eigenen Port `KostenQuelle` | Verbindungsaufbau wiederverwendet; Abbruch ≤ 100 ms |
| ARCH-018 | Kosten und Budget | `jarvis.core.kosten` | BE | Kosten je Anfrage zuerst als gekennzeichnete Schätzung (Tokens × Preistabelle), danach Abgleich mit den vom Anbieter gemeldeten Kosten (ARCH-002 §Kostenerfassung); Summen Tag/Monat je Kategorie (Dialog, Hintergrund, Ausweich), Kennzeichen „bestätigt/geschätzt“, Warnung 80 %, Umschalten/Sperre 100 %, Monatswechsel | < 5 ms je Buchung |
| ARCH-019 | Gedächtnis | `jarvis.mem.gedaechtnis` | BE | Kurzzeitkontext (Dialogbeiträge seit letztem Aufräumen), **Verdichtung** bei Erreichen der Kontextgrenze (ältere Teile zusammenfassen, letzte 4 Beiträge wörtlich), `MEMORY.md`, Nutzerprofil, Aufräumen nach 10 min Pause (Hintergrundauftrag mit eigenem Kontext), Tageszusammenfassung, Gedächtnisjournal (append-only, Status) | Laden der Markdown-Dateien < 50 ms |
| ARCH-020 | Verlauf und Suche | `jarvis.mem.verlauf` | BE | Wortlaut je Tag (JSONL), FTS5-Index über Gedächtnis, Zusammenfassungen und Wortlaut, Zeitraumabfragen („heute“, „gestern“), Aufbewahrung 7 Tage | Suche Median < 0,2 s (SWR-MEM-006), Ziel < 50 ms |
| ARCH-021 | Protokoll | `jarvis.mem.protokoll` | BE (mit SEC) | Anfrageprotokoll je Anfrage (Weg, Modell, Modus, Kosten, Tokens), technische Ereignisse, Schwärzung von Geheimnissen vor dem Schreiben, Aufbewahrung 7 Tage | Schreiben < 5 ms |
| ARCH-022 | Sicherung | `jarvis.ops.sicherung` (eigener Einstieg `jarvis-sicherung`) | BE | nächtliche Kopie von `memory/`, `verlauf/` und `zustand.sqlite` auf das Netzlaufwerk; läuft als eigener Prozess per systemd-Timer (ARCH-007) | Laufzeit < 60 s |
| ARCH-023 | Konfiguration | `jarvis.config` | BE | lädt und prüft YAML-Dateien (ARCH-008) gegen Schemas; liefert typisierte Werte; meldet Fehler | Laden < 100 ms |
| ARCH-024 | Geheimnisquelle | `jarvis.sec.geheimnisse` | SEC | Port `Geheimnisquelle.hole(name)`; Stufe 1: Umgebung (aus `.env` per systemd `EnvironmentFile`); später KeePassXC (MEM-06). Liefert Schlüssel nur an das Modell-Gateway; Registriert Werte für die Schwärzung (ARCH-021) | – |
| ARCH-025 | IPC-Server | `jarvis.ipc` | INT | Unix-Domain-Socket, NDJSON, Schema-Validierung beider Richtungen, Zustandsabbild bei Verbindung, Wiederverbindung (ARCH-005, `docs/ipc-api.md`) | Zustandsmeldung an Anzeige ≤ 50 ms (Teil der 200-ms-Grenze) |
| ARCH-026 | Anzeige-App | `jarvis_anzeige` (eigener Prozess; Python-Schicht + `qml/`) | FE | PySide6 + Qt Quick/QML nach UX-Variante A „Reaktor-HUD“: rahmenlos, Vollbild auf konfiguriertem Monitor; Statusleiste, Reaktor-Ring, Panels (Langfassung, Schritte, Gespräch, Hilfe), Banner, Verlaufsfenster, Debugzeile, Zwischenmeldung, blaues Pulsieren, Modus „Bewegung reduzieren“ (ARCH-004) | Zustandsmeldung sichtbar ≤ 150 ms; CPU Mittel ≤ 10 % eines Kerns (zuhören) / ≤ 20 % (sprechen); ≤ 300 MB |
| ARCH-027 | Anzeige-Gestaltung | `design/tokens.json` | UX | Werte aus der finalen UX-Spezifikation `docs/ux-designs/final/` (Variante A): Farben, Schriftgrößen, Maße (Statusleiste 96 px, Ring-Spalte 330 px), Animationsparameter (Puls ≤ 2,2 Wechsel/s, 450 ms Übergang, Ring-Bildrate), reduzierte Variante, Kontrast WCAG 2.2 AA | – |
| ARCH-028 | Uhr und Zeitgeber | `jarvis.core.uhr` | BE | Port `Uhr` (jetzt, schlafen, Zeitgeber); Echtzeit und simulierte Uhr für Tests; Tageswechsel, Monatswechsel, Aufbewahrungsläufe | – |
| ARCH-029 | Prozessaufsicht | `deploy/systemd/` | BE | systemd-User-Units für Kern und Anzeige (Neustart), Timer für Sicherung, Watchdog (ARCH-007) | Neustart Kern ≤ 10 s bis „hört zu“ |

### Reservierte Erweiterungspunkte (Stufe 2+, **nicht** in Stufe 1 bauen)

| ID | Erweiterungspunkt | Andockstelle in Stufe 1 | Stufe |
|---|---|---|---|
| ARCH-040 | Werkzeug-Registry / MCP-Client | Orchestrator kennt in Stufe 1 nur `lokale_aktion` (§5.3) aus einer fest verdrahteten Liste. Die Liste ist bereits als Registry-Schnittstelle (`Aktionen.liste()`, `Aktionen.fuehre_aus(name, argumente, kontext)`) geschnitten; MCP-Werkzeuge kommen als weitere Implementierung dazu. Werkzeugaufrufe laufen dann **im Kern** (Modell liefert nur den Wunsch), nie im SDK | 2 |
| ARCH-041 | Rechteprüfung | Jede `lokale_aktion` geht schon in Stufe 1 durch `Rechte.pruefe(person, aktion, argumente) → erlauben/fragen/verweigern`; Stufe-1-Implementierung: feste Allowlist (nur lesende Anzeigeaktionen). Stufe 2: Regeln aus `config/rechte/<person>.yaml` (konzept §9.1), Risikostufe aus `module.yaml` | 2 |
| ARCH-042 | Modul-Loader | Konfiguration hat bereits einen Abschnitt `module:` (leer). Stufe 2: liest `modules/*/module.yaml`, startet MCP-Server abgeschottet | 2 |
| ARCH-043 | Auftragseingang / Trigger mit Sperre | Dialogsteuerung hat schon die Vorrangregel „Dialog vor Hintergrund“ (Aufräumen). Stufe 3: Trigger (Mail an `jarvis@…`) laufen mit leerem Kontext (A8), eigenem Budget und Tageslimit (Wiedervorlage DEC-001) | 3 |
| ARCH-044 | Personen und Rollen | Alle Daten tragen schon das Feld `person` (Stufe 1 fest `stefan`, Rolle `creator`) | 6 |
| ARCH-045 | Semantische Suche | `zustand`/`index.sqlite` ist so angelegt, dass eine `sqlite-vec`-Tabelle ergänzt werden kann (ARCH-006) | 4 |
| ARCH-046 | Weitere Anzeigeinhalte (PDF, Bild, STL, Arbeitsansicht) | IPC-Nachricht `fenster_oeffnen` hat ein Feld `art`; Stufe 1 kennt nur `verlauf` und `hilfe`; Wert `svg` wird reserviert (AUS-03, SIC-23) | 2–3 |

## 4 Prozess- und Datenfluss

### 4.1 Prozesse

```mermaid
flowchart LR
    subgraph OS["Linux-Sitzung (X11, PipeWire, systemd --user)"]
        MIC[Raummikrofon] --> AEC[PipeWire<br>module-echo-cancel]
        AEC -->|echo-bereinigte Quelle| KERN
        KERN -->|Wiedergabe| SINK[echo-cancel-Senke] --> LS[Monitorlautsprecher]
        subgraph KERN["Prozess jarvis-kern (Python, asyncio)"]
            direction TB
            AIN[ARCH-010 Audioeingang + VAD] --> STT[ARCH-011 Erkenner]
            STT --> DLG[ARCH-013 Dialogsteuerung]
            DLG --> BEF[ARCH-014 Befehle]
            DLG --> ORC[ARCH-015 Orchestrator]
            ORC --> PRM[ARCH-016 Prompt-Assembly]
            ORC --> GW[ARCH-017 Modell-Gateway]
            ORC --> KOS[ARCH-018 Kosten]
            PRM --> MEM[ARCH-019 Gedächtnis]
            PRM --> VER[ARCH-020 Verlauf]
            DLG --> TTS[ARCH-012 Sprachausgabe]
            DLG --> IPC[ARCH-025 IPC-Server]
            ORC --> LOG[ARCH-021 Protokoll]
        end
        KERN <-->|"Unix-Socket $XDG_RUNTIME_DIR/jarvis/anzeige.sock (0600), NDJSON"| ANZ["Prozess jarvis-anzeige<br>(PySide6) ARCH-026"]
        TIMER[systemd-Timer] --> SIC["Prozess jarvis-sicherung<br>ARCH-022"]
    end
    GW <-->|HTTPS| API[(Anthropic-API)]
    SIC -->|Kopie| NAS[(Netzlaufwerk)]
    KERN --> DATA[(~/.jarvis)]
    SIC --> DATA
```

### 4.2 Ablauf einfache Anfrage (Modus „kurz“)

```mermaid
sequenceDiagram
    participant U as User
    participant A as Audioeingang/VAD
    participant E as Erkenner (whisper)
    participant D as Dialogsteuerung
    participant B as Befehle
    participant O as Orchestrator
    participant P as Prompt-Assembly
    participant G as Modell-Gateway
    participant T as Sprachausgabe
    participant Z as Anzeige
    U->>A: spricht
    A->>D: Sprachbeginn
    D->>Z: zustand=zuhoeren (bleibt)
    A->>E: Äußerung (nach Sprachende + Nachlauf 0,4 s)
    E->>D: Text (~1,2 s)
    D->>B: Befehl?
    B-->>D: nein
    D->>Z: zustand=arbeiten
    D->>O: Anfrage(Text, Modus)
    O->>P: Prompt bauen (Budget)
    O->>G: stream(Haiku)
    Note over D: Zeitgeber 3 s → Anzeige „Ich denke …“ (nicht gesprochen), falls noch kein Satz
    G-->>O: Teilstrom <sprechtext> erster Satz
    O-->>D: Satz 1
    D->>T: sprich(Satz 1)
    D->>Z: zustand=sprechen, pegel…
    G-->>O: Rest + <anzeige> + Metadaten + usage
    O->>O: Schema prüfen, Kosten buchen, Protokoll
    O-->>D: Antwort vollständig
    D->>Z: langfassung, kosten
    T-->>D: Ausgabe fertig
    D->>Z: zustand=zuhoeren
```

### 4.3 Unterbrechen und Stopp

```mermaid
sequenceDiagram
    participant U as User
    participant A as Audioeingang/VAD
    participant D as Dialogsteuerung
    participant T as Sprachausgabe
    participant O as Orchestrator
    participant E as Erkenner
    Note over T: Jarvis spricht
    U->>A: beginnt zu sprechen
    A->>D: Sprachbeginn (≤ 100 ms)
    D->>T: abbrechen (≤ 100 ms, Puffer ≤ 100 ms)
    D->>D: zustand=zuhoeren, Antwort als "unterbrochen" im Kontext
    A->>E: Äußerung
    E->>D: Text
    alt Text ist "Jarvis stopp"
        D->>O: laufende Anfrage abbrechen, Antwort verwerfen
    else neue Frage
        D->>O: Anfrage mit Bezug auf unterbrochene Antwort
    else leerer Text (Husten, Fehlauslösung)
        D->>D: nichts weiter (Ausgabe bleibt gestoppt, Hinweis "Wiederholen" möglich)
    end
```

### 4.4 Datenfluss und Vertrauensgrenzen

```mermaid
flowchart LR
    subgraph Vertrauenswürdig["Kern (vertrauenswürdig)"]
        ORC[Orchestrator] --> PRM[Prompt-Assembly]
        SEC[Geheimnisquelle] -->|nur Schlüssel| GW[Modell-Gateway]
    end
    MEMF[(MEMORY.md, Profil,<br>Zusammenfassungen – vom User änderbar)] -->|als Daten markiert| PRM
    STTT[erkannter Text] -->|User-Eingabe| ORC
    PRM -->|Prompt ohne Geheimnisse| GW
    GW -->|"Grenze: Internet/Anbieter"| API[(Anthropic)]
    API -->|Antwort = unvertrauenswürdig, Schema-Prüfung| ORC
    ORC -->|"Grenze: Prozess"| ANZ[Anzeige: rendert ohne HTML/Links]
```

## 5 Zustandsmodell des Dialogs

### 5.1 Dialogzustand (ARCH-013)

```mermaid
stateDiagram-v2
    [*] --> Startet
    Startet --> Zuhoeren: Modelle geladen, echo-cancel eingeschwungen (≥ 2 s)
    Zuhoeren --> Erkennen: Sprachende (VAD)
    Erkennen --> Zuhoeren: leerer Text
    Erkennen --> Befehl: Befehl erkannt
    Erkennen --> Arbeiten: Frage (an Orchestrator)
    Befehl --> Zuhoeren: ausgeführt (≤ 0,5 s)
    Befehl --> Mute: "Mute"
    Arbeiten --> Arbeiten: 3 s ohne Satz → Anzeige „Ich denke …“
    Arbeiten --> Sprechen: erster Satz Sprechtext
    Arbeiten --> Zuhoeren: Antwort ohne Sprechtext / Fehler gemeldet
    Arbeiten --> Erkennen: Sprachende (neue Äußerung während Arbeit)
    Sprechen --> Zuhoeren: Ausgabe fertig
    Sprechen --> Zuhoeren: Sprachbeginn (VAD) → Ausgabe stoppt
    Mute --> Zuhoeren: "Jarvis weiter" (Vosk)
```

Regeln:
- **Mute**: Audioeingang leitet nur an Vosk (feste Wortliste), whisper und Modell bekommen nichts; laufende Ausgabe und Anfrage werden beim Eintritt abgebrochen. Ausgang nur über „Jarvis weiter“. Debugmodus speichert im Mute **kein** Audio (Vorschlag, P-08).
- **Neue Äußerung während „Arbeiten“**: Die laufende Anfrage wird erst abgebrochen, wenn whisper **nicht leeren** Text liefert (kein Abbruch durch Husten); dann neue Anfrage mit beiden Äußerungen. Kosten der abgebrochenen Anfrage werden mit den bis dahin gemeldeten Tokens gebucht (Abschätzung, P-06).
- **„Jarvis stopp“** bricht Ausgabe und Anfrage ab; die Antwort wird nicht mehr ausgegeben (SWR-CORE-009). Das Wort „Stopp“ allein oder in einem Satz ist **kein** Befehl: die Ausgabe hat die VAD dann schon angehalten, der Text geht wie jede Äußerung an den Orchestrator (siehe P-16).
- **Zwischenmeldung** (SWR-VOICE-007): Nach 3 s in `arbeiten` ohne ersten Satz sendet der Kern `zwischenmeldung{an:true}` an die Anzeige; mit dem ersten Satz bzw. der Antwort `an:false`. Es wird nichts gesprochen.
- **Orthogonale Merker** (keine eigenen Zustände): `offline` (letzter Modellaufruf scheiterte am Netz, SWR-CORE-018), `zugang` ∈ {`haupt`, `ausweich`, `gesperrt`} (SWR-CORE-016), `debug`. `offline` und `gesperrt` führen bei einer Frage zu einer festen, lokal gesprochenen Meldung statt „Arbeiten“. Der Wechsel `haupt → ausweich` wird einmal angesagt („Das Claude-Guthaben für diesen Monat ist aufgebraucht, ich nutze jetzt <Name>.“) und in der Statusleiste angezeigt; am Stichtag zurück auf `haupt`.
- **Verdichtung** (SWR-MEM-001) ist wie das Aufräumen ein Hintergrundauftrag, aber ohne Pause und ohne Übernahme ins Langzeitgedächtnis: Erreicht der Dialog-Baustein die Grenze (Start 80 % seines Budgets), werden alle Beiträge außer den letzten 4 zu einer Zusammenfassung verdichtet; die Zusammenfassung fließt beim nächsten Aufräumen in den Abschnitt ein.
- **Aufräumen** (SWR-MEM-003) ist kein Dialogzustand, sondern ein Hintergrundauftrag nach 10 min ohne Äußerung. Dialog hat Vorrang: kommt währenddessen eine Äußerung, läuft der Dialog mit dem unverkleinerten Kontext weiter; das Ergebnis des Aufräumens wird danach atomar übernommen (Beiträge, die nach dem Start kamen, bleiben erhalten).
- Statusleiste: `zuhoeren` → „hört zu“, `erkennen`/`arbeiten` → „arbeitet: <Thema>“, `sprechen` → „spricht“, `mute` → „Mute – sag ‚Jarvis weiter‘“ (Thema siehe P-03).

### 5.2 Antwortmodus

```mermaid
stateDiagram-v2
    [*] --> Kurz
    Kurz --> Schritte: Modell liefert modus=schritte / Zuruf "Schritt für Schritt"
    Kurz --> Gespraech: Modell liefert modus=gespraech / Zuruf "ausführlicher"
    Gespraech --> Kurz: thema_abgeschlossen / Zuruf "kürzer"
    Schritte --> Kurz: letzter Schritt + "fertig" / "beenden" / Zuruf "kürzer"
    Gespraech --> Schritte: Zuruf "Schritt für Schritt"
    state Schritte {
        [*] --> Schritt_i
        Schritt_i --> Schritt_i: "nochmal" / Zwischenfrage (Modell, bleibt bei i)
        Schritt_i --> Schritt_naechst: "weiter"
        Schritt_i --> Schritt_vorher: "zurück"
        Schritt_i --> Schritt_n: "Schritt n"
    }
```

- Jeder Moduswechsel erzeugt eine **lokal formulierte Ansage** aus der Konfiguration („Ich erkläre es Schritt für Schritt.“) – deterministisch testbar (SWR-CORE-006).
- „kürzer“, „ausführlicher“, „Schritt für Schritt“ sind **Befehle** (lokal) und setzen den Modus für die nächste Antwort; der Modus wird dem Modell als Vorgabe mitgegeben.
- Schritte: Das Modell liefert alle Schritte auf einmal (`schritte[]`), die Dialogsteuerung spricht je Beitrag genau einen und wartet (SWR-CORE-004). Schrittbefehle laufen ohne Modell (SWR-CORE-011).
- „kurz“: Sprechtext > `kurz.max_saetze` (Start 3) wird an der Satzgrenze gekürzt und das Protokoll vermerkt es (SWR-CORE-003). „Gespräch“: Sprechtext > `gespraech.max_sekunden` (30 s, geschätzt über Wörter ÷ Sprechrate) wird an Satzgrenzen in Beiträge geteilt; nach jedem Beitrag kurze Pause zum Einhaken (SWR-CORE-005).

### 5.3 Lokale Aktionen in Stufe 1

> **Stufe 1a:** Hinzu kommen `datei_schreiben{titel,format}` (erste schreibende lokale Aktion, ARCH-051; nur neue Dateien im Ausgabeordner, beim ersten Mal Frage nach SIC-08) und `gedaechtnis_zeigen{thema}` (ARCH-056). Das Antwortformat bekommt `meta.tags` (ARCH-003, MEM-13).

Stufe 1 hat keine Werkzeuge. Für „Was haben wir heute besprochen?“ (SWR-UI-006) und „gestern“ (SWR-MEM-004) darf das Modell eine **lokale Aktion** anfordern (Feld `lokale_aktion` im Antwortformat, ARCH-003): `verlauf_zeigen{zeitraum}` und `verlauf_suchen{zeitraum|suchtext}` – beide nur lesend, ausgeführt im Kern, über die Rechteprüfung ARCH-041 (Allowlist). Einfache Formulierungen erkennt schon die Befehlserkennung (Muster in der Konfiguration), dann ohne Modell.

## 6 Zuordnung SWR → Komponente

Alle 44 SWR aus `requirements/software.yaml`. Erstgenannte Komponente ist verantwortlich.

| SWR | Titel (kurz) | Komponenten | Anmerkung |
|---|---|---|---|
| SWR-VOICE-001 | Zuhören ohne Aktivierungswort | ARCH-010, ARCH-013 | |
| SWR-VOICE-002 | Erkennung Deutsch + Fachbegriffe | ARCH-011 | ARCH-001 |
| SWR-VOICE-003 | Echo-Unterdrückung | ARCH-010, ARCH-029 | echo-cancel per PipeWire-Konfiguration; siehe K-02 |
| SWR-VOICE-004 | Unterbrechen durch Sprechen | ARCH-010, ARCH-013, ARCH-012 | §4.3 |
| SWR-VOICE-005 | Lokale Sprachausgabe | ARCH-012, ARCH-023 | |
| SWR-VOICE-006 | Antwortbeginn < 2 s | ARCH-013, ARCH-017, ARCH-012, ARCH-016 | Latenzbudget §7, Machbarkeitsrisiko R-01 |
| SWR-VOICE-007 | Zwischenmeldung > 3 s (nur Anzeige) | ARCH-013, ARCH-026, ARCH-028 | IPC `zwischenmeldung`; keine Sprachausgabe |
| SWR-VOICE-008 | Audio nicht speichern | ARCH-010, ARCH-023 | nur Debugmodus |
| SWR-CORE-001 | Nachfragen statt raten | ARCH-016, ARCH-015 | Regel im Systemprompt, Feld `rueckfrage` |
| SWR-CORE-002 | Antwort in zwei Teilen | ARCH-015, ARCH-017 | ARCH-003, `docs/schemas/modell-antwort.schema.json` |
| SWR-CORE-003 | Modus „kurz“ | ARCH-013, ARCH-016 | |
| SWR-CORE-004 | Modus „Schritt für Schritt“ | ARCH-013 | |
| SWR-CORE-005 | Modus „Gespräch“ | ARCH-013 | |
| SWR-CORE-006 | Moduswahl und Umschalten | ARCH-013, ARCH-014, ARCH-026 | |
| SWR-CORE-007 | Befehle ohne Modell | ARCH-014, ARCH-013 | |
| SWR-CORE-008 | Mute / „Jarvis weiter“ | ARCH-013, ARCH-011 (Vosk), ARCH-026 | |
| SWR-CORE-009 | Jarvis stopp | ARCH-014, ARCH-013, ARCH-017, ARCH-012 | „Stopp“ allein kein Befehl |
| SWR-CORE-010 | Weitere Befehle, Hilfe | ARCH-014, ARCH-013, ARCH-026 | Wirkung je Befehl `docs/ipc-api.md` §5 |
| SWR-CORE-011 | Schrittbefehle | ARCH-013, ARCH-014, ARCH-026 | |
| SWR-UI-001 | Rahmenlose Anzeige-App | ARCH-026, ARCH-029 | ARCH-004 |
| SWR-UI-002 | Statusleiste | ARCH-026, ARCH-025, ARCH-018 | 200-ms-Kette: Kern ≤ 50 ms + Anzeige ≤ 150 ms |
| SWR-UI-003 | Langfassung aufbereitet | ARCH-026 | |
| SWR-UI-004 | Pulsierender Hintergrund | ARCH-026, ARCH-027, ARCH-012 (Pegel) | |
| SWR-UI-005 | Schrittansicht | ARCH-026 | |
| SWR-UI-006 | Verlaufsfenster | ARCH-020, ARCH-015, ARCH-026 | §5.3 |
| SWR-UI-007 | Debugmodus erkannter Text | ARCH-026, ARCH-013 | |
| SWR-UI-008 | Scrollen per Sprache | ARCH-014, ARCH-026 | Befehl ohne Modellaufruf |
| SWR-UI-009 | Meldungsbanner 60 s | ARCH-026 | |
| SWR-CORE-012 | Absicht erkennen, weiterleiten | ARCH-015, ARCH-014 | |
| SWR-CORE-013 | Gestufte Modellwahl | ARCH-015, ARCH-023 | Kriterien in `modelle.yaml` |
| SWR-CORE-014 | Austauschbarer Modellzugang | ARCH-017 | ARCH-002; statische Importprüfung im CI |
| SWR-CORE-015 | Kosten je Anfrage (Anbieter, sonst Schätzung) | ARCH-018, ARCH-017, ARCH-024 | Kostenabfrage braucht Admin-Zugang, Verzögerung – K-05, P-14 |
| SWR-CORE-016 | **entfallen (DEC-007)** – Warnung, Ausweichzugang bzw. Stopp | ARCH-018, ARCH-015, ARCH-017, ARCH-026 | Ausweichzugang P-15 |
| SWR-MEM-001 | Kurzzeitgedächtnis mit Verdichtung | ARCH-019, ARCH-016 | letzte 4 Beiträge wörtlich, `docs/model-setup.md` §3 |
| SWR-MEM-002 | Langzeitgedächtnis + Profil (Markdown) | ARCH-019, ARCH-016 | ARCH-006 |
| SWR-MEM-003 | Aufräumen nach 10 min | ARCH-019, ARCH-013, ARCH-028 | Hintergrundauftrag, Kosten Kategorie „hintergrund“ |
| SWR-MEM-004 | Tageszusammenfassung, Aufbewahrung | ARCH-019, ARCH-020, ARCH-028 | |
| SWR-MEM-005 | Nächtliche Sicherung | ARCH-022, ARCH-029 | ARCH-007 |
| SWR-MEM-006 | Suchgeschwindigkeit | ARCH-020 | FTS5 |
| SWR-CORE-017 | Neustart nach Absturz | ARCH-029, ARCH-019, ARCH-025 | ARCH-007 |
| SWR-CORE-018 | Offline-Verhalten | ARCH-015, ARCH-017 | |
| SWR-CORE-019 | Konfiguration in Dateien | ARCH-023 | ARCH-008 |
| SWR-MEM-007 | Anfrageprotokoll | ARCH-021, ARCH-018 | |
| SWR-CORE-020 | Schlüssel geschützt | ARCH-024, ARCH-021, ARCH-017 | `docs/security-decisions.md` §2 |
| SWR-CORE-021 | Dateiinhalte als Daten | ARCH-016 | Testsatz `tests/fixtures/prompt_injection/cases.yaml` |
| SWR-CORE-022 | Kein offener Netzwerkport | ARCH-025 | ARCH-005 |

Prüfung: 8 VOICE + 22 CORE + 7 UI + 7 MEM = 44, jede mindestens einmal zugeordnet. Jede Komponente ARCH-010 … ARCH-029 hat genau eine Domäne.

## 7 Machbarkeit der nichtfunktionalen Anforderungen

### 7.1 Latenzbudget Antwortbeginn (SWR-VOICE-006, NFA-01)

| Abschnitt | Budget | Grundlage |
|---|---|---|
| VAD-Nachlauf bis „Sprachende“ | 0,40 s | konfigurierbar; ARCH-001: typisch 0,3–0,7 s |
| whisper-base int8 | 1,20 s | gemessen Median 1,18 s (N=20) |
| Befehlsprüfung, Prompt-Assembly | 0,03 s | Schätzung |
| Modell bis erster vollständiger Satz Sprechtext | **0,25 s** | **nicht gemessen** – Haiku-Zeit bis zum ersten Token liegt erfahrungsgemäß eher darüber |
| Piper erster Satz + Ausgabepuffer | 0,12 s | nicht gemessen |
| **Summe** | **2,00 s** | |

**Stand 2026-12-17 (SPIKE-045, echt gemessen):** Mit Erkennung während der Äußerung, kurzem Einstiegssatz und Parakeet TDT: Erkennung bereit 0,47–0,50 s, erster Satz 0,70 s, Piper 0,17 s – gesamt 1,41–1,45 s Median, P90 1,58 s, 20/20 unter 2 s. R-01 ist damit erledigt; SWR-VOICE-006 vom PO bestätigt. Die Budgettabelle oben ist der Stand vor dem Durchstich.

**Bewertung (Stand G2, 2026-12-16):** Die 2-s-Grenze ist mit whisper-base nur erreichbar, wenn das Modell den ersten Satz in ~0,25 s liefert – das ist unwahrscheinlich. Machbarkeitsrisiko **R-01**, Klärung im Durchstich (ARCH-001 Prüfpunkt 1). Maßnahmen in der Architektur: Streaming mit Sprechtext zuerst (ARCH-003), Ausgabe ab dem ersten Satz, Prompt-Caching des festen Prompt-Anfangs (ARCH-002), kurzer VAD-Nachlauf, Verbindung zum Anbieter warm halten. Reicht das nicht: Erkennung während der Äußerung (ARCH-001 Prüfpunkt 3) oder Anpassung der Anforderung durch den PO (siehe Offene Punkte P-02).

### 7.2 Weitere Budgets

| NFR | Budget / Machbarkeit |
|---|---|
| Befehle ≤ 0,5 s nach Erkennung (SWR-CORE-007) | Befehlsprüfung < 10 ms, Wirkung (Ausgabe stoppen, IPC) < 100 ms – machbar. Gesamtzeit ab Satzende ist VAD-Nachlauf + whisper (~1,6 s); die SWR misst ab Erkennung, NFA-01 („Befehle < 0,5 s“) ist ohne Bezugspunkt – siehe K-01 |
| Unterbrechen ≤ 0,5 s (SWR-VOICE-004) | VAD-Sprachbeginn ≤ 100 ms (3 Blöcke à 32 ms) + Abbruch ≤ 100 ms + Restpuffer ≤ 100 ms ≈ 0,3 s – machbar |
| Statusleiste ≤ 200 ms (SWR-UI-002, -007) | Kern ≤ 50 ms + Socket < 5 ms + Qt-Ereignisschleife ≤ 150 ms – machbar |
| Suche < 0,2 s (SWR-MEM-006) | FTS5 über ~365 Zusammenfassungen + 7 Tage Wortlaut (< 50 MB) – deutlich unter 50 ms zu erwarten; Nachweis per Analyse |
| Neustart ≤ 10 s (SWR-CORE-017) | systemd `RestartSec=1` + Python-Start + whisper/Vosk/Piper laden (~2–3 s, zu messen) + echo-cancel eingeschwungen (Modul bleibt geladen) – machbar |
| CPU | Parakeet belegt 4 Kerne ≈ 0,3–0,6 s je Äußerung (vorher whisper ~1,2 s); VAD < 5 % eines Kerns; Vosk nur im Mute (1 Kern); Piper nur beim Sprechen. Gleichzeitig whisper + Piper (Unterbrechen) ist möglich, verlängert beide – zu messen |
| RAM | Kern ≤ 2,4 GB (Parakeet ≈ 1,5, nicht genau gemessen + Vosk 0,3 + Piper 0,15 + Python/Qt-frei 0,2), Anzeige ≤ 0,3 GB – unkritisch bei 31 GB |
| Grafik/Anzeige-Last (R-02) | HUD mit Dauer-Animation (Ring, Puls, Leuchten) rendert über Qt Quick/OpenGL auf der Intel UHD 620 (integriert, keine eigene GPU); laufende Animation bedeutet laufendes Rendern, das CPU und Speicherbandbreite mit whisper teilt; Ausgabe auf DisplayLink-Monitore (DVI-I-*) kostet zusätzlich CPU. **Nicht gemessen** – Machbarkeitsrisiko R-02, Prüfpunkt ARCH-004 #3. Gegenmaßnahmen: Animation nur im passenden Zustand, Bildrate begrenzt (Start 30/s), statische Ebenen zwischengespeichert, „Bewegung reduzieren“ als Rückfall-Standard |

## 8 Sicherheit (Überblick)

Details: `docs/threat-model.md`, `docs/security-decisions.md`. Kurz:
- Schlüssel nur im Modell-Gateway, nie in Prompt, Protokoll, Anzeige, Gedächtnis; Schwärzung bekannter Geheimnisse vor jedem Schreiben (SWR-CORE-020).
- Datei- und Verlaufsinhalte im Prompt als Daten markiert, Systemregeln vorn und unveränderlich; Prompt-Injection-Testsatz (SWR-CORE-021).
- Modellantworten sind unvertrauenswürdig: Schema-Prüfung, Anzeige ohne HTML, ohne Links, ohne Laden externer Ressourcen.
- Kein Netzwerkport: Unix-Socket mit Dateirechten 0600 und Prüfung der Peer-UID (SWR-CORE-022).
- Kein Werkzeug in Stufe 1; Rechteprüfung als Andockstelle vorhanden.

## 9 Desktop-Profil: Abweichungen und Zuordnung

Das Desktop-Profil beschreibt Electron/Tauri. Jarvis nutzt PySide6 ohne Web-Technik (RB-08, E-26); Profil gilt ohne die Electron-/Tauri-Abschnitte.

| G2-Kriterium desktop | Umsetzung |
|---|---|
| Framework-ADR | ARCH-004 (PySide6 + Qt Quick/QML, UX-Variante A) |
| Fensterkonzept | ARCH-004 (Hauptfenster mit Statusleiste/Ring/Panel, Verlaufsfenster, Banner; Details `docs/ux-designs/final/`) |
| IPC-API-Entwurf | `docs/ipc-api.md`, `docs/schemas/ipc-nachricht.schema.json`, ARCH-005 |
| Persistenzkonzept | ARCH-006, `docs/data-model.md` |
| Zielplattformen | nur Linux x86_64, X11-Sitzung auf diesem Laptop (§2); Wayland nicht Ziel |
| Native APIs nach Minimalprinzip | Audio nur über PipeWire-Quelle/Senke, Dateizugriff nur unter `~/.jarvis`, `~/.config/jarvis`, Projekt-`.env`; Netz nur Anthropic-API; kein Mikrofonzugriff der Anzeige |
| Electron-Sicherheitskonfiguration | entfällt; Entsprechung: Markdown → bereinigtes HTML in Python (ohne HTML-Eingaben, Bilder, Links), QML zeigt nur `Text.RichText`, QML-Netzzugriff gesperrt (`QQmlNetworkAccessManagerFactory`), QML nur aus dem Paket, jede IPC-Nachricht validiert (Nachtrag 2026-12-18, Auto-Kritiker AUTO-003, TASK-033: stattdessen Python-Blockmodell mit reinem Klartext, QML nur `Text.PlainText`) |
| `.env.example` | vorhanden |
| `docs/release-guide.md` | erst vor G9; Stufe 1 wird nicht verteilt |

## 10 Offene Punkte für G2

> **Stand 2026-12-16:** Der PO hat alle Vorschläge dieser Tabelle angenommen, dazu K-05 (sofort schätzen, Abgleich mit dem Anbieter erst ab Stufe 2, daher in Stufe 1 kein Admin-Schlüssel, P-14) und ARCH-002 Option B (P-01). Abweichend von den Vorschlägen: P-06 Stichtag ist der **11.** jedes Monats; P-09 Zielpfad der Sicherung ist `~/NetworkDrives/Projekte/Backup/Jarvis` (zweite, interne SATA-Platte, NTFS – getrennt von der Systemplatte, kein Cloud-Ziel) (Konfiguration `sicherung.ziel`), Stufe 1 unverschlüsselt. P-02 bleibt bis zur Messung im Durchstich offen. P-04 → DEC-002, P-10 → DEC-003. Die Anforderungen sind eingearbeitet (Baseline G1).

Vom PO bzw. Tech Lead zu entscheiden. Keine dieser Fragen ist in den Dokumenten stillschweigend beantwortet; wo ein Vorschlag steht, ist er als solcher gekennzeichnet.

| ID | Punkt | Vorschlag des Architekten | Betrifft |
|---|---|---|---|
| P-01 | **Laufzeit/Modellzugang**: direkte Messages-API (`anthropic`-SDK) statt Claude Agent SDK – weicht von konzept §4 („erste Umsetzung: Agent SDK“) ab, RB-03 lässt beides zu | Option B (ARCH-002); **2026-12-18 entschieden (DEC-004, ARCH-010): zwei Spuren – schnelle Spur auf der Messages-API, Arbeitsspur mit Agent SDK ab Stufe 2** | ARCH-002, G2-Pflicht „Runtime-ADR entschieden“ |
| P-02 | **Latenz SWR-VOICE-006** ist voraussichtlich nicht haltbar (R-01). Falls der Durchstich > 2 s zeigt: Grenze lockern, Erkennung während der Äußerung bauen, oder lokale Sofortquittung? | **Erledigt 2026-12-17:** 1,41–1,45 s Median, P90 1,58 s (SPIKE-045); Grenze vom PO bestätigt | SWR-VOICE-006 |
| P-03 | **„arbeitet mit Thema“** (SWR-UI-002): In Stufe 1 gibt es kein Werkzeug als Thema. Woher kommt das Thema? | Anfang des erkannten Texts (max. 4 Wörter), nach der Antwort ersetzt durch `thema` aus dem Antwortformat | SWR-UI-002 |
| P-04 | **Aufräumen und Tageszusammenfassung sind zeitgesteuerte Modellaufrufe ohne Live-Dialog.** DEC-001 begründet „keine Tageslimits“ damit, dass Jarvis Modelle nur im Live-Dialog aufruft – das stimmt für diese Hintergrundaufrufe nicht | Eigene Kostenkategorie `hintergrund`, Obergrenze Aufräumläufe je Tag (Konfiguration, Start 30); DEC-001 vom PO ergänzen lassen | DEC-001, A4, Profil §6 |
| P-05 | **Restguthaben** ist laut Anbieter-Doku (abgerufen 2026-12-16) nicht als Schnittstelle dokumentiert; Jarvis kennt nur die eigene Monatssumme (bestätigt + geschätzt). Aufrufe außerhalb von Jarvis mit derselben Organisation (Spikes, Tests mit echtem Modell) erscheinen in den Anbieterkosten nur, wenn nicht nach API-Schlüssel gefiltert wird | Restguthaben = Monatsbudget − Anbieterkosten der Organisation (ungefiltert) − noch nicht bestätigte Schätzungen; Korrekturbuchung von Hand bleibt möglich; PO prüft in der Konsole, ob ein Restguthaben-Wert anders abrufbar ist | SWR-CORE-015/016 |
| P-06 | **Stichtag des Monatsguthabens**: Kalendermonat oder Abrechnungsdatum des Max-Abos? | Konfigurationswert `budget.stichtag` (Start: 1.) – PO prüft auf der Kontoseite | SWR-CORE-016 |
| P-07 | **Automatische Übernahme ins Langzeitgedächtnis** beim Aufräumen schreibt ohne Live-Aufsicht (A3 sinngemäß) in `MEMORY.md`, das in jeden Prompt einfließt | Stufe 1: Einträge aus dem eigenen Dialog direkt `approved`, aber in eigenem, datierten Abschnitt, journalisiert und auf Zuruf entfernbar; ab Stufe 2 Einträge aus fremden Inhalten nur `draft` | SWR-MEM-003, A3 |
| P-08 | **Debug-Audio**: Aufbewahrungsdauer nicht festgelegt; Mitschnitt im Mute? | höchstens 24 h bzw. Löschen bei „Debug aus“; im Mute kein Mitschnitt | SWR-VOICE-008, NFA-03 |
| P-09 | **Sicherung auf das Netzlaufwerk**: Zielpfad und ob unverschlüsselt (Gedächtnis enthält persönliche Daten) | Zielpfad als Konfiguration; Verschlüsselung erst, wenn das Netzlaufwerk nicht nur privat ist – PO entscheidet | SWR-MEM-005, Datenschutz |
| P-10 | **Personenbezogene Daten Dritter im Dialog gehen an Anthropic** – Invariante S13 verbietet das für Prompts an Cloud-Modelle; SYS-REQ-SEC-001 erlaubt Verarbeitung durch das Sprachmodell | Abweichung von S13 für den Produktbetrieb als DEC festhalten (privater Haushalt; Restrisiko im Threat Model) | S13, SYS-REQ-SEC-001 |
| P-11 | **Auswahl des Anzeige-Monitors**: welcher der drei Monitore (HDMI-1, DVI-I-1-1, DVI-I-2-2)? | Konfigurationswert `anzeige.monitor` (Name des Anschlusses), Rückfall auf den primären | SWR-UI-001 |
| P-12 | Profil agent-system nennt R4-ALG als aktive Rolle; `engineering.roles` des Projekts enthält ALG nicht | ALG nicht aktivieren, Prompt-/Modelllogik bei BE (Komponenten ARCH-015/016) | Rollenzuschnitt |
| P-13 | Wirkung von **„Zurück“** und **„Anzeige schließen“** in Stufe 1 ist nicht spezifiziert | „Zurück“: vorheriger Anzeigeinhalt (im Schrittmodus vorheriger Schritt); „Anzeige schließen“: oberstes Zusatzfenster, sonst Langfassung leeren; Statusleiste bleibt | SWR-CORE-010 |
| P-14 | **Kostenabfrage beim Anbieter braucht Admin-Zugang**: Die Kosten-/Nutzungsendpunkte (`/v1/organizations/cost_report`, `/v1/organizations/usage_report/messages`, neu `/v1/organizations/analytics/cost` als Beta) verlangen einen Admin-API-Schlüssel bzw. einen organisationsweiten Schlüssel; ein Einzelkonto muss dafür erst eine Organisation einrichten; Workspace-Schlüssel gehen nicht. Ob die mit dem Max-Abo verknüpfte API-Organisation das erlaubt, ist offen. Ein Admin-Schlüssel ist ein **zweites, deutlich mächtigeres Geheimnis** auf dem Laptop | PO klärt in der Konsole, ob ein (möglichst nur lesender) organisationsweiter Schlüssel möglich ist; ohne ihn läuft Jarvis dauerhaft im Schätzbetrieb (SWR-CORE-015 Rückfall). Schlüssel nur in `.env`/KeePassXC, nur ARCH-024 → Kostenquelle | SWR-CORE-015, Security |
| P-15 | **Ausweichzugang bei 100 %** (SWR-CORE-016): welcher? OpenRouter braucht eigenen Schlüssel und eigenes Guthaben (Kosten außerhalb des Claude-Guthabens – Budget dafür?); ein lokales Modell läuft ohne GPU langsam und hält das Antwortformat ggf. schlecht; ein lokaler Modellserver mit TCP-Port widerspricht A6 – dann nur im Prozess (Bibliothek) | Stufe 1: Ausweichzugang **nicht** konfiguriert (= Sperre), Adapter-Schnittstelle vorhanden; Wahl und Budget des Ausweichzugangs entscheidet der PO, eigene ADR vor Inbetriebnahme | SWR-CORE-016, budget.api_eur |
| P-16 | **„Stopp“ allein** ist kein Befehl mehr. Die Ausgabe hält die VAD ohnehin an; der Text „Stopp“ ginge dann an das Modell (Kosten, Antwort wie „Okay.“) | Kurze Äußerungen aus einer konfigurierbaren Liste („Stopp“, „Halt“, „Moment“) nach einer Unterbrechung lokal schlucken (kein Modellaufruf, kein Befehl) – PO bestätigt | SWR-CORE-009 |
| P-17 | **Grafiklast des HUD (R-02)** und **„Bewegung reduzieren“**: Variante A animiert dauerhaft (Ring, Puls, Leuchten) auf Intel UHD 620 ohne eigene GPU, parallel zu whisper. Soll bei zu hoher Last oder im Akkubetrieb automatisch die reduzierte Darstellung gelten, und gilt die GNOME-Einstellung „Animationen aus“ als „reduziert“? | Ring-Prototyp im Durchstich messen (ARCH-004 #3); Standard `anzeige.bewegung: auto` (GNOME-Einstellung); fällt die Messung schlecht aus, wird „reduziert“ Standard – PO bestätigt | SWR-UI-004, ARCH-004 |

### Anforderungskonflikte bzw. Hinweise an R2 (Kopie R1)

| ID | Befund | Vorschlag |
|---|---|---|
| K-01 | NFA-01 „Befehle reagieren in unter 0,5 s“ ohne Bezugspunkt; SWR-CORE-007 misst „nach Erkennung des Befehls“. Ab Satzende sind es mit whisper ~1,6 s (VAD-Nachlauf + Erkennung). Nur „Jarvis weiter“ (Vosk, ~0,03 s) und Unterbrechen (VAD) liegen ab Sprechende unter 0,5 s | Bezugspunkt in NFA-01 klarstellen („ab Erkennung“) oder Steuerworte über Vosk-Grammatik (ARCH-001 Prüfpunkt 2) |
| K-02 | SWR-VOICE-003 prüft nur „keine erkannte Äußerung“. Mit ARCH-001 C′ entscheidet aber die **VAD** über das Anhalten – Restecho, das die VAD auslöst, würde Jarvis selbst unterbrechen, ohne dass Text erkannt wird | Akzeptanzkriterium ergänzen: „… und keine VAD-Auslösung bzw. keine Unterbrechung der eigenen Ausgabe in ≥ 9 von 10 Läufen“ |
| K-03 | SWR-CORE-020 „Schlüssel nur aus Umgebung bzw. .env“ widerspricht MEM-06 (ab Stufe 2: nur KeePassXC). Für Stufe 1 kein Konflikt | Bei Stufe 2 SWR anpassen; Architektur hat dafür den Port ARCH-024 |
| K-04 | SWR-CORE-022 prüft mit `ss -ltnp` nur TCP; der Unix-Socket erscheint dort nicht | Akzeptanz ergänzen: `ss -lxp` zeigt den Socket nur unter `$XDG_RUNTIME_DIR` mit Rechten 0600, `ss -lunp`/`-ltnp` ohne Jarvis-Prozess |
| K-05 | SWR-CORE-015 verlangt Kosten „direkt beim Anbieter“ je Anfrage, Berechnung nur bei Ausfall. Laut Anbieter-Doku liefert die Messages-Antwort nur Token-Nutzung, keinen Betrag; Nutzungsdaten erscheinen erst nach ca. 30 min, Kostendaten nur tageweise nach Ende des UTC-Tages. Eine sofortige Anbieterangabe je Anfrage gibt es damit nicht – jede neue Anfrage ist zunächst eine Schätzung | Akzeptanz umformulieren: „Je Anfrage wird sofort geschätzt (gekennzeichnet); sobald der Anbieter Kosten für den Zeitraum meldet, ersetzen diese die Schätzung (bestätigt)“. Die 80-/100-%-Grenzen wirken auf bestätigt + geschätzt. Fake-Kostenquelle für Tests |
