# Architekturüberblick – Jarvis (Ausbaustufe 1 und 1a, Stand 2026-12-22)

| | |
|---|---|
| Zweck | Zusammenhängende, ausführliche Beschreibung der gebauten Architektur: Bausteine, Prozesse, Datenflüsse, Speicher, Sicherheit, Betrieb, Grenzen |
| Leser | Product Owner und neue Entwickler, die das System als Ganzes verstehen wollen |
| Quellen | `docs/architecture.md` (Entwurf G2, 2026-12-16), ADRs `docs/adr/ARCH-001…011`, `docs/ipc-api.md`, `docs/data-model.md`, `docs/security-decisions.md`, `docs/discovery/stufe-1a-konzept.md`, der Quellcode unter `src/jarvis/` (Modulbeschreibungen) und die Tickets |
| Verhältnis zu `architecture.md` | Dieses Dokument **ersetzt nichts**. `architecture.md` bleibt die formale Entwurfs- und Zuordnungsdatei (SWR → Komponente). Dieses Dokument beschreibt den gebauten Stand und verweist auf die ADRs für Begründungen |
| Verlässlichkeit | Aus den Dokumenten und den Kopfzeilen der Module zusammengestellt. **Nicht** gegen die laufende Anwendung geprüft. Die Größe einzelner Dateien und Latenzwerte sind Dokumentstände (siehe §13 „Unsicherheiten“) |

---

## 1 Was Jarvis ist

Jarvis ist ein **Sprachassistent für einen einzelnen Rechner** (Laptop, Linux, ohne GPU). Er hört dauerhaft über ein Raummikrofon zu, versteht Deutsch (mit Fachbegriffen), antwortet kurz gesprochen und zeigt die ausführliche Fassung auf dem Bildschirm. Er hat ein **Gedächtnis**, das in Markdown-Dateien liegt und von einer zweiten, davon getrennten KI gepflegt wird.

Ausbaustufen:

| Stufe | Inhalt | Stand |
|---|---|---|
| **1 – Unterhaltung** | Hören, Erkennen, Antworten (Modell), Sprechen, Anzeige, Befehle, Gedächtnis, Kosten, Sicherung | gebaut |
| **1a – Gedächtnis-KI** | Eigener Hintergrundprozess ordnet das Gedächtnis mit freien OpenRouter-Modellen; Dateiausgabe; Themenbaum als Obsidian-Vault | gebaut, im Abnahme-/Härtungslauf (EPIC-181) |
| **2 – Arbeitsspur** | Werkzeuge, Dateien, Bash, MCP über das Agent SDK als eigener Prozess | **nicht gebaut**, nur Andockstellen (ARCH-040…046, ARCH-050) |

Nicht-Ziele der Stufe 1: Verteilung, Installer, Auto-Update, mehrere Nutzer, Werkzeuge, Wayland.

## 2 Leitlinien (warum es so aussieht)

1. **Kleiner Kern, Adapter außen.** Alles Fremde (Mikrofon, Spracherkennung, Sprachausgabe, Modellanbieter, Uhr) steht hinter einer eigenen Schnittstelle („Port“) mit Fake-Implementierung für Tests.
2. **Steuerung ist eigener Code.** Dialogzustand, Modellwahl, Kosten, Gedächtnis und Rechte liegen im Kern, nicht im Modell-SDK.
3. **Zustandsautomat statt `if`-Kaskaden** für Dialog und Antwortmodus.
4. **Prozesse trennen, was ausfallen darf.** Fällt die Anzeige aus, läuft der Dialog. Fällt die Gedächtnis-KI aus, antwortet Jarvis trotzdem und der Kern übernimmt das Aufräumen wie vorher.
5. **Testbar ohne Außenwelt.** Fake-Modell, aufgezeichnete Audiodateien, simulierte Uhr, virtueller Desktop (xvfb).
6. **Billig zuerst.** Befehl (lokal, ohne Modell) vor Haiku vor Sonnet/Opus.
7. **Zwei Spuren** (ARCH-010, DEC-004). Die schnelle Spur (Messages-API) bleibt für Dialog, Gedächtnis und Anzeige. Alles mit Werkzeugen soll später in eine Arbeitsspur.
8. **Eine einzige Schreibstelle im Gedächtnis.** Jede Änderung geht durch den Gedächtnis-Schreiber (Prüfung, Journal, Vorzustand, Rücknahme).
9. **Fremde Inhalte sind Daten, nie Anweisungen.** Alles, was von außen ins Modell geht, steht in gekennzeichneten Datenblöcken.

## 3 Systemkontext

