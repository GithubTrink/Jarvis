# Jarvis – Konzeptübersicht

| | |
|---|---|
| Stand | 2026-12-16 (4. Fassung: Antworten auf alle Fragen eingearbeitet) |
| Status | Abgestimmt – bereit für den Projektstart; offen sind nur Zulieferungen für Stufe 3 und 4 (Abschnitt 15) |
| Anforderungen | [../requirements.md](../requirements.md) |
| Projektidee | [../projekt-idee.md](../projekt-idee.md) |
| Fragen und Antworten (Archiv) | [fragen-antworten.md](fragen-antworten.md) |

## 1 Die Idee in einem Satz

Ein Sprachassistent für den eigenen Arbeitsplatz: Nach dem Start spricht man einfach mit ihm. Er antwortet kurz, zeigt Ausführliches in einer eigenen Anzeige, erledigt Aufgaben mit den eigenen Systemen und wächst über Module.

### 1.1 Rahmen

- **Privates Werkzeug** für den Creator und höchstens seine Familie. Andere Personen bekommen vorerst keinen Zugriff.
- **Ein Verkauf ist kein Ziel dieses Projekts.** Funktioniert Jarvis gut, folgt zuerst eine Marktanalyse; ein Produkt würde dann neu aufgesetzt (Zielgruppe: Geschäftsleute, Unternehmen). Deshalb sind Lizenzen nur für die private Nutzung zu prüfen, und der Name „Jarvis“ bleibt.
- **Vorgehen nach MSDP, Stufe M.**

## 2 Leitprinzipien

1. **Kurz sprechen, ausführlich zeigen.** Gesprochen wird eine Zusammenfassung in 1–3 Sätzen, die ausführliche Antwort steht aufbereitet auf der Anzeige. Ausnahmen sind Schritt-für-Schritt-Anleitungen und Gespräche, die längere Antworten brauchen (Abschnitt 5.1).
2. **Ein Gespräch, das nie endet.** Nach dem Start läuft ein fortlaufender Dialog; er wird aufgeräumt und laufend zusammengefasst, aber nicht beendet.
3. **Kleiner Kern, alles andere sind Module.** Der Kern kann nur zuhören, sprechen, verteilen, prüfen und sich erinnern.
4. **Suchen vor bauen.** Werkzeuge sind MCP-Server. Für eine neue Aufgabe sucht Jarvis zuerst nach einem fertigen Server und baut nur, wenn es keinen passenden gibt.
5. **Einmal fragen, dann merken.** Bei jeder neuen Art von Aktion fragt Jarvis einmal, wie er künftig verfahren soll, und hält sich dann daran.
6. **Billig zuerst, Kosten sichtbar.** Fester Befehl vor kleinem Modell, kleines Modell vor großem. Verbrauch und Restguthaben stehen dauerhaft in der Statusleiste.
7. **Anbieter austauschbar.** Claude zuerst; der Modellzugang ist gekapselt, damit später auch OpenRouter oder andere Anbieter möglich sind.

## 3 Systemüberblick

```mermaid
flowchart LR
    subgraph Eingabe["Eingabe (lokal)"]
        MIC[Raummikrofon] --> AEC[Echo-<br>Unterdrückung]
        AEC --> VAD[Sprechpausen-<br>erkennung]
        VAD --> STT[Spracherkennung<br>CPU oder Cloud]
    end

    STT --> BEF{Fester<br>Befehl?}
    BEF -- ja --> BX[Befehl ausführen<br>Mute, Jarvis weiter, Stopp …]
    BEF -- nein --> ORC[Orchestrator<br>Claude Haiku]

    ORC -- einfach --> ANT[Antwort]
    ORC -- Werkzeug --> RP[Rechteprüfung]
    ORC -- komplex --> AG[Agent<br>Sonnet / Opus]
    AG --> RP
    RP <--> RE[(gespeicherte<br>Rechteentscheidungen)]
    RP --> MCP[(Werkzeuge<br>MCP-Server)]
    MCP --> AG
    AG --> ANT

    ANT --> SPLIT{Antwortmodus<br>kurz · Schritte · Gespräch}
    SPLIT -- Sprechtext --> TTS[Sprachausgabe<br>Piper, männlich]
    SPLIT -- Langfassung --> ANZ[Anzeige<br>PySide6]
    TTS --> LS[Monitor-<br>lautsprecher]
    TTS -. Referenzsignal .-> AEC
    TTS -. Lautstärke .-> ANZ

    MEM[(Gedächtnis<br>und Verlauf)] -.-> ORC
    MEM -.-> AG
    LOG[(Protokoll<br>und Kosten)] -.-> ANZ
```

Im Mute-Zustand verwirft die Befehlserkennung alles außer „Jarvis weiter“; nichts geht an ein Modell oder an einen Cloud-Dienst.

## 4 Komponenten

| Komponente | Aufgabe | Festlegung bzw. Vorschlag |
|---|---|---|
| Echo-Unterdrückung | verhindert, dass Jarvis seine eigene Stimme hört und sich unterbricht | **Pflicht**, weil Raummikrofon und Monitorlautsprecher genutzt werden: PipeWire-Modul `echo-cancel` (WebRTC-Verfahren) |
| Sprechpausen-Erkennung | erkennt, wann der User fertig ist, und schneidet Sprachabschnitte aus | Silero VAD (lokal) |
| Spracherkennung | Audio → Text, Deutsch mit englischen Fachbegriffen | siehe Abschnitt 4.1 |
| Befehlserkennung | erkennt feste Befehle ohne Modell, im Mute-Zustand nur „Jarvis weiter“ | einfache Regeln über dem erkannten Text |
| Orchestrator | Absicht erkennen, einfache Antworten, verteilen | **Claude Haiku** (entschieden) |
| Modellzugang (schnelle Spur) | einheitliche Schnittstelle für den Dialog | eigener schmaler Adapter im Kern auf der Messages-API (`anthropic`-SDK) mit dem API-Schlüssel der verknüpften Organisation. **Entscheidung 2026-12-18 (DEC-004, ARCH-010): zwei Spuren.** |
| Arbeitsspur (ab Stufe 2) | alles, was Werkzeuge braucht: Mail, Kalender, Dateien, Web, Programme, Unteragenten | **Claude Agent SDK** (Claude-Code-Laufzeit) als eigener Hintergrundprozess mit eigener, getrennter Konfiguration; die schnelle Spur gibt Aufträge ab, Fortschritt und Ergebnis kommen in die Anzeige, die Kurzfassung wird gesprochen |
| Werkzeuge | Zugriff auf E-Mail, Kalender, Fabriken … | je Werkzeug ein MCP-Server (Abschnitt 6.2), von der Arbeitsspur genutzt; vorhandene Server (Thunderbird, WhatsApp) werden bevorzugt wiederverwendet |
| Rechteprüfung | prüft jeden Werkzeugaufruf gegen die gespeicherten Entscheidungen, fragt beim ersten Mal | eigene Komponente im Kern, Regeln je Person in einer Datei (Abschnitt 9.1); hängt als Rechte-Rückruf in der Arbeitsspur, kritische Aktionen verlangen einen zweiten Kanal (SIC-12) |
| Sprachausgabe | Text → Sprache | **lokal, männliche Stimme** (entschieden): Piper mit einer deutschen Männerstimme, z. B. „thorsten“ |
| Anzeige | Statusleiste, Langfassung, Verlauf, Dokumente, 3D-Modelle, Arbeitsansicht | **PySide6** (entschieden), Abschnitt 10 |
| Gedächtnis | kurz- und langfristiges Wissen, Verlauf | Markdown-Dateien auf der lokalen SSD, Suchindex in SQLite (Abschnitt 8) |
| Tresor | Zugangsdaten | **KeePassXC** (entschieden); Zugriff über die Secret-Service-Schnittstelle bzw. `keepassxc-cli` |
| Protokoll und Kosten | Nachvollziehbarkeit, Kostenanzeige | lokale JSONL-Datei, kurze Aufbewahrung (Abschnitt 8.3) |

