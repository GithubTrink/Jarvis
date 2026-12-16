# Jarvis – Fragen und Antworten (Archiv)

| | |
|---|---|
| Stand | 2026-12-16 |
| Zweck | Wortlaut aller Fragen aus der Konzeptphase mit den Antworten des Creators. Die daraus folgenden Entscheidungen stehen in [konzept.md](konzept.md#14-getroffene-entscheidungen), noch offene Punkte in [konzept.md](konzept.md#15-noch-offene-punkte). |

Die Antworten sind unverändert übernommen. Fragen und Vorschläge beziehen sich auf den damaligen Stand des Konzepts; Abschnittsnummern können sich seitdem verschoben haben.

### A – Ziel und Umfang

**F-01 ★ Privates Werkzeug oder Produkt?**
Davon hängen Lizenzwahl, Datenschutzaufwand, Mehrbenutzerfähigkeit und Modellzugang ab.
Optionen: (a) rein privat, (b) privat zuerst, Verkauf offen halten, (c) von Anfang an als Produkt.
Vorschlag: (b).
**Antwort:** Erstmal nur privates Werkzeug. Sollte es erfolgreich funktionieren, muss erstmal eine Marktanalyse erfolgen. Anschließend könnte es komplett neu aufgesetzt werden, um die möglichen Probleme auszumerzen. 

**F-02 Zielgruppe und Zeitpunkt eines Verkaufs**
An wen könnte es gehen – Privatleute, Handwerk, Büros, Entwickler? Als Ganzes oder als einzelne Module?
**Antwort:** Erstmal nur für mich. Später an Geschäftleute, Unternehmen, ...

**F-03 ★ Umfang von Stufe 1**
Geklärt: nur Unterhaltung, keine Werkzeuge (E-14). Vorschlag für den genauen Umfang: Sprachkette mit Unterbrechen und Echo-Unterdrückung, Befehle (Mute/„Jarvis weiter“, Stopp, kürzer/ausführlicher), Orchestrator mit Modellwahl, drei Antwortmodi, Anzeige mit aufbereiteter Langfassung und Schrittansicht, Statusleiste mit Kosten und Flackern, Kurzzeitgedächtnis mit Aufräumen, Nutzerprofil und `MEMORY.md`, nur ein User (du).
Fehlt etwas, oder kann etwas raus? Soll Jarvis in Stufe 1 schon im Internet nachschlagen dürfen (das wäre ein erstes Werkzeug)?
**Antwort:**Passt

**F-04 ★ Sprachen**
Nur Deutsch, oder auch Englisch (z. B. für Fachbegriffe oder gemischte Sätze)?
**Antwort:**Erstmal nur Deutsch (Fachbegriffe sollten möglich sein)

**F-48 Reihenfolge der Ausbaustufen**
Aus deinen Vorgaben („Stufe 1 nur Unterhaltung“, „Stufe 2 Werkzeuge am Beispiel E-Mail“, „Mehrere User nach der Kamera“) sind sechs Stufen geworden: 1 Unterhaltung, 2 E-Mail, 3 Alltagswerkzeuge (Kalender, Todos, Briefing, Obsidian, Internet, Dokumente), 4 Werkzeugausbau und Gedächtnis, 5 Kamera und mobil, 6 Mehrere User. Langzeitgedächtnis und offene Aufgaben liegen in Stufe 4, weil sie nicht von der Kamera abhängen. Passt diese Reihenfolge?
**Antwort:**Ja

### B – Plattform und Hardware

**F-05 ★ Auf welchem Rechner läuft Jarvis?**
Der RTX-Rechner fällt weg. Optionen: (a) Linux-Arbeitsrechner, (b) eigener Mini-PC im Dauerbetrieb, (c) anderer Rechner. Welche CPU und wie viel Arbeitsspeicher hat er? Davon hängt ab, ob die Spracherkennung lokal schnell genug ist.
**Antwort:**Option a.

**F-06 ★ Mikrofon, Lautsprecher, Raum**
Headset, Tischmikrofon oder Konferenzlautsprecher (mit eingebauter Echo-Unterdrückung)? Sind beim Dialog oft andere Personen oder ein Fernseher im Raum?
**Antwort:** Raummikro und Monitorlautsprecher

**F-07 ★ Bildschirm für die Anzeige**
Hauptmonitor, eigener zweiter Monitor, Fernseher? Soll die Anzeige den ganzen Bildschirm füllen?
**Antwort:**Darf einen ganzen Monitor füllen

**F-08 Kamera**
Ist eine vorhanden oder geplant? Welche (Webcam, Tiefenkamera)? Wofür zuerst: Gesten, Gesichtserkennung oder AR?
**Antwort:** Es kann erstmal interne Kamera sein, später dann eine hochwertige Kamera, via USB

### C – Sprachmodelle

**F-09 ★ Max-Guthaben, Budget**
Das Max-Abo soll laut Anthropic ein monatliches Guthaben für Agent SDK bzw. `claude -p` enthalten (Abschnitt 7.1); der aktuelle Stand ist in deinem Konto zu prüfen. Welches Max-Abo hast du (5x oder 20x)? Was soll passieren, wenn das Guthaben aufgebraucht ist: (a) Jarvis stoppt Modellaufrufe bis zum Monatswechsel, (b) Zukauf zu API-Preisen bis zu einem Budget von … €?
**Antwort:** 10x mehr als Pro, a) stoppt, kein Zukauf