```mermaid
flowchart LR
    U([Nutzer]) -->|spricht| MIC[Raummikrofon]
    MIC --> PW[PipeWire<br>echo-cancel]
    PW --> KERN
    KERN -->|spricht| LS[Lautsprecher]
    KERN <-->|Unix-Socket| ANZ[Anzeige<br>PySide6/QML]
    KERN -->|HTTPS, Dialog| AN[(Anthropic-API)]
    GK[Gedächtnis-Arbeiter] -->|HTTPS, nur Hintergrund| OR[(OpenRouter<br>freie Modelle)]
    KERN <-->|Dateien| GK
    KERN --> DATA[(~/.jarvis)]
    GK --> DATA
    SIC[Sicherung] --> DATA
    SIC --> NAS[(Backup-Ziel)]
```

| Punkt | Festlegung |
|---|---|
| Rechner | Laptop i7-8565U, 31 GB RAM, keine GPU, Zorin OS (GNOME) mit **X11**, Python 3.12, systemd, PipeWire |
| Audio | Mikrofon → PipeWire `module-echo-cancel` (WebRTC) → Jarvis; Ausgabe über Monitorlautsprecher als Echo-Referenz |
| Externe Dienste | Anthropic-API (Dialog) · OpenRouter (nur Gedächtnis-Arbeiter, nur Hintergrund, eigener Schlüssel). Sonst kein Netz zur Laufzeit |
| Netzwerkports | keine. Kern und Anzeige sprechen über einen Unix-Socket |

## 4 Prozesse

| Prozess | Start | Aufgabe | Schlüssel |
|---|---|---|---|
| **Kern** (`python -m jarvis`, `jarvis.app`) | Nutzer oder `jarvis-kern.service` | Audio, Erkennung, Dialog, Modelle, Kosten, Gedächtnis (lesend/Rückfall), IPC-Server | Anthropic-Schlüssel (nur Modell-Gateway) |
| **Anzeige** (`jarvis.anzeige`) | vom Kern bei grafischer Sitzung oder eigene Unit | reine Darstellung, kein Mikrofon, kein Netz, kein Datenzugriff | keine |
| **Gedächtnis-Arbeiter** (`python -m jarvis.gk`) | Kindprozess des Kerns (`start: kern`) oder Unit `jarvis-gedaechtnis` (`start: extern`) | ordnet Verlauf und Gedächtnis mit freiem Modell, niedrige Priorität | nur der OpenRouter-Schlüssel, aus eigener Datei |
| **Sicherung** (`jarvis.sicherung`) | systemd-Timer, nachts | kopiert `memory/` und `verlauf/` auf das Backup-Ziel | keine |
| Hilfsprozesse | kurzlebig | PDF-Erzeugung (`core/pdf_hilfe.py`, Plattform `offscreen`), Piper/ffmpeg | minimale, ausdrückliche Umgebung (`sec/umgebung.py`) |

Der Kern startet den Arbeiter mit **minimaler Umgebung ohne irgendeinen Schlüssel**. Der Arbeiter liest seine Schlüsseldatei selbst. Eine Umgebungsvariable mit Präfix `ANTHROPIC` führt beim Start des Arbeiters zum Abbruch.

Prozessaufsicht (ARCH-007): systemd-User-Units mit `Restart`, `WatchdogSec`, `Type=notify` (`sdnotify.py` ohne Zusatzbibliothek). Beim Arbeiter zusätzlich `Nice=19`, Idle-Scheduling, `UMask=0077`, `NoNewPrivileges`, `ProtectSystem=strict`. **Es darf immer nur einer von beiden Startwegen (Kern oder Unit) den Arbeiter starten**; eine Instanzsperre (`gk/sperre.py`) verhindert Doppelläufe. Nur eine Jarvis-Instanz je Rechner (`einzelinstanz.py`).

## 5 Bausteine des Kerns

Quelle: `src/jarvis/`. Die Komponenten-IDs stammen aus `architecture.md` §3.

### 5.1 Sprache (`voice/`)

| Baustein | Aufgabe | Technik |
|---|---|---|
| `audio_in.py`, `vad.py` | Echo-bereinigte Quelle lesen (16 kHz mono, 32-ms-Blöcke), Sprachaktivität erkennen, Äußerungen ausschneiden, „Sprachbeginn/-ende“ melden | Silero-VAD |
| `stt.py` (Port `Erkenner`), `stt_parakeet.py` | Audio → Text | Parakeet TDT 0.6B v3, ONNX, int8, 4 Threads; Vorab-Erkennung an Sprechpausen |
| Vosk (nur im Mute) | feste Wortliste für „Jarvis weiter“ | Vosk klein |
| `tts.py` (Port `Sprecher`), `tts_piper.py` | Satzweise Synthese, kleine Puffer, Pegel für die Anzeige, sofortiges Abbrechen | Piper `de_DE-thorsten-medium`, lokal |
| `audio_aus.py` | Lautsprecher-Ausgabe | sounddevice; Fake-Senke für Tests |
| `sprache.py` | Sprache eines Textes erkennen (de/en/fr), offline | Häufigkeitswörter |
| `debug_audio.py` | Mitschnitt nur bei Debug, höchstens 24 h, nicht im Mute | – |
| `einrichtung.py` | Modelle einrichten, SHA-256-Prüfsummen | – |