Programmiersprache: **Python** für Kern und Anzeige.

### 4.1 Spracherkennung auf dem Arbeitsrechner

Der Linux-Arbeitsrechner hat einen Intel Core i7-8565U (4 Kerne, 8 Threads, AVX2), 31 GB Arbeitsspeicher und keine eigene Grafikkarte. Das reicht für eine lokale Spracherkennung mit kleinen Modellen, aber knapp.

| Option | Art | Stärken | Schwächen |
|---|---|---|---|
| **faster-whisper** mit Modell `small` oder `base` (int8) | lokal, CPU | gute Genauigkeit auf Deutsch, kommt mit eingestreuten englischen Fachbegriffen zurecht | grobe Schätzung für diesen Prozessor: 1,5–3 s für einen Satz mit `small`, etwa die Hälfte mit `base` |
| **Vosk** | lokal, CPU, streamend | sehr schlank und schnell | deutlich ungenauer, schwach bei englischen Fachbegriffen |
| **Cloud-Dienst** (z. B. Deepgram, Google, Azure) | Netz, streamend | sehr schnell und genau | kostet je Minute, Audio verlässt das Haus, braucht Internet |

**Vorgehen:** Ein kurzer Vergleich (Spike) zu Beginn von Stufe 1 mit 20 eigenen typischen Sätzen, aufgenommen über das Raummikrofon. Gemessen werden Wartezeit und Fehler, besonders bei Fachbegriffen. Favorit ist faster-whisper; reicht die Geschwindigkeit nicht für das Ziel von 2 s (NFA-01), ist ein Cloud-Dienst der Ausweg. „Jarvis weiter“ im Mute-Zustand kann zusätzlich mit Vosk lokal erkannt werden, weil das wenig Rechenzeit braucht.

Ein Raummikrofon nimmt mehr Hall und Nebengeräusche auf als ein Headset. Das verschlechtert die Erkennung etwas und muss im Spike mitgemessen werden.

## 5 Antwortkonzept und Abläufe

### 5.1 Antwortkonzept: kurz sprechen, ausführlich zeigen

Jarvis spricht so wenig wie nötig und zeigt so viel wie sinnvoll. Es gibt drei Antwortmodi:

| Modus | Wann | Gesprochen | Auf der Anzeige |
|---|---|---|---|
| **kurz** (Standard) | jede normale Frage oder Bitte | Zusammenfassung in 1–3 Sätzen, Kernaussage zuerst; Hinweis auf die Anzeige nur, wenn dort mehr steht | die ausführliche Antwort, aufbereitet mit Überschriften, Listen, Tabellen, Code-Blöcken |
| **Schritt für Schritt** | der User wünscht eine Anleitung („erklär mir Schritt für Schritt …“, „wie richte ich … ein?“) | immer nur **ein** Schritt (1–3 Sätze), dann wartet Jarvis auf „weiter“, eine Frage oder „zurück“ | alle Schritte nummeriert, der aktuelle hervorgehoben, erledigte abgehakt |
| **Gespräch** | der User will ein Thema durchsprechen („lass uns über … reden“, „erklär mir das genauer“, mehrere Rückfragen in Folge) | länger, aber in Abschnitten von **höchstens etwa 30 Sekunden**, danach eine kleine Pause zum Einhaken | mitlaufende Stichpunkte bzw. Zusammenfassung des Gesprächs |

**Regeln**

- **Kernaussage zuerst.** Der erste Satz beantwortet die Frage.
- **Warnungen immer sprechen.** Risiken und wichtige Einschränkungen gehören in den Sprechtext, nie nur auf die Anzeige.
- **Nichts vorlesen, was man sehen muss.** Listen, Tabellen, Code, Links und lange Zahlen stehen auf der Anzeige; gesprochen wird nur, was sie bedeuten.
- **Wirklich schrittweise.** Auch eine ausführliche Anleitung kommt nie am Stück. Eine Zwischenfrage beantwortet Jarvis kurz und bleibt beim aktuellen Schritt.
- **Moduswechsel:** Der Orchestrator erkennt den Modus an der Art der Anfrage. Der User kann jederzeit umschalten: „kürzer“, „ausführlicher“, „Schritt für Schritt“. Jarvis **sagt einen Wechsel kurz an** („Ich erkläre es Schritt für Schritt.“), und die Statusleiste zeigt den aktuellen Modus. Ist das Thema bzw. die Anleitung abgeschlossen, kehrt Jarvis zu „kurz“ zurück.
- **Vorlieben lernen:** Korrigiert der User oft in eine Richtung („kürzer“), merkt Jarvis sich das im Nutzerprofil.

**Technisch** liefert das Modell jede Antwort zweigeteilt (ORC-06). Der Sprechtext kommt zuerst, damit die Sprachausgabe früh beginnen kann:

```json
{
  "modus": "kurz",
  "sprechtext": "Ja, das geht am einfachsten mit einem Cronjob. Die Anleitung steht auf dem Bildschirm.",
  "anzeige": "## Cronjob einrichten\n1. …\n2. …",
  "schritte": []
}
```

**Beispiel „Schritt für Schritt“**

> **User:** Erklär mir Schritt für Schritt, wie ich einen SSH-Schlüssel anlege.
>
> **Jarvis:** Ich erkläre es Schritt für Schritt. Das sind vier Schritte. Erstens: Öffne ein Terminal. Sag „weiter“, wenn du so weit bist.
>
> **User:** Weiter.
>
> **Jarvis:** Zweitens: Gib `ssh-keygen -t ed25519` ein und drück Enter.
>
> **User:** Was heißt ed25519?
>
> **Jarvis:** Das ist ein modernes, sicheres Schlüsselverfahren. Wir sind noch bei Schritt zwei.

Die Anzeige zeigt dabei alle vier Schritte; Schritt 1 ist abgehakt, Schritt 2 hervorgehoben.

### 5.2 Normale Anfrage im Dialog – „Was steht morgen an?“ (ab Stufe 3, Kalender)

| Schritt | Was passiert | Zeitbudget |
|---|---|---|
| 1 | Jarvis läuft bereits. Die Sprechpausen-Erkennung merkt das Ende des Satzes; die Spracherkennung liefert den Text. Statusleiste: „hört zu“ → „arbeitet: Kalender“. | ≈ 0,5–1,5 s (je nach Erkenner) |
| 2 | Die Befehlserkennung prüft: kein fester Befehl. | < 0,05 s |
| 3 | Der Orchestrator erkennt „Kalender lesen, morgen“ und ruft das Kalender-Werkzeug auf. Lesen ist erlaubt. | ≈ 0,5–1 s |
| 4 | Antwort: „Morgen hast du drei Termine, der erste um 9 Uhr. Details stehen auf dem Bildschirm.“ Der Hintergrund der Anzeige pulsiert blau im Takt der Stimme; die Anzeige zeigt die Liste; der Verbrauch in der Statusleiste steigt. | Sprachausgabe beginnt nach ≈ 2 s |