**F-10 ★ Orchestrator-Modell**
Vorschlag: Claude Haiku. Ein lokales Modell scheidet ohne GPU praktisch aus (zu langsam). Einverstanden?
**Antwort:** Ja

**F-11 Was muss offline gehen?**
Vorschlag: Befehle, Statusleiste und eine verständliche Meldung „kein Internet“. Reicht das?
**Antwort:** ja

**F-12 ✔ Andere Modellanbieter** – geklärt durch E-13: Claude zuerst, später gegebenenfalls OpenRouter u. a.

### D – Sprache und Befehle

**F-13 ✔ Aktivierungswort** – geklärt durch E-01: keines; Jarvis wird gestartet.

**F-14 ★ Spracherkennung und Stimme**
Spracherkennung: Einverstanden mit dem Vergleich zu Beginn von Stufe 1 (Abschnitt 4.1)? Oder gleich auf einen Cloud-Dienst setzen? Stimme: lokal mit Piper oder eine natürlichere Cloud-Stimme? Welche Art von Stimme (männlich/weiblich, Stil)?
**Antwort:** Stimme lokal, männlich

**F-15 ✔ Diktatmodus** – geklärt durch E-02: entfällt.

**F-16 ✔ Mute wieder aufheben** – geklärt durch E-03: mit „Jarvis weiter“.

**F-17 ★ Weitere Befehle**
Vorschlag: Stopp, Abbrechen, Wiederholen, Lauter, Leiser, Zurück, Anzeige schließen, Debug an/aus, Hilfe. Ergänzen oder streichen? Soll es einen Befehl zum Beenden von Jarvis geben?
**Antwort:** Nicht nötig

**F-18 ★ Erkannter Text und Verlauf**
Im Debugmodus wird der erkannte Text angezeigt. Soll es im Normalbetrieb wenigstens einen abrufbaren Verlauf geben („Was habe ich vorhin gesagt?“), oder gar nichts?
**Antwort:** Im Normalmodus kann der Gesprächsverlauf über die Anzeige scrollbar angeschaut werden. Jarvis fragt nach, welchen Teil der Konversation möchtest du einsehen. Heute? Gestern? Ein bestimmtes Thema?. Jarvis extrahiert das dann zusammen.

### E – Anzeige

**F-19 ★ Technik der Desktop-App**
Geklärt: eigene Desktop-App, nur Anzeige, rahmenlos, Mausbedienung. Offen ist die Technik. Vorschlag: Tauri mit Web-Technik (Abschnitt 10.1). Einverstanden, oder lieber PySide6?
**Antwort:**PySide

**F-50 ★ Antwortmodi im Detail**
(1) Passen die drei Modi „kurz“, „Schritt für Schritt“ und „Gespräch“ (Abschnitt 5.1)?
(2) Im Modus „Gespräch“: Wie lang darf ein Sprechbeitrag höchstens sein (Vorschlag: etwa 30 Sekunden, dann Pause zum Einhaken)?
(3) Soll die Statusleiste den Modus anzeigen, und soll Jarvis einen Moduswechsel kurz ansagen („Ich erkläre es Schritt für Schritt.“)?
**Antwort:**1. ja, 2: ok. 3:ja

**F-49 ★ Statusleiste und Flackern im Detail**
Die Statusleiste ist „am Anfang“ sichtbar: Bleibt sie dauerhaft, oder soll sie später verschwinden (wie der Debugtext)? Flackern: Vorschlag ist ein sanftes Pulsieren der Helligkeit im Takt der Lautstärke. Passt das, und gibt es eine Wunschfarbe?
**Antwort:**Statusleiste dauerhaft, Pulsieren ist gut. blau

**F-20 Mehrere Anzeigen, mehrere Monitore**
Sollen weitere Anzeigen (Galerie → Bild) im selben Fenster gestapelt werden oder als eigene rahmenlose Fenster erscheinen, gegebenenfalls auf einem anderen Monitor?
**Antwort:**Eigenes Rahmenloses Fenster