Audio wird **nicht gespeichert**, außer im Debugmodus (SWR-VOICE-008).

### 5.2 Dialog und Entscheidung (`core/`)

| Baustein | Aufgabe |
|---|---|
| `dialog.py` | Zustandsautomat (§6.1), Unterbrechen, Zwischenmeldung nach 3 s, Moduswechsel-Ansagen, Pausen-Timer |
| `befehle.py`, `text.py` | Befehlserkennung ohne Modell (Normalisierung, Varianten aus Konfiguration) |
| `antwortmodus.py` | Modi *kurz*, *Schritt für Schritt*, *Gespräch* (§6.2) |
| `orchestrator.py` | Befehl oder Modell? Gestufte Modellwahl, Eskalation bei Unsicherheit, Schema-Prüfung der Antwort (einmal neu anfordern), Offline-Verhalten, Verhalten bei Budgetgrenze |
| `anfrage.py` | geprüfte Modellanfrage |
| `prompt.py` | Prompt aus Bausteinen mit festem Token-Budget, Datenblöcke mit Maskierung |
| `ports.py` | Schnittstellen des Kerns: kennt weder Audio noch Qt |
| `uhr.py` | Port `Uhr`; simulierte Uhr in `tests/hilfen.py` |
| `app.py` (Paketebene) | verdrahtet alles zum lauffähigen Prototyp |

### 5.3 Modell-Gateway (`model/`)

| Baustein | Aufgabe |
|---|---|
| `port.py` | Schnittstelle: Anfrage nach logischer Ebene, Antwort als Ereignisfolge |
| `anthropic_adapter.py` | **einzige Stelle, die das Anbieter-SDK importiert** (statisch im CI geprüft) |
| `openai_adapter.py`, `http.py` | OpenAI-kompatibler Adapter für den freien Zugang (OpenRouter), Datenstrom |
| `antwort.py` | Streaming-Parser für `<sprechtext>`, `<anzeige>`, `<meta>` |
| `probe.py` | Fake-Modell für `--fake` ohne Schlüssel, Netz, Kosten |
| `kostenbuch.py`, `laufkosten.py` | Kosten je Tag/Monat über Starts hinweg (`kosten.json`), optionaler harter Grenzwert je Lauf |

### 5.4 Gedächtnis im Kern (`core/`)

| Baustein | Aufgabe |
|---|---|
| `gedaechtnis.py` | Kurzzeitkontext, **Verdichtung** (ältere Beiträge zusammenfassen, letzte 4 wörtlich), Aufräumen nach 10 min Pause (Rückfallverfahren), Langzeitdateien im Prompt |
| `gedaechtnis_schreiber.py` | **einzige Schreibstelle** im Gedächtnisbaum: prüft Operationen, bildet Dateinamen, schreibt atomar, Journal, Vorzustand, Rücknahme, sperrt vom Menschen gesperrte Dateien |
| `tags.py` | Tag-Normalform, Synonyme, Hierarchie, Zähler; Tag-Vorrat für den Prompt |
| `themen.py` | Themendateien lesen, `MEMORY.md` (Themenliste) erzeugen, zu einer Äußerung passende Themen über Tags wählen (Kurzfassung in den veränderlichen Prompt-Teil) |
| `verlauf.py` | Wortlaut je Tag, Tageszusammenfassungen, Volltextsuche (SQLite FTS5) |
| `protokoll.py` | Anfrageprotokoll, genau ein Eintrag je Anfrage, ohne Inhalte, mit Schwärzung |
| `aufbewahrung.py` | täglicher Auftrag ohne Modell: Fristen für Wortlaut, Versionen, Papierkorb |
| `notbremse.py` | Notbremse der Gedächtnis-KI: schaltet den Arbeiter bis zum nächsten Tag ab |
| `gk_auftrag.py`, `gk_start.py` | Auftragsordner zwischen Kern und Arbeiter; Start des Arbeiters als Kindprozess |
| `ausgabe.py`, `pdf.py`, `pdf_hilfe.py` | Dateiausgabe: Langfassung als Markdown oder PDF im Ausgabeordner, nur **neue** Dateien, atomar, Journal |

