---
titel: Jarvis
angelegt: 2026-12-16
---

# Projektbeschreibung: Jarvis

## Kurzfassung
Jarvis ist ein privater Sprachassistent für den eigenen Arbeitsplatz, angelehnt an den Assistenten aus „Iron Man“. Nach dem Start spricht der User einfach mit ihm – ohne Aktivierungswort. Jarvis antwortet kurz (1–3 Sätze) und zeigt Ausführliches aufbereitet in einer eigenen Anzeige. Ein kleines, schnelles Sprachmodell orchestriert und gibt komplexe Aufgaben an größere Modelle ab. Über Module (Werkzeuge) erledigt Jarvis nach und nach Aufgaben mit den eigenen Systemen – E-Mail, Kalender, Todos, Obsidian, Dokumente, SW-Factory und weitere.

## Ausgangslage und Ziel
Viele tägliche Aufgaben am Rechner – Mails sichten, Termine und Todos prüfen, Notizen und Dokumente bearbeiten, den Stand eigener Projekte abfragen – sind auf viele Programme verteilt. Jarvis soll sie per Sprache zugänglich machen, das Wichtige kurz sagen und Details zeigen.
Das System wird modular aufgebaut, damit Fähigkeiten und Werkzeuge schrittweise hinzukommen. Erstes Ziel ist Ausbaustufe 1 („Unterhaltung“) im täglichen Einsatz bis Ende Januar 2027. SMART-Ziel und Erfolgskriterien: `docs/discovery/goal.md`.

## Zielgruppe und Nutzung
- Der Creator am eigenen Arbeitsplatz, später höchstens seine Familie.
- Gerät: der Linux-Arbeitsrechner, ein Laptop (Intel i7-8565U, 31 GB RAM, keine leistungsfähige GPU), mit Monitor, Raummikrofon und Monitorlautsprechern.
- Nutzung: Dauerdialog am Schreibtisch; Mute, wenn andere sprechen; die Anzeige ist ein randloses Desktop-Fenster auf dem Monitor.

## Umfang
### MVP (Ausbaustufe 1 – Unterhaltung, ohne Werkzeuge)
- Spracheingabe mit Echo-Unterdrückung und Spracherkennung (bevorzugt lokal, Cloud-Dienst als Ausweg, Auswahl per Spike); Sprachausgabe mit lokaler männlicher deutscher Stimme.
- Dauerdialog ohne Aktivierungswort; unterbrechbar durch erneutes Sprechen; Befehle Mute, „Jarvis weiter“, Stopp, Befehlsliste auf Nachfrage; bei Unklarheit fragt Jarvis nach statt zu raten.
- Drei Antwortmodi: kurz (1–3 Sätze, Langfassung auf der Anzeige), Schritt für Schritt (mit Schrittansicht und Befehlen weiter, zurück, nochmal), Gespräch (je Beitrag höchstens etwa 30 Sekunden); „kürzer“ und „ausführlicher“ per Zuruf. Warnungen stehen immer im Sprechtext.
- Anzeige als eigene Desktop-App (PySide6) mit Statusleiste (was Jarvis tut, Antwortmodus, Mute, Verbrauch, Restguthaben); der Hintergrund pulsiert blau, solange Jarvis spricht.
- Orchestrierung mit Claude Haiku, Eskalation an Sonnet oder Opus; ein Modell-Adapter erlaubt später den Wechsel des Anbieters (z. B. OpenRouter).
- Gedächtnis: Kurzzeitgedächtnis des Dialogs, Langzeitgedächtnis in lesbaren Markdown-Dateien (`MEMORY.md`) und Nutzerprofil; nach 10 Minuten Pause wird aufgeräumt und Wichtiges übernommen; dauerhafte Tageszusammenfassung; Verlauf abrufbar („Was haben wir heute/gestern besprochen?“); nächtliche Sicherung auf das Netzlaufwerk.