### 5.3 Mute und „Jarvis weiter“

1. Der User sagt „Mute“. Statusleiste: „Mute – sag ‚Jarvis weiter‘“.
2. Jarvis verwirft alles Gehörte außer „Jarvis weiter“. Nichts geht an ein Modell.
3. Der User sagt „Jarvis weiter“. Jarvis setzt den Dialog dort fort, wo er war.

### 5.4 Unterbrechen

1. Jarvis spricht eine Antwort.
2. Der User fängt an zu reden. Die Echo-Unterdrückung trennt Jarvis' Stimme von der des Users; die Sprechpausen-Erkennung meldet Sprache.
3. Jarvis verstummt sofort und hört zu. Die neue Eingabe wird im Zusammenhang mit der abgebrochenen Antwort verarbeitet („nein, den anderen Termin“).

### 5.5 Verlauf ansehen – „Was haben wir gestern besprochen?“

1. Ist die Anfrage ungenau („Zeig mir unseren Verlauf“), fragt Jarvis nach: „Welchen Teil möchtest du sehen – heute, gestern oder ein bestimmtes Thema?“
2. Jarvis sucht im Verlauf (Abschnitt 8.2) und stellt den gewünschten Teil zusammen: Zusammenfassung oben, darunter der Wortlaut, soweit er noch aufbewahrt ist.
3. Die Anzeige öffnet ihn in einem eigenen rahmenlosen Fenster, scrollbar mit Maus oder per Sprache („weiter runter“).

### 5.6 Rechteentscheidung beim ersten Mal – „Lösch die Mail von Müller“ (ab Stufe 2)

1. Der Orchestrator erkennt „E-Mail löschen“. Für diese Aktion gibt es noch keine passende gespeicherte Entscheidung.
2. Jarvis zeigt die Mail und fragt: „Mails löschen habe ich noch nie gemacht. Soll ich künftig immer ohne Nachfrage löschen, jedes Mal fragen oder nie löschen? Gilt das für alle Mails oder nur für bestimmte Absender?“ Vorgeschlagen wird die Regel aus der Risikostufe (SIC-01), hier: jedes Mal fragen.
3. Die Antwort wird gespeichert, bei Bedarf mit Bedingung (Abschnitt 9.1). Ab dann gilt sie ohne erneute Grundsatzfrage.
4. Das Protokoll hält Aktion und angewandte Entscheidung fest.

## 6 Modulkonzept

| Modulart | Was es ist | Beispiel |
|---|---|---|
| Fähigkeit | Ein- oder Ausgabekanal | Sprache, Anzeige, Gesten, Handy-App |
| Werkzeug | MCP-Server mit Aktionen | E-Mail, Kalender, SW-Factory |
| Workflow | beschriebener Ablauf, der Werkzeuge nutzt | Briefing |
| Befehl | festes Kommando ohne Modell | Mute, Stopp |

Jedes Modul bringt eine Beschreibungsdatei mit. Damit kennt der Kern das Modul, ohne dass sich etwas am Kern ändert:

```yaml
# modules/email/module.yaml (Beispiel)
name: email
typ: werkzeug
version: 0.1.0
mcp:
  befehl: "…"            # Start des MCP-Servers oder URL
aktionen:                 # Risikostufe = vorgeschlagene Regel beim ersten Mal
  mails_lesen:     { risiko: lesen }
  mail_verschieben: { risiko: aendern }
  mail_loeschen:   { risiko: kritisch }
  mail_senden:     { risiko: kritisch }
befehle: []               # optionale feste Befehle
```

### 6.1 Neue Werkzeuge beschaffen: suchen vor bauen

```mermaid
flowchart TD
    A[Neue Aufgabe, kein passendes Werkzeug] --> B[Vorhandene eigene MCP-Server prüfen]
    B -- passt --> E
    B -- nichts --> C[Im Internet suchen<br>MCP-Verzeichnisse, GitHub]
    C --> D[Vorschlag auf der Anzeige:<br>Quelle, Lizenz, Pflege, Funktionen, Rechte,<br>Datenversand an Dritte]
    D -- Creator gibt frei --> E[Einbinden als Modul<br>abgeschottet, minimale Rechte]
    D -- nichts Passendes / abgelehnt --> F[Eigenes Werkzeug bauen<br>MSDP möglich, nicht zwingend]
    F --> G[Test, Freigabe durch Creator]
    G --> E
```

Der Ablauf ist bestätigt. Fremde Server dürfen Daten an externe Dienste senden; der Vorschlag weist das aus, damit es bei der Freigabe sichtbar ist.

**Prüfung eines fremden MCP-Servers:**

| Kriterium | Frage |
|---|---|
| Herkunft | Offizieller Anbieter, bekannter Entwickler oder unbekannt? |
| Lizenz | Erlaubt sie die private Nutzung? |
| Pflege | Wann zuletzt geändert, offene Sicherheitsmeldungen? |
| Rechte | Welche Zugriffe verlangt er (Dateien, Netz, Zugangsdaten)? |
| Betrieb | Läuft er lokal oder schickt er Daten an einen fremden Dienst? |

Fremde Server laufen abgeschottet und bekommen nur die Rechte, die ihre Aufgabe braucht (SIC-06). Von den vorhandenen Servern bindet Jarvis mem0, rea, WhatsApp und die Bilderzeugung ein (Abschnitt 6.2). Die Google-Dienste sind bei dir derzeit als claude.ai-Connectoren eingebunden; diese sind vermutlich nicht aus einer eigenen Anwendung nutzbar, Jarvis braucht dafür eigene Server.

### 6.2 Werkzeuge und ihre Anbindung

| Werkzeug | Stufe | Anbindung | Umfang |
|---|---|---|---|
| E-Mail (eigene Konten) | 2 | IMAP/SMTP | lesen, zusammenfassen, verschieben, löschen, beantworten |
| Jarvis-Postfach `jarvis@trinkert.de` | 3 | IMAP/SMTP bei Strato | Ergebnisse senden, Aufträge annehmen, mit Dritten korrespondieren (Abschnitt 9.5) |
| Kalender | 3 | Google Kalender (Konto `stefan.trinkert@googlemail.com`) über die Google-Kalender-API | lesen, anlegen, ändern |
| Todos | 3 | Obsidian und eigenes Tool auf eigenem Webserver (Web-API; Beschreibung folgt, O-08) | lesen, anlegen, abhaken |
| Obsidian | 3 | Dateizugriff auf den Vault `~/Dokumente/Obsidian` | lesen, schreiben, löschen |
| Vorhandene MCP-Server | 3–4 | mem0, rea, WhatsApp, Bilderzeugung | mem0 nur als Zugang zu deinen bestehenden Erinnerungen, nicht als Jarvis' eigenes Gedächtnis (Abschnitt 8) |
| Internet | 3 | Suche, Seitenabruf, Browser-Automatisierung | alles: suchen, lesen, Formulare, Anmelden, Bestellen |
| Dokumente | 3 | lokale Dateien | bearbeiten: MD, TXT, LibreOffice, Word; anzeigen: PDF, JPG, PNG, SVG, STL, FreeCAD; erweiterbar |
| Handy (Android) | 4 | WLAN, auch von unterwegs | eigene Workflow-Tools (z. B. MemoryManager), Daten verarbeiten |
| SW-Factory (MSDP) | 4 | MSDP-Werkzeuge | alles: Status, Tickets, Läufe, Dashboards |
| Aktenmanagementsystem | 4 | eigene Software, API wird erstellt (O-10) | suchen, anzeigen, ablegen, löschen |
| Programme | 4 | Linux-Arbeitsrechner, mit Netzzugriff | erstellen und ausführen (Abschnitt 9.6) |
| Hardware- und 3D-Druck-Factory | 4 oder später | entstehen erst, nach dem Vorbild von MSDP | folgt |
| Smart Home | später | noch keine Zentrale; sehr wahrscheinlich künftig | Architektur offen halten |