### 5.5 Anzeige (`anzeige/`, `design/tokens.json`)

PySide6 + Qt Quick/QML (ARCH-004). `ipc_client.py` (QLocalSocket, NDJSON, Wiederverbindung), `zustand.py` (Werte für QML aus IPC-Nachrichten, **keine Geschäftslogik**), `markdown.py` (Text → Blockmodell, **reiner Klartext**, kein HTML, keine Links, keine externen Ressourcen), `formel.py`/`mathe_inline.py` (Formeln als Bild bzw. Unicode), `monitor.py` (Monitorwahl über Anschlussnamen), `tokens.py` (Design-Werte).

Aussehen: kleines Kernfenster oben rechts mit **Ring** (blau, pulsiert mit fester Periode, DEC-012), Modus und Kosten; Zusatzinhalte (Langfassung, Verlauf, Hilfe) in eigenen Fenstern; Meldungsbanner 60 s.

### 5.6 Konfiguration und Sicherheit (`config/`, `sec/`)

`config/schema.py` (Schemas als Datenklassen) und `config/laden.py` (Vorgaben aus dem Paket, Nutzerwerte aus `~/.config/jarvis/*.yaml`, ungültige Werte werden abgelehnt, die Vorgabe gilt). `sec/schwaerzung.py` (Schlüssel werden vor jedem Schreiben geschwärzt), `sec/umgebung.py` (Unterprozesse mit minimaler Umgebung), `sec/schluesseldatei.py` (Schlüsselladen, Rechteprüfung).

## 6 Verhalten

### 6.1 Dialogzustände

```mermaid
stateDiagram-v2
    [*] --> Startet
    Startet --> Zuhoeren: Modelle geladen, echo-cancel eingeschwungen
    Zuhoeren --> Erkennen: Sprachende (VAD)
    Erkennen --> Zuhoeren: leerer Text
    Erkennen --> Befehl: Befehl erkannt
    Erkennen --> Arbeiten: Frage → Orchestrator
    Befehl --> Zuhoeren: ausgeführt
    Befehl --> Mute: "Mute"
    Arbeiten --> Sprechen: erster Satz Sprechtext
    Arbeiten --> Zuhoeren: nur Anzeige / Fehler gemeldet
    Sprechen --> Zuhoeren: Ausgabe fertig
    Sprechen --> Zuhoeren: Sprachbeginn → Ausgabe stoppt
    Mute --> Zuhoeren: "Jarvis weiter" (Vosk)
```

Wichtige Regeln:
- **Mute:** Nur Vosk mit fester Wortliste hört mit; Erkennung und Modell bekommen nichts.
- **Unterbrechen:** Die VAD stoppt die Ausgabe sofort. Ob die neue Äußerung eine Anfrage abbricht, entscheidet der erkannte Text (Husten bricht nichts ab).
- **„Jarvis stopp“** bricht Ausgabe und Anfrage ab. „Stopp“ allein ist kein Befehl (P-16).
- **Zwischenmeldung:** Nach 3 s ohne ersten Satz zeigt die Anzeige „Ich denke …“ (wird nie gesprochen).
- **Orthogonale Merker:** `offline`, `zugang` (haupt/ausweich/gesperrt), `debug`.
- **Aufräumen und Verdichtung** sind Hintergrundaufträge. Der Dialog hat Vorrang, Ergebnisse werden atomar übernommen.

### 6.2 Antwortmodi

*kurz* (Standard, höchstens `kurz.max_saetze` gesprochene Sätze) · *Schritt für Schritt* (Modell liefert alle Schritte, der Kern spricht je Beitrag einen, Schrittbefehle laufen ohne Modell) · *Gespräch* (Sprechtext wird an Satzgrenzen in Beiträge geteilt). Jeder Wechsel erzeugt eine **lokal formulierte Ansage** aus der Konfiguration, deterministisch testbar.

### 6.3 Ablauf einer einfachen Anfrage

```mermaid
sequenceDiagram
    participant U as Nutzer
    participant A as Audio/VAD
    participant E as Erkenner
    participant D as Dialog
    participant O as Orchestrator
    participant G as Modell-Gateway
    participant T as Sprachausgabe
    participant Z as Anzeige
    U->>A: spricht
    A->>E: Äußerung (Vorab-Erkennung an Pausen)
    E->>D: Text
    D->>D: Befehl? nein
    D->>Z: zustand=arbeiten
    D->>O: Anfrage(Text, Modus)
    O->>G: stream(Haiku), Prompt mit Datenblöcken
    G-->>O: <sprechtext> erster Satz
    O-->>D: Satz 1
    D->>T: sprich(Satz 1)
    D->>Z: zustand=sprechen, Pegel
    G-->>O: Rest, <anzeige>, <meta>, Nutzung
    O->>O: Schema prüfen, Kosten buchen, Protokoll
    D->>Z: Langfassung, Kosten
    T-->>D: fertig
    D->>Z: zustand=zuhoeren
```