**F-21 Dokumentformate**
Welche Formate sollen in der Arbeitsansicht bearbeitet werden: Markdown/Text, LibreOffice (odt, ods), Word, PDF (nur ansehen)? Welche 3D-Formate sollen angezeigt werden (STL, 3MF, STEP, OBJ)?
**Antwort:**MD,TXT,LibreOffice, Word. PDF, jpg, png, svg,stl,freecad nur anzeige, erweiterbar

### F – Werkzeuge

**F-22 E-Mail-Konten** (Stufe 2)
Welche deiner Konten soll Jarvis lesen (Gmail, weitere)? Über die Gmail-API oder über IMAP?
**Antwort:**IMAP Konten

**F-47 Jarvis' eigene E-Mail-Adresse**
Wofür genau soll `jarvis@trinkert.de` dienen: Ergebnisse an dich schicken, Aufträge per Mail annehmen, mit Dritten korrespondieren? Von welchen Absendern darf Jarvis Aufträge annehmen? An wen darf er von sich aus schreiben (nur an dich, an bekannte Kontakte, an alle nach Bestätigung)? Bei welchem Anbieter liegt das Postfach (IMAP/SMTP vorhanden)?
**Antwort:**Ergebnisse: ja, Aufträge, ja, Dritte: ja. Liste wird dazu angelegt. Absenderliste für Aufträge: wird angelegt. an wen schrieben: weitere Liste, Strato

**F-23 Kalender**
Google Kalender? Mehrere Kalender (privat, Arbeit, Familie)?
**Antwort:**mehre Konten, wird bekanntgegeben (Strato-IMAP und google)

**F-24 Todo-Liste**
Welche Liste nutzt du – Google Tasks, Obsidian, Todoist, eine eigene?
**Antwort:**Obsidian und eigenes Tool auf eigenem Webserver, ist über API ansprechbar

**F-25 Obsidian**
Welcher Vault (Pfad)? Darf Jarvis schreiben, oder nur lesen?
**Antwort:**Pfad: wird festgelegt, schreiben und lesen und löschen

**F-26 Handy und Handy-App**
Android oder iPhone? Verbindung per USB oder WLAN? Was ist das selbst gebaute Workflow-Tool, und was soll Jarvis damit tun? Soll die Handy-App auch von unterwegs (außerhalb des Heimnetzes) funktionieren?
**Antwort:**Android, WLAN, Workflowtool ist eine Sammlung von Tools (MemoryManager,...). Daten verarbeiten. Auch von außerhalb

**F-27 SW-Factory**
Ist damit die MSDP-Fabrik gemeint? Welche Aktionen: Status abfragen, Tickets anlegen, Läufe starten, Dashboards zeigen?
**Antwort:** Ja, alles

**F-28 Hardware-Factory und 3D-Druck-Factory**
Gibt es diese schon? Wenn ja: über welche Schnittstellen erreichbar (z. B. OctoPrint, Klipper/Moonraker, eigene API)? Was soll Jarvis dort tun?
**Antwort:**Nein, wird noch erstellt im Vorbild wie MSDP

**F-29 Aktenmanagementsystem**
Welche Software ist das, hat sie eine API? Was soll Jarvis damit tun (suchen, ablegen, anzeigen)?
**Antwort:** Eigene SW, API kann erstellt werden. Auf Dokumente zugreifen, suchen, ablegen,löschen, anschauen,...

**F-30 Programme ausführen**
Wo laufen Programme, die Jarvis erstellt: in einem Container bzw. einer VM, auf einem bestimmten Rechner? Dürfen sie aufs Netz zugreifen?
**Antwort:**Laufen auf dem Linux-Arbeitsrechner, ja netzzugriff

**F-31 Neue Werkzeuge selbst erstellen**
Vorschlag: Jarvis erstellt ein neues Werkzeug als MCP-Server, es wird getestet und erst nach deiner Freigabe aktiv. Einverstanden? Soll das über die SW-Factory laufen?
**Antwort:** Einverstanden, MSDP nicht zwingend notwendig

**F-32 Internet: nur lesen oder auch handeln?**
Nur suchen und lesen, oder auch Formulare ausfüllen, sich anmelden, bestellen?
**Antwort:**Alles

**F-45 Welche vorhandenen MCP-Server einbinden?** (Stufe 2)
Welche deiner MCP-Server soll Jarvis nutzen, und wofür? Kandidaten: Gmail, Google Kalender, Google Drive, WhatsApp, Thunderbird, mem0, rea (Reverse Engineering), Bilderzeugung (Flow). Wofür soll Jarvis rea einsetzen? Für die Google-Dienste: eigene lokale Server einsetzen, weil die claude.ai-Connectoren vermutlich nicht aus einer eigenen Anwendung erreichbar sind (Abschnitt 6.1)?
**Antwort:**MMuss noch definiert werden