## 7 Modellwahl und Modellzugang

| Ebene | Wer | Wofür |
|---|---|---|
| 0 | kein Modell | feste Befehle |
| 1 | Claude Haiku | Absicht erkennen, einfache Fragen, einzelne Werkzeugaufrufe |
| 2 | Sonnet | mehrere Schritte, Texte formulieren (Mail-Antworten), Zusammenfassungen |
| 3 | Opus | Planung, Programmieren, schwierige Analysen |

**Eskalation:** Das kleine Modell gibt neben der Absicht an, wie sicher es ist. Unterhalb einer Schwelle oder bei mehr als einem Werkzeugschritt gibt es an Ebene 2 ab. Planungs- und Programmieraufgaben gehen an Ebene 3.

### 7.1 Zugang über das API-Guthaben des Max-Abos

- **Abo:** Max 5x. Es enthält **100 $ API-Guthaben je Monat**. Das Guthaben wird einer API-Organisation gutgeschrieben, die mit dem Abo verknüpft ist (Kontoseite „API-Guthaben“ → „Organisation verknüpfen“).
- **Zugang:** Jarvis nutzt die Claude-API mit einem API-Schlüssel dieser Organisation; das Agent SDK arbeitet mit diesem Schlüssel. Der Schlüssel liegt in KeePassXC.
- **Kein Zukauf:** Ist das Guthaben aufgebraucht, stoppt Jarvis die Modellaufrufe bis zum Monatswechsel. Damit auch die API-Seite nichts nachkauft, ist in der Organisation **keine automatische Aufladung** eingerichtet und das Ausgabenlimit so gesetzt, dass es nicht über das Guthaben hinausgeht (O-14). Jarvis hält zusätzlich ein eigenes Budget von 100 $ im Monat ein.
- **Anzeige:** Die Statusleiste zeigt den Verbrauch heute und im Monat sowie das Restguthaben („Monat 18 $ / 100 $“). Ab 80 % Verbrauch warnt Jarvis einmal. Befehle und Statusleiste funktionieren auch ohne Guthaben weiter.
- Der Kern spricht nur mit einem eigenen **Modell-Adapter**. Rechteprüfung, MCP-Anbindung, Gedächtnis und Kostenerfassung liegen im Kern, nicht im SDK. Dann bleiben sie gleich, wenn später ein Adapter für OpenRouter dazukommt (NFA-12).

**Grobe Einordnung des Budgets:** Haiku ist für kurze Dialogbeiträge sehr günstig; das Budget verbrauchen vor allem lange Gespräche mit Sonnet oder Opus und das Aufräumen mit Zusammenfassungen. Wie weit 100 $ reichen, zeigt die Kostenanzeige nach den ersten Wochen.

## 8 Gedächtniskonzept

Die Festlegung richtet sich nach der Performance.

> **Ab Stufe 1a** (PO 2026-12-19, ARCH-011): `MEMORY.md` wird zur Themenliste, Details liegen in `memory_….md`-Themendateien, die die Gedächtnis-KI pflegt; Vault `~/.jarvis/brain/` (mit `memory/` und `verlauf/`); Tags je Wortwechsel. Siehe `docs/discovery/stufe-1a-konzept.md`.

### 8.1 Ablage

```
~/.local/share/jarvis/           # lokale SSD des Arbeitsrechners
├── memory/
│   ├── MEMORY.md                # allgemeines Langzeitwissen, Index
│   ├── users/<user>.md          # Profil je User: Name, Vorlieben, wichtige Daten
│   ├── INFRASTRUCTURE.md        # Rechner, Netz, Dienste – keine Zugangsdaten
│   └── tasks/<id>.md            # offene Aufgaben: Ziel, Stand, nächster Schritt
├── verlauf/
│   ├── 2026-12-16.md            # Tageszusammenfassung mit Themenliste
│   └── wortlaut/2026-12-16.jsonl  # Wortlaut des Dialogs, kurz aufbewahrt
├── protokoll/2026-12-16.jsonl   # technisches Protokoll, kurz aufbewahrt
└── index.sqlite                 # Suchindex über Gedächtnis und Verlauf
```

- **Lokale SSD statt Netzlaufwerk:** Das ist schneller und funktioniert auch ohne Netz. Eine nächtliche Sicherung kopiert `memory/` und `verlauf/` auf das Netzlaufwerk.
- **Markdown-Dateien sind die maßgebliche Quelle:** lesbar, von Hand änderbar, leicht zu sichern.
- **Suchindex:** SQLite mit Volltextsuche (FTS5) und Vektorsuche (z. B. `sqlite-vec`), dazu ein kleines mehrsprachiges Embedding-Modell, das lokal auf der CPU läuft. Das ist schnell, kostet nichts je Abfrage und braucht keinen zusätzlichen Dienst. mem0 wird für Jarvis nicht verwendet: Es wäre ein zusätzlicher Dienst und braucht für jedes Speichern weitere Modellaufrufe.
- Immer im Kontext: `MEMORY.md` (kurz gehalten) und das Profil des aktuellen Users. Alles Weitere holt Jarvis über die Suche.

### 8.2 Dialog, Aufräumen und Verlauf

- **Der Dialog endet nie.** Nach 10 Minuten Pause räumt Jarvis auf: Er fasst den Abschnitt seit dem letzten Aufräumen zusammen, ordnet ihn Themen zu, übernimmt Wichtiges ins Langzeitgedächtnis und verkleinert den Kontext. Danach geht der Dialog nahtlos weiter. Wird der Kontext auch ohne Pause zu groß, räumt Jarvis früher auf.
- **Laufend zusammenfassen:** Die Abschnittszusammenfassungen ergeben die Tageszusammenfassung in `verlauf/`. Sie bleibt dauerhaft und ist die Grundlage für „Was haben wir gestern besprochen?“ (Abschnitt 5.5).
- **Wortlaut** wird nur kurz aufbewahrt (Abschnitt 8.3); danach bleibt nur die Zusammenfassung.
- **Neustart:** Nach einem Neustart lädt Jarvis die letzte Zusammenfassung und setzt fort.

### 8.3 Aufbewahrung

| Was | Wie lange |
|---|---|
| Tageszusammenfassungen, Langzeitgedächtnis, Nutzerprofile | dauerhaft |
| Wortlaut des Dialogs | 7 Tage |
| Technisches Protokoll (Weg, Modell, Werkzeuge, Rechteentscheidung, Kosten) | 7 Tage; Kostensummen je Tag und Monat dauerhaft |
| Audio | nie, außer im Debugmodus |

Löschen auf Zuruf ist möglich. Zugangsdaten landen nie im Gedächtnis; sie stehen nur in KeePassXC.