Gemessene Latenz (SPIKE-045, 2026-12-17): Antwortbeginn **1,41–1,45 s Median, P90 1,58 s**, 20 von 20 unter 2 s (Anforderung SWR-VOICE-006).

### 6.4 Antwortformat und Schema

Das Modell antwortet in dieser Reihenfolge, nichts außerhalb:

```
<sprechtext>…</sprechtext>   # gesprochen, ohne Markdown
<anzeige>…</anzeige>         # Langfassung (Markdown)
<meta>{modus, thema, rueckfrage, sicherheit, eskalation, thema_abgeschlossen,
       lokale_aktion, tags, art, schritte[]}</meta>
```

Der Kern prüft gegen `docs/schemas/modell-antwort.schema.json`. Ungültig → **einmal** neu anfordern, danach feste Fehlermeldung. Schon gesprochener Text wird nicht wiederholt. Hat das Modell Unsicherheit gemeldet, beginnt der Strom mit `<eskalation …/>`; dann wird nichts gesprochen und die nächstgrößere Ebene gefragt.

Lokale Aktionen (Feld `lokale_aktion`, im Kern ausgeführt, über die Rechteprüfung): `verlauf_zeigen`, `verlauf_suchen`, `gedaechtnis_zeigen` (nur lesend) und `datei_schreiben` (nur neue Dateien im Ausgabeordner, beim ersten Mal mit Rückfrage).

## 7 Kern ↔ Anzeige (IPC)

- Transport: Unix-Domain-Socket `$XDG_RUNTIME_DIR/jarvis/anzeige.sock` (Verzeichnis 0700, Socket 0600), **NDJSON**, eine Nachricht je Zeile, höchstens 1 MiB.
- Zugriff nur für den eigenen Benutzer: Dateirechte **und** Peer-Prüfung `SO_PEERCRED` (fremde UID wird abgewiesen, unbekannte UID auch, fail-closed; TASK-173).
- Rollen: Kern = Server, Anzeige = Client; höchstens eine Anzeige zugleich; Wiederverbindung jede Sekunde, danach sendet der Kern das volle Zustandsabbild (`zustand_voll`).
- Beide Seiten validieren gegen `docs/schemas/ipc-nachricht.schema.json`. Ungültig → verwerfen und ohne Inhalt protokollieren.
- Rückstau: bis 256 Nachrichten gepuffert; `pegel` wird zuerst verworfen.
- Die Anzeige sendet **keine** Steuerbefehle (nur `hallo`, `fenster_geschlossen`, `bedienung: zurueck`, `anzeige_fehler`). Mute, Debug und Kosten laufen ausschließlich über Sprache im Kern.
- Betriebsprüfung (`ipc/betriebspruefung.py`): liest nur, prüft per `ss`, dass Jarvis keinen lauschenden TCP/UDP-Port hat, der Socket genau einmal lauscht und Rechte/Besitzer stimmen.

## 8 Gedächtnis

### 8.1 Ablage

```
~/.jarvis/                        0700
├── brain/                        Obsidian-Vault (Themenbaum, vom Menschen les- und änderbar)
│   ├── memory/                   Themen, MEMORY.md (Themenliste), Profil
│   ├── verlauf/                  Tageszusammenfassungen
│   └── .gk/                      Arbeiterdaten: Journal, Versionen, Papierkorb, Zustand
├── verlauf/wortlaut/<datum>.jsonl   Wortlaut je Beitrag (Aufbewahrung 7 Tage, nie in der Sicherung)
├── protokoll/<datum>.jsonl       Anfrageprotokoll ohne Inhalte
├── kosten.json                   Kosten je Tag und Abrechnungsmonat
└── index.sqlite                  FTS5-Suchindex (neu aufbaubar)

~/.config/jarvis/*.yaml           Nutzerkonfiguration
~/.config/jarvis/openrouter.env   Schlüsseldatei des Arbeiters (0600)
```

Die Quelldokumente beschreiben teils noch `~/.local/share/jarvis/` und `zustand.sqlite`. Mit DEC-006 (Vault `~/.jarvis/brain/`) und dem Rückbau in TASK-089 gelten die Pfade oben. Pfad- und Speicherdetails in `docs/data-model.md` sind teilweise veraltet.

### 8.2 Schreibweg (der zentrale Entwurfsgedanke)