### Ausbaustufe 1a – Ergebnisse und Gedächtnis-KI (Entscheidung PO 2026-12-19)
- Dateiausgabe: Jarvis schreibt auf Zuruf neue Dateien (Markdown und PDF, andere Formate nur auf Wunsch) in den Ausgabeordner `NetworkDrives/Data/JarvisOut`; nichts wird ersetzt oder gelöscht.
- Metadaten: zu jeder Anfrage und Aussage entstehen Stichworte (Tags) im Verlauf, für den Nutzer unsichtbar; bereits verwendete Tags werden bevorzugt.
- Gedächtnis-KI: ein vom Dialog entkoppelter eigener Prozess ordnet Verlauf und Gedächtnis (Aufräumen nach 10 Minuten Pause, Clustern nach Tags, Themen- und Unterthemendateien `memory_….md`, Themenliste in `MEMORY.md`); er nutzt freie Modelle von OpenRouter (Rangliste konfigurierbar), ändert direkt, mit Journal und Rücknahme, und fällt bei Ausfall auf das bisherige lokale Verfahren zurück.
- Der Gedächtnisbaum `~/.jarvis/brain/` (mit `memory/` und `verlauf/`) ist ein Obsidian-Vault, den der Mensch ansehen und ändern kann.
- Hinweis: freie Modelle können Eingaben protokollieren; für den Prototyp akzeptiert (DEC-005), Überarbeitung als TASK-109, Daten Dritter vor dem Echtbetrieb zu klären (DEC-003). Anzeige von SVG ist als Vorbehalt vorgesehen.

### Releases (PO 2026-12-19)
- Jede Ausbaustufe ist ein Release: Ausbaustufe 1 und 1a bilden zusammen **0.1.0** (einschließlich TASK-109, Datenschutz der Gedächtnis-KI), Ausbaustufe 2 ist **0.2.0**, Ausbaustufe 3 **0.3.0** und so weiter bis Ausbaustufe 6 als **0.6.0**. Versionssprünge MINOR/MAJOR gibt der PO bei G9 frei.

### Später
- Stufe 2 (zusätzlich, PO 2026-12-19): Claude-Anbindung für **Dateien und Ordner lesen, schreiben, löschen** unter `/home/stefantrinkert/` mit Sperrliste (Schlüssel, `.ssh`, Konfiguration) und **Bash-Kommandos zur Systemadministration** – einfache selbstständig, kritische nur nach Erlaubnis über den zweiten Kanal; SPIKE-104 gehört in Stufe 2. - Stufe 2: **Arbeitsspur** (Claude Agent SDK als Hintergrundprozess, Weg C, DEC-004) und erstes Werkzeug E-Mail (über MCP-Server, bevorzugt vorhandene) mit Rechteprüfung („einmal fragen, dann merken“, auch mit Bedingungen) und Arbeitsansicht (Zeilennummern, Arbeitsdokument, Befehle); vorhandene MCP-Server einbinden (mem0 als Zugang zu bestehenden Erinnerungen, rea, WhatsApp, Bilderzeugung).
- Stufe 3: Google-Kalender, Todo-Liste, Briefing, Obsidian, Internet, Dokumente (LibreOffice/Word), Anzeige von PDF, Bildern und 3D-Modellen mit weiteren Fenstern (z. B. Galerie → einzelnes Bild) und Mausbedienung, eigenes Postfach `jarvis@trinkert.de`; Automatisierung: Workflows wie das Briefing und wiederkehrende Aufgaben laufen zu festen Zeiten oder bei Ereignissen (neue Mail, Termin, geänderte Datei), Aufträge per Mail werden erledigt und zurückgemeldet – unbeaufsichtigt nur, was auf „immer erlauben“ steht; verpasste Zeitpunkte werden nach dem Start einmal und mit niedriger Priorität nachgeholt; eine Übersicht zeigt alle übernommenen Aufgaben mit Status.
- Stufe 4 (vieles davon leistet die Arbeitsspur): SW-Factory, Handy, Aktenverwaltung, Erstellen und Ausführen von Programmen (abgeschottet), Werkzeugbau mit vorheriger Suche nach vorhandenen MCP-Servern, Suche nach Bedeutung im Gedächtnis, Infrastrukturwissen (`INFRASTRUCTURE.md`), offene Aufgaben.
- Stufe 5: Kamera, Gesten, Augmented Reality, Handy-App für unterwegs.
- Stufe 6: mehrere User (Rechte Creator, Admin, User, Gast), Erkennung an Stimme und Gesicht.
- Hardware- und 3D-Druck-Factory sowie Smart Home, sobald es sie gibt.