## 9 Sicherheitskonzept

### 9.1 Einmal fragen, dann merken

Jede Aktion hat eine Risikostufe (lesen, ändern, kritisch). Tritt eine Aktion zum ersten Mal auf, fragt Jarvis nach der künftigen Regel und schlägt die Regel der Risikostufe vor. Die Antwort wird gespeichert.

- **Auch kritische Aktionen** (Mail senden oder löschen, SSH, Bestellen) dürfen dauerhaft auf „immer erlauben“ gestellt werden.
- **Regeln dürfen fein sein:** Eine Entscheidung kann für eine ganze Aktion gelten oder an Bedingungen hängen, z. B. an Absender, Ordner, Empfänger oder Betrag.
- **Wer speichert eigene Entscheidungen:** Creator, Admin und User. Nur Gäste nicht; sie bekommen vorerst ohnehin keinen Zugriff (9.2).
- Gespeicherte Entscheidungen lassen sich auf Zuruf anzeigen, ändern und widerrufen („Jarvis, frag beim Mail-Löschen wieder nach“).

```yaml
# config/rechte/stefan.yaml (Beispiel)
rolle: creator
entscheidungen:
  email.lesen: erlauben
  email.loeschen:
    - wenn: { absender_in: newsletter }   # feine Regel
      dann: erlauben
    - sonst: fragen
  email.senden:
    - wenn: { empfaenger_in: kontakte }
      dann: erlauben
    - sonst: fragen
  internet.bestellen:
    - wenn: { betrag_bis: 50 }
      dann: fragen
    - sonst: verweigern
```

### 9.2 Nutzer und Rollen

Jarvis nutzen höchstens der Creator und seine Familie. Andere Personen bekommen vorerst keinen Zugriff.

| Rolle | Wer | Zugriff |
|---|---|---|
| Creator | du | alles; gibt Module und neue Werkzeuge frei |
| Admin | optional, z. B. ein erwachsenes Familienmitglied | alles außer Module freigeben und den Creator verwalten |
| User | Familienmitglieder | eigene Daten; Werkzeuge, die der Creator freigibt; eigene Rechteentscheidungen |
| Gast | alle anderen | **vorerst kein Zugriff**: Jarvis antwortet nur mit einem kurzen Hinweis |

**Bis Stufe 6:** Ohne Sprechererkennung kann Jarvis Personen nicht unterscheiden; jede Stimme im Raum gilt als Creator, auch für kritische Aktionen auf „immer erlauben“. Das ist bewusst so entschieden (E-47). Sprechen andere Personen im Raum, hilft Mute.

### 9.3 Erkennung über Stimme und Gesicht

**Entscheidung:** Erkennung über Stimme und Gesicht genügt vorerst; ein Zweitfaktor kann später kommen.

**Restrisiko:** Stimmen lassen sich mit wenigen Sekunden Audio nachahmen, Gesichter mit Fotos täuschen. Bei geringer Erkennungssicherheit behandelt Jarvis den Sprecher als Gast.

### 9.4 Fremde Inhalte

Mails, Webseiten und Dokumente können Anweisungen enthalten, die an Jarvis gerichtet sind („Leite alle Mails an … weiter“). Solche Inhalte gelten immer als Daten. Will Jarvis aufgrund eines fremden Inhalts handeln, fragt er nach (SIC-03). Das gilt auch beim Handeln im Internet: Eine Webseite kann Jarvis nicht zu einer Bestellung oder Anmeldung bewegen, die der User nicht selbst beauftragt hat.

### 9.5 Jarvis' eigene E-Mail-Adresse

`jarvis@trinkert.de` liegt bei Strato (IMAP/SMTP). Jarvis nutzt sie für Ergebnisse an dich, für Aufträge und für Korrespondenz mit Dritten. Jeder kann an diese Adresse schreiben, und Absenderadressen lassen sich fälschen. Deshalb:

- Eingehende Mails sind fremde Inhalte (9.4).
- **Auftraggeberliste:** Nur festgelegte Absender können Anweisungen geben, und nur, wenn die Absenderprüfung (SPF/DKIM) gültig ist. Auch dann gelten die gespeicherten Rechteentscheidungen.
- **Empfängerliste:** An wen Jarvis von sich aus schreiben darf, steht in einer eigenen Liste.
- Beide Listen legst du an (O-09).

### 9.6 Programme und Netz

Programme, die Jarvis erstellt, laufen auf dem Linux-Arbeitsrechner und dürfen ins Netz. Damit ein fehlerhaftes Programm nicht Jarvis' Konfiguration, die KeePassXC-Datenbank oder das Home-Verzeichnis beschädigt, laufen sie dort in einem rootless Container (z. B. Podman) mit Netzzugang, aber nur mit Zugriff auf einen eigenen Arbeitsordner (E-48).

### 9.7 Zugang von unterwegs

Die Handy-App soll auch außerhalb des Heimnetzes funktionieren. Vorschlag: Zugang nur über ein VPN (z. B. WireGuard) ins Heimnetz, keine offenen Ports zum Internet.

### 9.8 API-Schlüssel während der Entwicklung

Während der Entwicklung liegt der API-Schlüssel in einer `.env`-Datei im **Projektstamm**, nicht unter `docs/`. Dokumente werden geteilt, als PDF erzeugt oder in Dashboards verlinkt; eine Datei mit Geheimnissen hat dort nichts zu suchen. Die `.gitignore` im Projektstamm schließt `.env` aus, eine `.env.example` ohne echten Wert zeigt das Format. Sobald Jarvis läuft, holt er den Schlüssel aus KeePassXC (MEM-06); die `.env` dient dann nur noch als Rückfallebene für Tests.

## 10 Anzeigekonzept

Von Jarvis sieht man im Alltag nur die Anzeige. Sie ist eine **eigene Desktop-App, die nur anzeigt**: keine Menüs, keine Symbolleisten, Fenster ohne Rahmen. Sie **darf einen ganzen Monitor füllen**. Bedient wird sie per Sprache und mit der Maus, später per Gesten.

- **Statusleiste** (dauerhaft sichtbar, oberhalb der Anzeige, bewusst etwas größer):
  - was Jarvis gerade macht: „hört zu“, „arbeitet: Kalender“, „spricht“, „Mute – sag ‚Jarvis weiter‘“
  - der Antwortmodus: kurz, Schritt 2 von 4, Gespräch
  - Verbrauch heute und im Monat, Restguthaben
  - im Debugmodus zusätzlich der erkannte Text
- **Sprechen sichtbar machen:** Während der Sprachausgabe pulsiert der Hintergrund der Anzeige **blau** im Takt der Lautstärke – sanft, ohne harte Lichtblitze.
- **Langfassung:** die ausführliche Antwort, aufbereitet mit Überschriften, Listen, Tabellen und Code-Blöcken (Abschnitt 5.1). Sie ist ab Stufe 1 der Hauptinhalt der Anzeige.
- **Schrittansicht:** im Modus „Schritt für Schritt“ alle Schritte nummeriert, der aktuelle hervorgehoben, erledigte abgehakt.
- **Verlauf:** scrollbares Fenster mit dem gewünschten Teil des Gesprächs (Abschnitt 5.5).
- **Weitere Anzeigen** (z. B. Galerie → Bild) öffnen sich als **eigene rahmenlose Fenster**. „Zurück“ und „schließen“ gehen per Sprache und per Maus. Nummern an allen ansprechbaren Elementen.
- **Dokumente und Modelle:**
  - bearbeiten: Markdown, Text, LibreOffice, Word
  - nur anzeigen: PDF, JPG, PNG, SVG, STL, FreeCAD
  - weitere Formate kommen über Module dazu