```mermaid
flowchart LR
    DLG[Dialog im Kern] -->|Auftrag als Datei| AUF[(Auftragsordner<br>~/.jarvis/…/gk)]
    AUF -->|Übernahme per Umbenennung| ARB[Arbeiter]
    ARB -->|Anfrage| PLAN[Planer<br>freies Modell]
    PLAN -->|Operationen| ARB
    ARB -->|prüft und führt aus| SCHR[Gedächtnis-Schreiber]
    SCHR -->|atomar, Journal, Vorzustand| VAULT[(Vault brain/)]
    VAULT -.->|Pflegeschleife holt Ergebnis| KERN[Kern]
    KERN -.->|Frist / kein Herzschlag / kein Modell| RF[Rückfall: Kern räumt selbst auf]
```

Eigenschaften:
- **Kopplung nur über Dateien.** Der Dialog wartet nie auf den Arbeiter. Übernahme und Rückholung eines Auftrags sind Umbenennungen, damit genau einer ihn bearbeitet.
- **Rückfall im Kern:** Ist die Gedächtnis-KI aus, fehlt der Herzschlag (90 s), läuft die Frist ab (180 s) oder gibt es kein Modell, arbeitet der Kern nach dem bisherigen Verfahren (`aufraeumen()`).
- **Schreiber als Engstelle:** Operationen sind eine **geschlossene Menge** (z. B. Abschnitt anlegen/ergänzen, Thema anlegen, Tags pflegen, zusammenführen, archivieren). Alles andere wird abgelehnt. Datei vom Menschen gesperrt oder von Hand geändert → Operation wird übersprungen (**Mensch gewinnt**).
- **Journal und Rücknahme:** Jeder Lauf hat eine Kennung; `python -m jarvis.gk --laeufe` listet Läufe, `--zuruecknehmen LAUF` macht einen Lauf rückgängig (Vorzustand wird aus `versionen/` wiederhergestellt, gelöschte Dateien im Papierkorb 30 Tage).
- **Notbremse:** Löst der Arbeiter auffällig viel aus (z. B. viele Fakten als veraltet markiert), gibt es eine Meldung; die Notbremse schaltet ihn bis zum nächsten Tag ab.
- **Obsidian-Prüfer** (`gk/vaultpruefer.py`, `--pruefe-vault`): prüft den Vault **nur lesend** auf Strukturfehler.

### 8.3 Arbeiter-Innenleben (`gk/`)

| Baustein | Aufgabe |
|---|---|
| `arbeiter.py` | Hauptschleife und `lauf_einmal()`: Herzschlag, tägliche Pflege, offene Aufträge nacheinander. **Ohne offenen Auftrag passiert nichts.** |
| `planer.py` | Baut den Prompt (Auftragsinhalt nur im Datenblock), liest und prüft den Plan (JSON auch aus Fremdtext/Codezaun), ein Wiederholversuch |
| `zugang.py` | Katalog → Auswahl → Adapter, mit Schwärzer; höchstens drei Modelle bei Ausfall nacheinander |
| `katalog.py` | Modellliste von OpenRouter, nur festgelegte Felder, Erneuerung alle 24 h, Rückfall auf den gespeicherten Katalog bis 7 Tage |
| `auswahl.py`, `eignung.py`, `zustand.py` | Auswahl nach Rangliste und Kontextlänge, Eignungstest, Zustand je Modell (z. B. nach Preiswechsel gesperrt) |
| `zaehler.py`, `sperre.py` | Tagesgrenzen: 40 Anfragen/Tag, 6/Minute, 30 Läufe/Tag, 20 Operationen/Lauf; Instanz- und Zugangssperren |
| `datenklassen.py` | Welche Datenklasse darf an ein freies Modell (K1 Tags … K4 Profil/Themen); Vorgabe `frei_extern` |
| `themenpflege.py`, `tagpflege.py`, `statistik.py`, `pflegehinweise.py` | Pflegeaufträge (nachts bzw. täglich), Tag-Statistik ohne Modell, rechnerisch ermittelte Auslöser |
| `protokoll.py` | Protokoll je Aufruf an ein freies Modell, **ohne Inhalt** |
| `aufsicht.py`, `pruefung.py`, `schluessel.py` | Priorität/umask, Startprüfung `--pruefe`, Schlüsseldatei (nur ansehen: Rechte, Besitzer, keine Verknüpfung) |

### 8.4 Freier Modellzugang – Schutzgitter