### Nicht Bestandteil
- Verkauf als Produkt (ein Produkt würde nach einer Marktanalyse neu aufgesetzt).
- Zugriff für Personen außerhalb der Familie.
- Eigenes Training von Sprachmodellen.
- Einsatz als Sicherheits- oder Notrufsystem.
- Diktatmodus und Aktivierungswort.
- Anzeige des erkannten Textes im Normalbetrieb (nur im zuschaltbaren Debugmodus).

## Rahmenbedingungen
- Plattform/Technik: Python-Kern und PySide6-Anzeige als getrennte Prozesse; zwei Spuren: schneller Dialog über die Claude-Messages-API im eigenen Kern, Werkzeugarbeit über das Claude Agent SDK als Hintergrundprozess (Arbeitsspur, ab Stufe 2); Werkzeuge als MCP-Server; kritische Aktionen mit zweitem Kanal (Klick/Taste); Piper als Stimme.
- Daten und Datenschutz: Gedächtnis, Verlauf und Protokoll werden lokal unter `~/.jarvis/` gespeichert und nächtlich auf das Netzlaufwerk gesichert. Zur Verarbeitung gehen Gesprächsinhalte an die Claude-API; bei einer Cloud-Spracherkennung verlässt auch Audio das Haus. Aufbewahrung: Wortlaut und Protokoll 7 Tage, Tageszusammenfassungen dauerhaft (konzept §8.3). Geheimnisse nur in `.env` (Entwicklung) bzw. KeePassXC.
- Zeit/Budget:
  - Stufe 1 bis 2027-01-31.
  - Betrieb von Jarvis: nur aus dem API-Guthaben von 100 USD im Monat, das der Max-Plan über eine verknüpfte API-Organisation enthält; kein Nachkauf; zu Beginn kein Tageslimit; Warnung ab 80 %, Stopp der Modellaufrufe bei leerem Guthaben bis Monatswechsel.
  - Entwicklung: über das Claude-Abo; autarke Ticketläufe höchstens 5 USD je Ticket.
- Veröffentlichung/Lizenz: privates GitHub-Repository; Lizenzen nur für private Nutzung zu prüfen; der Name „Jarvis“ bleibt.
- Prozessstufe und Profile: MSDP Stufe M · agent-system + desktop.

## Risiken und offene Punkte
- Großer Umfang → strikte Ausbaustufen.
- Spracherkennung auf dem Laptop-Prozessor evtl. zu langsam; Echo bei Raummikrofon und Lautsprechern → Spike zu Beginn.
- Dauer-Zuhören: Jarvis kann auf Gespräche anderer reagieren, bei Cloud-Erkennung gehen dann auch fremde Gespräche hinaus; bis Stufe 6 gilt jede Stimme als Creator (bewusst akzeptiert).
- Guthaben kann aufgebraucht werden oder seine Bedingungen ändern sich → Restguthaben sichtbar, Modell-Adapter.
- Prompt Injection über Mails, Webseiten und fremde MCP-Server → fremde Inhalte sind Daten, Rückfrage vor Aktionen.
- Handeln im Internet (Anmelden, Bestellen) → kritische Aktion mit Rückfrage und Betragsgrenze.
- Offen: Todo-Tool-Schnittstelle (O-08), Auftraggeber-/Empfängerliste (O-09), Schnittstelle der Aktenverwaltung (O-10), weitere Workflows (O-11) – Zulieferungen für Stufe 3 und 4.
- Details: `docs/discovery/konzept.md` §13 und §15.

## Herkunft
- Abgeleitet aus `docs/projekt-idee.md`, `docs/requirements.md` und `docs/discovery/konzept.md` am 2026-12-16
- Review: Kritiker am 2026-12-16 (`docs/reviews/REVIEW-2026-12-16-projekt-beschreibung.md`, Funde F-01–F-10 eingearbeitet) · bestätigt: Stefan Trinkert (PO) am 2026-12-16 mit G0