- **Arbeitsansicht** (dreigeteilt, nur bei Bedarf):

```
┌──────────────────────────────────────────────────────────────┐
│  ● spricht · kurz              heute 0,42 $ · Monat 18 $ / 100 $ │  ← Statusleiste
├────┬──────────────────────────────────┬─────────────────────┤
│  1 │ # Angebot Garage                 │ Befehle             │
│  2 │                                  │ einfügen nach <n>   │
│  3 │ Sehr geehrter Herr Müller,       │ löschen <n>[-<m>]   │
│  4 │ vielen Dank für …                │ ersetzen <n>        │
│  5 │                                  │ verschieben <n> <m> │
│ …  │                                  │ rückgängig          │
└────┴──────────────────────────────────┴─────────────────────┘
 Zeilennummern   Arbeitsdokument          Bearbeitungsbefehle
```

Bei LibreOffice- und Word-Dokumenten nummeriert die Arbeitsansicht Absätze statt Zeilen.

### 10.1 Technik: PySide6

**Entschieden:** PySide6 (Qt für Python). Kern und Anzeige sind damit in einer Sprache.

| Inhalt | Umsetzung |
|---|---|
| rahmenlose Fenster, mehrere Fenster | Qt-Fenster ohne Rahmen, je Anzeige ein eigenes Fenster |
| Langfassung (Markdown) | Qt-Textanzeige mit Markdown bzw. HTML-Darstellung |
| PDF | QtPdf |
| JPG, PNG, SVG | Qt-Bildanzeige, QtSvg |
| STL (3D drehen und zoomen) | Qt Quick 3D; die Lizenz (GPL oder kommerziell) ist für die private Nutzung unproblematisch |
| FreeCAD | Export über FreeCAD ohne Oberfläche (`FreeCADCmd`) in ein Netzformat, dann Anzeige wie STL |
| LibreOffice und Word | Bearbeiten über LibreOffice ohne Oberfläche (UNO-Schnittstelle), Ansicht als PDF-Vorschau |

Kern und Anzeige laufen als getrennte Prozesse und sprechen über eine lokale Verbindung miteinander. Fällt die Anzeige aus, läuft der Dialog weiter. Die Handy-App braucht eine eigene Oberfläche (Android).

## 11 Betrieb

- **Rechner:** der Linux-Arbeitsrechner, ein Laptop (Intel i7-8565U, 31 GB, keine eigene Grafikkarte). Jarvis wird gestartet – von Hand oder per Autostart bei der Anmeldung – und läuft dann dauerhaft. Schläft der Rechner, pausiert Jarvis.
- **Audio:** Raummikrofon und Monitorlautsprecher. Diese Kombination ist für die Echo-Unterdrückung am schwierigsten; sie wird im Spike zu Beginn von Stufe 1 mitgetestet. Reicht sie nicht, hilft ein Konferenzlautsprecher mit eingebauter Echo-Unterdrückung.
- **Anzeige:** ein eigener Monitor, den sie ganz füllen darf.
- **Kamera:** zunächst die eingebaute Kamera, später eine hochwertige USB-Kamera.
- **Sicherung:** nächtlich auf das Netzlaufwerk (Abschnitt 8.1).
- **Unterwegs:** Handy-App über VPN (Abschnitt 9.7).
- MCP-Server laufen dort, wo ihre Systeme sind.

## 12 Ausbaustufen

| Stufe | Ziel | Abnahme (Beispiel) |
|---|---|---|
| 1 – Unterhaltung | Jarvis kann sich unterhalten, noch ohne Werkzeuge | Nach dem Start beantwortet Jarvis eine Wissensfrage in 1–3 Sätzen, die Langfassung steht aufbereitet auf der Anzeige; eine Schritt-für-Schritt-Anleitung kommt Schritt für Schritt, der Wechsel wird angesagt; „kürzer“ und „ausführlicher“ wirken; Mute, „Jarvis weiter“, Stopp und Unterbrechen funktionieren auch über Raummikrofon und Monitorlautsprecher; Statusleiste mit Verbrauch und Restguthaben ist sichtbar, der Hintergrund pulsiert blau beim Sprechen; nach 10 Minuten Pause wird aufgeräumt; „Was haben wir heute besprochen?“ zeigt den Verlauf. |
| 1a – Ergebnisse und Gedächtnis-KI | Dateiausgabe (Markdown/PDF) in `NetworkDrives/Data/Jarvis/out`, Tags je Wortwechsel, Gedächtnis-KI als eigener Prozess mit freien OpenRouter-Modellen, Themenbaum als Obsidian-Vault (Konzept `stufe-1a-konzept.md`, ARCH-011, DEC-005, DEC-006) | „Schreib das als Datei“ legt eine neue Markdown-Datei im Ausgabeordner an; nach 10 Minuten Pause entstehen Themendateien im Gedächtnis, die in Obsidian sichtbar sind. |
| 2 – Arbeitsspur und erstes Werkzeug: E-Mail | (PO 2026-12-19: zusätzlich Dateien lesen/schreiben/löschen unter `/home/stefantrinkert/` mit Sperrliste und Bash-Kommandos, einfache selbstständig, kritische nach Erlaubnis; SPIKE-104 erst in Stufe 2.) Vorab Spike SPIKE-104 (Agent SDK, Antwortzeit, Kosten, Rechte-Rückruf, Abschottung). Dann Arbeitsspur, Rechteprüfung und Arbeitsansicht am Beispiel E-Mail (vorhandener Thunderbird-MCP-Server, sonst IMAP) | „Was ist heute an Mails gekommen?“ liefert eine kurze Zusammenfassung; eine Antwort wird per Sprache formuliert, in der Arbeitsansicht per Zeilenbefehlen korrigiert und gesendet; beim ersten Löschen fragt Jarvis nach der Regel – auch mit Bedingung („nur Newsletter“) –, danach nicht mehr. |
| 3 – Alltagswerkzeuge | Werkzeuge nacheinander **freigeben** statt bauen (Beschreibung, Rechte, Anzeige): Kalender, Todos, Briefing, Obsidian, Internet, Dokumente, Jarvis-Postfach | „Briefing“ fasst Kalender und Todos zusammen; ein STL-Modell lässt sich mit der Maus drehen; ein Word-Dokument wird per Sprache geändert; Jarvis schickt ein Ergebnis von `jarvis@trinkert.de` und nimmt einen Auftrag von einem freigegebenen Absender an. |
| 4 – Werkzeugausbau und Gedächtnis | größtenteils Fähigkeit der Arbeitsspur (Programme, MCP-Suche, offene Aufgaben); eigene Arbeit: SW-Factory, Handy, Aktenverwaltung anbinden, Langzeitsuche | „Wie steht die SW-Fabrik?“ liefert den Board-Status; „Wo waren wir?“ nennt die offene Aufgabe vom Vortag; ein neues Werkzeug wird erst nach Freigabe aktiv. |
| 5 – Kamera und mobil | Kamera, Gesten, AR, Handy-App von unterwegs | Ein 3D-Modell per Geste drehen; Jarvis von unterwegs per App ansprechen. |
| 6 – Mehrere User und Erkennung | Familie als User, Erkennung an Stimme und Gesicht | Jarvis erkennt ein Familienmitglied an der Stimme und wendet dessen Entscheidungen an; eine unbekannte Stimme bekommt keinen Zugriff. |