- Filter **„nur freie Modelle“** bei **jeder** Anfrage (auch nach Preiswechsel zwischen zwei Anfragen); nie ein Modell mit Preis > 0.
- Erlaubte Hosts als Positivliste (`openrouter.ai`, lokale Dienste); nur ein Header `Authorization`, keine Referer-/Titelkopfzeilen.
- Schlüssel wird nie in Prompt, Protokoll, Fehlertext oder Anzeige geschrieben (Schwärzer kennt auch die Schlüsselform `sk-or-…`).
- Modelle **ohne Training** sind Option (`ohne_training`), Vorgabe `false`.
- Datenklassen je Empfänger: `frei_extern`, `anthropic`, `lokal` (reserviert), `aus`. Bei `aus` wird der Baustein nicht gesendet; fehlt dadurch Wesentliches, geht der Auftrag in den Rückfall.

## 9 Kosten

- Kosten je Anfrage werden **sofort geschätzt** (Tokens × Preistabelle) und als „geschätzt“ gekennzeichnet. Der Anbieter liefert in der Antwort nur Token-Nutzung, keinen Betrag. Eine Abgleichsquelle ist als Port vorgesehen; in Stufe 1 ist kein Admin-Schlüssel auf dem Rechner (P-14).
- `kosten.json` hält Tages- und Monatssummen über Starts hinweg; Stichtag des Abrechnungsmonats ist konfigurierbar (11.).
- Warnung bei 80 % des Monatsbudgets, bei 100 % Umschalten auf einen Ausweichzugang (Stufe 1: nicht konfiguriert, also Sperre mit Ansage). DEC-007 ändert SWR-CORE-016 (Details in der Entscheidung).
- Optionale harte Grenze je Lauf (`--kosten-max`), Exitcode 3.
- Der freie Zugang kostet 0 USD und hat eigene Tagesgrenzen (§8.3).

## 10 Sicherheit

Ausführlich in `docs/security-decisions.md` und `docs/threat-model.md`. Kurzfassung der tragenden Mechanismen:

| Thema | Mechanismus |
|---|---|
| Schlüssel | Anthropic-Schlüssel nur im Modell-Gateway, nach dem Laden aus der Prozessumgebung entfernt; OpenRouter-Schlüssel nur im Arbeiter (eigene Datei, 0600, Besitzer geprüft, keine Verknüpfung); Schwärzung in Protokoll, Wortlaut, Gedächtnis, IPC |
| Prompt-Injection | Datei-, Verlaufs- und Gedächtnisinhalte stehen in `<daten>`-Blöcken mit Maskierung der Marken; Systemregeln vorn und unveränderlich; Testsatz `tests/test_prompt_injection_memory.py` (37 Fälle) und `tests/fixtures/prompt_injection/cases.yaml` |
| Modellantworten | gelten als unvertrauenswürdig: Schema-Prüfung, Anzeige ohne HTML/Links/Ressourcen |
| Netz | kein offener Port; Anzeige ohne Netz; Hugging-Face-Zugriff zur Laufzeit gesperrt |
| Dateien | Schreiben nur unter den Jarvis-Pfaden; Dateiausgabe nur neue Dateien im Ausgabeordner; Gedächtnis nur über den Schreiber |
| Prozesse | Minimalumgebung für Unterprozesse; Arbeiter ohne Anthropic-Schlüssel; Instanzsperren |
| Datenschutz | Wortlaut nur 7 Tage, nie in der Sicherung; personenbezogene Daten Dritter können im Dialog vorkommen und gehen an Anthropic bzw. (Gedächtnis-KI) an freie Modelle (DEC-005/006); Schalter je Datenklasse |
| Rechte (Andockstelle) | Jede lokale Aktion geht durch `Rechte.pruefe()` (Stufe 1: feste Allowlist); in Stufe 2 aus Regeln |

## 11 Betrieb

| Thema | Festlegung |
|---|---|
| Start | `python -m jarvis` (`--fake` ohne Schlüssel, `--text` mit Tastatur, `--ohne-anzeige`); Details `docs/prototyp-starten.md` |
| Arbeiter | `python -m jarvis.gk` (`--einmal`, `--pruefe`, `--laeufe`, `--zuruecknehmen`, `--pruefe-vault`); Details `docs/gedaechtnis-dienst.md` |
| Konfiguration | Vorgaben im Paket (`src/jarvis/config/default/*.yaml`), Nutzerwerte in `~/.config/jarvis/`; nur geänderte Schlüssel eintragen |
| Sicherung | nächtlich, eigener Prozess, Ziel konfigurierbar, unverschlüsselt in Stufe 1 |
| Logs | `logs/` im Projektordner (nicht versioniert); Anfrageprotokoll in `~/.jarvis/protokoll/` |
| Tests | `python3 -m pytest`; vor jedem Commit `ci/local`; Fake-Modell, kein Netz, UI nur unter xvfb |
| Echte Modellaufrufe | nur in Spikes mit Kostenprotokoll und dem freigegebenen Startskript (Limit 1 USD je Lauf) |

