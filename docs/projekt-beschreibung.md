---
titel: Jarvis
angelegt: 2026-12-16
---

# Projektbeschreibung: Jarvis

## Kurzfassung
Jarvis ist ein privater Sprachassistent für den eigenen Arbeitsplatz, angelehnt an den Assistenten aus „Iron Man“. Nach dem Start spricht der User einfach mit ihm – ohne Aktivierungswort. Jarvis antwortet kurz (1–3 Sätze) und zeigt Ausführliches aufbereitet in einer eigenen Anzeige. Ein kleines, schnelles Sprachmodell orchestriert und gibt komplexe Aufgaben an größere Modelle ab. Über Module (Werkzeuge) erledigt Jarvis nach und nach Aufgaben mit den eigenen Systemen – E-Mail, Kalender, Todos, Obsidian, Dokumente, SW-Factory und weitere.

## Ausgangslage und Ziel
Viele tägliche Aufgaben am Rechner – Mails sichten, Termine und Todos prüfen, Notizen und Dokumente bearbeiten, den Stand eigener Projekte abfragen – sind verteilt auf viele Programme. Jarvis soll sie per Sprache zugänglich machen, das Wichtige kurz sagen und Details zeigen.
Das System wird modular aufgebaut, damit Fähigkeiten und Werkzeuge schrittweise hinzukommen. Erstes Ziel ist Ausbaustufe 1 („Unterhaltung“) im täglichen Einsatz bis Ende Januar 2027. SMART-Ziel und Erfolgskriterien: `docs/discovery/goal.md`.

## Zielgruppe und Nutzung
- Der Creator (Stefan Trinkert) am eigenen Arbeitsplatz, später höchstens seine Familie.
- Gerät: Laptop „LAPTOP-STEFAN“ (Linux, Intel i7-8565U, 31 GB RAM, keine eigene Grafikkarte) mit Raummikrofon und Monitorlautsprechern.
- Nutzung: Dauerdialog am Schreibtisch; Mute, wenn andere sprechen; die Anzeige ist ein randloses Desktop-Fenster, bedienbar mit der Maus.

## Umfang
### MVP (Ausbaustufe 1 – Unterhaltung, ohne Werkzeuge)
- Spracheingabe mit lokaler Spracherkennung und Echo-Unterdrückung; Sprachausgabe mit lokaler männlicher deutscher Stimme.
- Dauerdialog ohne Aktivierungswort; unterbrechbar durch erneutes Sprechen; Befehle Mute, „Jarvis weiter“, Stopp.
- Drei Antwortmodi: kurz (1–3 Sätze, Langfassung auf der Anzeige), Schritt für Schritt, Gespräch (je Beitrag höchstens etwa 30 Sekunden); „kürzer“ und „ausführlicher“ per Zuruf.
- Anzeige als eigene Desktop-App (PySide6) mit Statusleiste (was Jarvis tut, Verbrauch, Restguthaben); der Hintergrund pulsiert blau, solange Jarvis spricht.
- Orchestrierung mit Claude Haiku, Eskalation an Sonnet oder Opus über einen Modell-Adapter.
- Gesprächsverlauf des Tages; nach 10 Minuten Pause wird aufgeräumt; „Was haben wir heute besprochen?“ zeigt den Verlauf.

### Später
- Stufe 2: erstes Werkzeug E-Mail (IMAP) mit Rechteprüfung („einmal fragen, dann merken“, auch mit Bedingungen) und Arbeitsansicht (Zeilennummern, Arbeitsdokument, Befehle).
- Stufe 3: Google-Kalender, Todo-Liste, Briefing, Obsidian, Internet, Dokumente (LibreOffice/Word), 3D-Modelle in der Anzeige, eigenes Postfach `jarvis@trinkert.de`.
- Stufe 4: SW-Factory, Handy, Aktenverwaltung, Erstellen und Ausführen von Programmen (abgeschottet), Suche nach vorhandenen MCP-Servern, Langzeitgedächtnis, offene Aufgaben.
- Stufe 5: Kamera, Gesten, Augmented Reality, Handy-App für unterwegs.
- Stufe 6: mehrere User (Rechte Creator, Admin, User, Gast), Erkennung an Stimme und Gesicht.
- Hardware- und 3D-Druck-Factory sowie Smart Home, sobald es sie gibt.

### Nicht Bestandteil
- Verkauf oder Betrieb für Dritte (ein Produkt würde nach einer Marktanalyse neu aufgesetzt).
- Diktatmodus und Aktivierungswort.
- Anzeige des erkannten Textes im Normalbetrieb (nur in einer ersten Debugphase).

## Rahmenbedingungen
- Plattform/Technik: Python-Kern und PySide6-Anzeige als getrennte Prozesse; Claude über das Agent SDK; Werkzeuge als MCP-Server; Spracherkennung lokal auf dem Prozessor (Auswahl per Spike); Piper als Stimme.
- Daten und Datenschutz: personenbezogene Daten (Mails, Termine, Gespräche) bleiben lokal unter `~/.local/share/jarvis/`; Cloud-KI (Claude) ist erlaubt; Gesprächsprotokolle werden 7 Tage aufbewahrt; Geheimnisse nur in `.env` (Entwicklung) bzw. KeePassXC.
- Zeit/Budget: Stufe 1 bis 2027-01-31; Betrieb nur aus dem 100-USD-Monatsguthaben des Max-Plans (kein Nachkauf); autarke Ticketläufe höchstens 5 USD je Ticket.
- Veröffentlichung/Lizenz: privates GitHub-Repository; Lizenzen nur für private Nutzung zu prüfen; der Name „Jarvis“ bleibt.
- Prozessstufe und Profile: MSDP Stufe M · agent-system + desktop.

## Risiken und offene Punkte
- Großer Umfang → strikte Ausbaustufen.
- Spracherkennung auf dem Laptop-Prozessor evtl. zu langsam; Echo bei Raummikrofon und Lautsprechern → Spike zu Beginn.
- Dauer-Zuhören: Jarvis kann auf Gespräche anderer reagieren; bis Stufe 6 gilt jede Stimme als Creator (bewusst akzeptiert).
- Monatsguthaben kann aufgebraucht werden oder seine Bedingungen ändern sich → Restguthaben sichtbar, Modell-Adapter.
- Prompt Injection über Mails, Webseiten und fremde MCP-Server → fremde Inhalte sind Daten, Rückfrage vor Aktionen.
- Offen: Todo-Tool-Schnittstelle (O-08), Auftraggeber-/Empfängerliste (O-09), Schnittstelle der Aktenverwaltung (O-10), weitere Workflows (O-11) – Zulieferungen für Stufe 3 und 4.
- Details: `docs/discovery/konzept.md` §13 und §15.

## Herkunft
- Abgeleitet aus `docs/projekt-idee.md`, `docs/requirements.md` und `docs/discovery/konzept.md` am 2026-12-16
- Review: <Kritiker am yyyy-mm-dd> · bestätigt: <Mensch am yyyy-mm-dd>