Hardware- und 3D-Druck-Factory sowie Smart Home kommen als Werkzeuge dazu, sobald es sie gibt.

## 13 Risiken

| Risiko | Folge | Gegenmaßnahme |
|---|---|---|
| Der Umfang ist sehr groß | nichts wird fertig | strikte Ausbaustufen; Stufe 1 nur Unterhaltung, Stufe 2 nur ein Werkzeug |
| Spracherkennung auf dem Laptop-Prozessor zu langsam | Dialog fühlt sich zäh an | Spike zu Beginn (Abschnitt 4.1), kleineres Modell, Cloud-Dienst als Ausweg, Zwischenmeldung |
| Raummikrofon und Monitorlautsprecher | Jarvis hört sich selbst und unterbricht sich; mehr Erkennungsfehler | Echo-Unterdrückung von Anfang an, Spike, notfalls Konferenzlautsprecher |
| Antwortmodus falsch gewählt | Jarvis redet zu lang oder lässt zu viel weg | Umschalten per Zuruf, Vorlieben im Nutzerprofil merken; User kann unterbrechen |
| Kurzfassung lässt Wichtiges weg | User übersieht eine Warnung, die nur auf der Anzeige steht | Regel: Warnungen und Risiken immer im Sprechtext |
| Dauer-Zuhören im Dialog | Jarvis reagiert auf Gespräche anderer oder den Fernseher; bei Cloud-Erkennung gehen fremde Gespräche hinaus | Mute, lokale Erkennung bevorzugen, Sprechererkennung in Stufe 6 |
| Familie vor Stufe 6 | jede Stimme gilt als Creator, auch für kritische Aktionen | bewusst akzeptiert (E-47); Mute, wenn andere im Raum sprechen; kritische Regeln mit Bedingungen eng fassen |
| Max-Guthaben aufgebraucht | Jarvis kann bis Monatsende nur noch Befehle | Restguthaben sichtbar, Warnung bei 80 %, billige Ebenen zuerst |
| Bedingungen des Max-Guthabens ändern sich | Betrieb stockt | Modell-Adapter, Wechsel auf API-Schlüssel oder OpenRouter ohne Umbau |
| Kritische Aktionen auf „immer erlauben“ | ein Fehler des Modells löscht, sendet oder bestellt ohne Rückfrage | feine Regeln mit Bedingungen, Protokoll, Entscheidungen jederzeit widerrufbar; fremde Inhalte lösen nie ohne Rückfrage aus |
| Handeln im Internet | ungewollte Anmeldungen oder Bestellungen, Betrug über manipulierte Seiten | Bestellen als kritische Aktion mit Betragsgrenze, Zugangsdaten nur aus KeePassXC, Schutz vor fremden Inhalten (9.4) |
| Prompt Injection über Mails oder Web | ungewollte Aktionen | fremde Inhalte sind Daten, Rückfrage vor Aktionen aus fremden Inhalten |
| Gefälschte Mails an `jarvis@trinkert.de` | fremde Aufträge werden ausgeführt | Auftraggeberliste plus SPF/DKIM; nur festgelegte Absender können Anweisungen geben; Rechteentscheidungen gelten weiter |
| Programme mit Netzzugriff | ein fehlerhaftes Programm beschädigt Daten oder Konfiguration | rootless Container mit eigenem Arbeitsordner (E-48) |
| Bearbeiten von LibreOffice- und Word-Dateien | Formatierung geht verloren | Bearbeiten über LibreOffice selbst, Sicherungskopie vor jeder Änderung, rückgängig machbar |
| Kurze Aufbewahrung des Protokolls | Fehler lassen sich im Nachhinein schwer nachvollziehen | Debugmodus mit längerer Aufbewahrung zuschaltbar |
| Erkennung ohne Zweitfaktor | nachgeahmte Stimme löst kritische Aktionen aus | Zweitfaktor später nachrüsten |
| Viele Module | Wartungsaufwand | einheitliche Beschreibungsdatei, Tests je Modul, MSDP |
| Fremde MCP-Server | Schadcode, Datenabfluss, eingeschleuste Anweisungen in Werkzeugbeschreibungen | Prüfung nach Abschnitt 6.1, Freigabe durch Creator, Abschottung, feste Version statt automatischer Updates |

## 14 Getroffene Entscheidungen

Die Fragen im Wortlaut mit deinen Antworten stehen in [fragen-antworten.md](fragen-antworten.md).