## 12 Erweiterungspunkte (Stufe 2 und später – nicht gebaut)

| ID | Punkt | Andockstelle heute |
|---|---|---|
| ARCH-040 | Werkzeug-Registry / MCP | `Aktionen.liste()`, `Aktionen.fuehre_aus()` |
| ARCH-041 | Rechteprüfung | `Rechte.pruefe()` mit fester Allowlist |
| ARCH-042 | Modul-Loader | leerer Konfigurationsabschnitt `module:` |
| ARCH-043 | Auftragseingang/Trigger | Dialog-vor-Hintergrund-Vorrang |
| ARCH-044 | Personen und Rollen | Feld `person` in allen Daten (fest `stefan`) |
| ARCH-045 | Semantische Suche | `index.sqlite` kann um `sqlite-vec` ergänzt werden |
| ARCH-046 | Weitere Anzeigeinhalte | IPC `fenster_oeffnen` mit Feld `art` |
| ARCH-050 | Arbeitsspur | Port `Arbeitsspur` (Agent SDK als eigener Prozess, SPIKE-104) |

## 13 Entscheidungen, Risiken, Unsicherheiten

**Tragende Entscheidungen** (ADR/DEC): Parakeet + VAD + echo-cancel (ARCH-001) · direkte Messages-API (ARCH-002/010, DEC-004) · zweiteiliges Antwortformat mit Streaming (ARCH-003) · PySide6/QML (ARCH-004) · Unix-Socket (ARCH-005) · Markdown-Dateien als maßgebliche Daten (ARCH-006) · systemd-Aufsicht (ARCH-007) · YAML-Konfiguration (ARCH-008) · Gedächtnis-KI als eigener Prozess mit Rückfall (ARCH-011, DEC-005/006/008).

**Offene Punkte, die ich beim Zusammenstellen gesehen habe:**
1. **Ring-Puls:** Die Anforderung verlangt Pulsieren „im Takt der Lautstärke“, gebaut ist eine feste Periode (DEC-012). Bei TASK-174 steht die Bestätigung durch den PO aus.
2. **Abdeckung:** 93,2 % bei Ziel 95 % (Stand 2026-12-19); Voraussetzung für G9.
3. **Datenklassen:** Die Vorgabe schickt Wortlaut und Profil an freie Modelle (`frei_extern`, ohne Trainingsausschluss). Das ist PO-Entscheidung (DEC-005), aber datenschutzrelevant.
4. **TASK-152:** Entscheidung vor dem ersten `aktiv: true` im Dauerbetrieb.
5. **Gerätetests** TASK-120 (Probelauf mit echtem Schlüssel) und TASK-133 (Unit installieren, `--pruefe`) stehen beim PO aus.

**Unsicherheiten dieses Dokuments:**
- `architecture.md` trägt noch Status *Entwurf*, ARCH-011 (ADR) ebenfalls; der Code und die Tickets sind weiter. Wo beides abweicht, gilt hier der Code (Modulbeschreibungen).
- Latenz-, CPU- und RAM-Zahlen sind Dokumentstände vom 2026-12-16/17. Die Grafiklast des HUD (R-02) war zum Zeitpunkt des Entwurfs ungemessen; ob inzwischen gemessen wurde, steht nicht in den gelesenen Quellen.
- Die Dateizeilenzahlen und der Umfang einzelner Module (z. B. `gedaechtnis_schreiber.py` mit rund 2200 Zeilen) sind ein Hinweis auf Komplexität, kein Qualitätsurteil.
- Dieses Dokument ist **nicht** Teil der PDF-Sicherung der Projektbeschreibung (`docs/projekt-beschreibung.md`) und ändert keine Anforderung.

## 14 Wo man weiterliest

| Frage | Datei |
|---|---|
| Welche Anforderung wird von welcher Komponente erfüllt? | `docs/architecture.md` §6 |
| Warum so entschieden? | `docs/adr/ARCH-001…011` |
| Nachrichten zwischen Kern und Anzeige | `docs/ipc-api.md`, `docs/schemas/` |
| Dateiformate, Ablage | `docs/data-model.md` (teilweise veraltet, siehe §8.1) |
| Sicherheit und Bedrohungen | `docs/security-decisions.md`, `docs/threat-model.md` |
| Gedächtnis-KI im Detail (Schemas, Abläufe) | `docs/discovery/stufe-1a-konzept.md` |
| Arbeiter betreiben | `docs/gedaechtnis-dienst.md` |
| Prototyp starten | `docs/prototyp-starten.md` |
| Modell-Einrichtung | `docs/model-setup.md` |