**F-46 Regeln für fremde MCP-Server**
Passt der Ablauf „suchen, prüfen, vorschlagen, freigeben“ aus Abschnitt 6.1? Wo soll Jarvis suchen (nur offizielles MCP-Verzeichnis, auch GitHub allgemein)? Dürfen fremde Server Daten an externe Dienste senden?
**Antwort:**Ja 

### G – Gedächtnis

**F-33 ★ Speicherort des Gedächtnisses**
Optionen: (a) Markdown-Dateien wie in der Idee, (b) mem0 (nutzt du schon), (c) Dateien als Quelle, mem0 bzw. ein Suchindex daraus abgeleitet.
Vorschlag: (c). Und wo sollen die Dateien liegen (lokal, Netzlaufwerk, mit Backup)?
**Antwort:**Du darfst das festlegen, was die beste Performance hat

**F-34 Tresor für Zugangsdaten**
Nutzt du schon einen Passwortmanager (KeePassXC, Bitwarden, `pass`)?
**Antwort:**KeePassXC

**F-35 Vergessen auf Zuruf**
Soll Jarvis Einträge auf Zuruf endgültig löschen? Gibt es Dinge, die er nie speichern darf?
**Antwort:**-

### H – Administration und Sicherheit

**F-36 Wer nutzt Jarvis außer dir?**
Familie, Mitbewohner, Gäste, Kollegen? Passt die Rollentabelle in Abschnitt 9.2?
**Antwort:**Max. Familie, andere erhalten erstmal keinen Zugriff

**F-37 Rechteentscheidungen im Detail** (Stufe 2)
Geklärt: einmal fragen, dann merken; bei Creator und Admin je Person. Offen:
(1) Dürfen auch kritische Aktionen (Mail senden, löschen, SSH) dauerhaft auf „immer erlauben“ gestellt werden, oder bleibt dort mindestens eine kurze Bestätigung Pflicht?
(2) Gilt eine Entscheidung für die ganze Aktion („Mails löschen“) oder feiner („Mails von Newslettern löschen“)?
(3) Habe ich richtig verstanden, dass User und Gäste keine eigenen Entscheidungen speichern, sondern den Rollenregeln folgen?
**Antwort:**1 immer erlauben, 2 ich würde es feiner gestalten 3 nein nur Gäste keine eigenenentscheidungen

**F-38 ✔ Zweitfaktor** – geklärt durch E-10: vorerst keiner, vielleicht später.

**F-39 ★ Protokollierung**
Vorschlag: Jede Anfrage wird lokal protokolliert (Text, Weg, Modell, Werkzeuge, angewandte Rechteentscheidung, Kosten) und nach einer festen Frist gelöscht (z. B. 90 Tage). Einverstanden?
**Antwort:**aufbewahrung ist nicht solange notwendig, dafür muss mehr dafür gesorgt werden dass Informationen immer zussammengefasst werden

### I – Workflows

**F-40 Briefing: Auslöser und Inhalt**
Nur auf Zuruf, oder automatisch beim Start von Jarvis bzw. morgens? Neben Kalender und Todos auch Wetter, wichtige Mails, Status der Fabriken, Nachrichten?
**Antwort:**Auf Zuruf, ja, kann individuell festgelegt werden. Außerdem sind noch weitere Workflows definierbar

**F-41 Weitere Workflows**
Welche Abläufe wünschst du dir als Nächstes (z. B. Feierabend-Zusammenfassung, Mails sortieren, Wochenplanung)?
**Antwort:**tbd

**F-42 Smart Home**
Soll Jarvis Licht, Heizung usw. steuern? Gibt es eine Zentrale (z. B. Home Assistant)?
**Antwort:**bisher nicht, kann aber kkommen, ist sehr wahrscheinlihc

### J – Projekt

**F-43 ★ Prozess und Programmiersprache**
Vorschlag: als MSDP-Projekt aufsetzen, Stufe M (mehrere Module, sicherheitsrelevant). Kern in Python, Anzeige mit Tauri (TypeScript). Einverstanden, oder Stufe S bzw. andere Sprachen?
**Antwort:**M ist ok

**F-44 Name**
„Jarvis“ ist eine Figur von Marvel/Disney. Für den privaten Gebrauch und als Arbeitstitel ist das unproblematisch, für einen Verkauf vermutlich nicht. Arbeitstitel behalten und den Produktnamen später festlegen?
**Antwort:**behalten