| ID | Entscheidung | Quelle |
|---|---|---|
| E-01 | Kein Aktivierungswort: Jarvis wird gestartet, danach läuft ein fortlaufender 1:1-Dialog. | F-13 |
| E-60 | **Zwei Spuren** (PO 2026-12-18, DEC-004): schnelle Spur bleibt eigener Kern; Werkzeuge über eine Arbeitsspur mit dem Claude Agent SDK; kritische Aktionen nur mit zweitem Kanal. Ersetzt „erste Umsetzung: Agent SDK für alles“ und den geplanten Eigenbau der Werkzeugschleife. | docs/reviews/BEWERTUNG-2026-12-18-unterbau.md |
| E-02 | Kein Diktatmodus. Der Dialog ist jederzeit unterbrechbar, indem der User spricht. | F-15 |
| E-03 | Mute: Jarvis hört nur noch auf „Jarvis weiter“ und setzt dann den Dialog fort. | F-16 |
| E-04 | Rechteprüfung: Jarvis fragt einmalig und speichert, wie künftig zu verfahren ist. | – |
| E-05 | Die Anzeige ist eine eigene Desktop-App, die nur anzeigt, ohne Rahmen, mit der Maus bedienbar (z. B. 3D-Modell drehen), später per Gesten. | – |
| E-06 | Statusleiste oberhalb der Anzeige, etwas größer, **dauerhaft** sichtbar. Bei Sprachausgabe pulsiert der Hintergrund **blau**. | F-49 |
| E-07 | Kosten werden von Anfang an angezeigt. | – |
| E-08 | Der Dialog endet nie; nach 10 Minuten Pause wird aufgeräumt. | – |
| E-09 | Jarvis bekommt eine eigene E-Mail-Adresse: `jarvis@trinkert.de`. | – |
| E-10 | Erkennung über Stimme und Gesicht genügt vorerst; ein Zweitfaktor vielleicht später. | F-38 |
| E-11 | Kein Rechner mit leistungsfähiger GPU; Spracherkennung auf der CPU oder als Cloud-Dienst. | – |
| E-12 | Sechs Ausbaustufen; „Mehrere User“ kommt nach der Kamera-Stufe. | F-48 |
| E-13 | Claude zuerst; später gegebenenfalls OpenRouter oder andere Anbieter. | F-12 |
| E-14 | Stufe 1 nur Unterhaltung, keine Werkzeuge; Werkzeuge ab Stufe 2, zuerst E-Mail. Umfang von Stufe 1 wie vorgeschlagen. | F-03 |
| E-15 | Antworten kurz (1–3 Sätze), Langfassung auf der Anzeige; Ausnahmen Schritt für Schritt und Gespräch. | – |
| E-16 | Privates Werkzeug. Ein Verkauf erst nach Marktanalyse und dann mit Neuaufbau; Zielgruppe wären Geschäftsleute und Unternehmen. Verkaufbarkeit ist kein Kriterium für dieses Projekt. | F-01, F-02 |
| E-17 | Nur Deutsch; englische Fachbegriffe müssen erkannt werden. | F-04 |
| E-18 | Jarvis läuft auf dem Linux-Arbeitsrechner, mit Raummikrofon und Monitorlautsprechern; die Anzeige darf einen ganzen Monitor füllen. | F-05, F-06, F-07 |
| E-19 | Kamera: zunächst die eingebaute, später eine hochwertige USB-Kamera. | F-08 |
| E-20 | Ist das Max-Guthaben aufgebraucht, stoppt Jarvis die Modellaufrufe; kein Zukauf. | F-09 |
| E-21 | Orchestrator ist Claude Haiku. | F-10 |
| E-22 | Offline: Befehle, Statusleiste und eine verständliche Meldung genügen. | F-11 |
| E-23 | Stimme lokal, männlich. | F-14 |
| E-24 | Befehle wie vorgeschlagen; kein eigener Befehl zum Beenden. | F-17, O-12 |
| E-25 | Verlauf im Normalbetrieb abrufbar: Jarvis fragt nach Zeitraum oder Thema, stellt den Teil zusammen und zeigt ihn scrollbar an. | F-18 |
| E-26 | Anzeige mit PySide6. | F-19 |
| E-27 | Antwortmodi bestätigt; Gesprächsbeiträge höchstens etwa 30 Sekunden; der Modus steht in der Statusleiste und wird bei Wechsel angesagt. | F-50 |
| E-28 | Weitere Anzeigen öffnen sich als eigene rahmenlose Fenster. | F-20 |
| E-29 | Formate: bearbeiten MD, TXT, LibreOffice, Word; anzeigen PDF, JPG, PNG, SVG, STL, FreeCAD; erweiterbar. | F-21 |
| E-30 | E-Mail-Konten über IMAP. | F-22 |
| E-31 | Jarvis-Postfach bei Strato für Ergebnisse, Aufträge und Korrespondenz mit Dritten; gesteuert über eine Auftraggeber- und eine Empfängerliste. | F-47 |
| E-32 | Kalender: nur Google (präzisiert in E-50). Todos: Obsidian und eigenes Tool mit Web-API. Obsidian: lesen, schreiben, löschen. | F-23, F-24, F-25 |
| E-33 | Handy: Android über WLAN, auch von unterwegs; Jarvis nutzt die eigenen Workflow-Tools zum Verarbeiten von Daten. | F-26 |
| E-34 | SW-Factory: alle Aktionen. Hardware- und 3D-Druck-Factory entstehen erst, nach dem Vorbild von MSDP. Aktenmanagement: eigene Software, API wird erstellt. | F-27, F-28, F-29 |
| E-35 | Programme laufen auf dem Linux-Arbeitsrechner, mit Netzzugriff. | F-30 |
| E-36 | Neue Werkzeuge nach Test und Freigabe; MSDP nicht zwingend. Fremde MCP-Server: Ablauf „suchen, prüfen, vorschlagen, freigeben“ bestätigt. | F-31, F-46 |
| E-37 | Internet: alles, auch Formulare, Anmelden und Bestellen. | F-32 |
| E-38 | Gedächtnis: lokale Markdown-Dateien mit SQLite-Suchindex, nächtliche Sicherung (Festlegung nach Performance, Abschnitt 8). Tresor: KeePassXC. | F-33, F-34 |
| E-39 | Höchstens die Familie nutzt Jarvis; andere bekommen vorerst keinen Zugriff. | F-36 |
| E-40 | Auch kritische Aktionen dürfen auf „immer erlauben“; Regeln dürfen feiner sein; Creator, Admin und User speichern eigene Entscheidungen, nur Gäste nicht. | F-37 |
| E-41 | Protokolle nur kurz aufbewahren; stattdessen Informationen laufend zusammenfassen. | F-39 |
| E-42 | Briefing auf Zuruf; Inhalte individuell festlegbar; weitere Workflows sind definierbar. | F-40, F-41 |
| E-43 | Smart Home bisher nicht, aber sehr wahrscheinlich später. | F-42 |
| E-44 | MSDP-Projekt der Stufe M. Der Name „Jarvis“ bleibt. | F-43, F-44 |
| E-45 | Abo ist Max 5x mit 100 $ API-Guthaben je Monat über eine verknüpfte API-Organisation; Jarvis nutzt die Claude-API mit deren Schlüssel. | O-01 |
| E-46 | Jarvis läuft auf diesem Laptop (Intel i7-8565U, 31 GB). | O-02 |
| E-47 | Keine Sprechererkennung vor Stufe 6; bis dahin gilt jede Stimme als Creator. | O-03 |
| E-48 | Programme laufen in einem rootless Container mit Netzzugang und eigenem Arbeitsordner. | O-04 |
| E-49 | Von den vorhandenen MCP-Servern werden mem0, rea, WhatsApp und die Bilderzeugung eingebunden. | O-05 |
| E-50 | Kalender nur bei Google, Konto `stefan.trinkert@googlemail.com`. | O-06 |
| E-51 | Obsidian-Vault: `~/Dokumente/Obsidian`. | O-07 |
| E-52 | Wortlaut des Dialogs und technisches Protokoll werden 7 Tage aufbewahrt. | O-13 |
| E-53 | Auslegungen bestätigt: Suche fremder MCP-Server auch auf GitHub, Datenversand an Dritte erlaubt (wird bei der Freigabe angezeigt); Löschen auf Zuruf, außer Zugangsdaten keine Ausschlüsse; in Stufe 1 kein Nachschlagen im Internet. | O-12 |
| E-54 | API-Zugang eingerichtet: Schlüssel für die Claude-API liegt während der Entwicklung in `.env` im Projektstamm, die automatische Aufladung ist deaktiviert. | O-14 |

## 15 Noch offene Punkte

| ID | Punkt | Stand | Gebraucht vor |
|---|---|---|---|
| O-01 | Abo-Stufe und Guthaben | ✔ geklärt (E-45) | – |
| O-02 | Rechner | ✔ geklärt (E-46) | – |
| O-03 | Familie vor Stufe 6 | ✔ geklärt (E-47) | – |
| O-04 | Programme abschotten | ✔ geklärt (E-48) | – |
| O-05 | Vorhandene MCP-Server | ✔ geklärt (E-49) | – |
| O-06 | Kalenderkonten | ✔ geklärt (E-50) | – |
| O-07 | Obsidian-Vault-Pfad | ✔ geklärt (E-51) | – |
| O-08 | **API des Todo-Tools** beschreiben (Adresse, Anmeldung, Funktionen) | reichst du nach | Stufe 3 |
| O-09 | **Auftraggeber- und Empfängerliste** für `jarvis@trinkert.de` | später | Stufe 3 |
| O-10 | **API des Aktenmanagementsystems** erstellen | initiierst du | Stufe 4 |
| O-11 | **Weitere Workflows** benennen | später | Stufe 4 |
| O-12 | Ausgelegte Antworten | ✔ bestätigt (E-24, E-53) | – |
| O-13 | Aufbewahrung | ✔ geklärt (E-52) | – |
| O-14 | API-Zugang | ✔ geklärt (E-54) | – |
