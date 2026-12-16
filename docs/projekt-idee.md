Wie Jarvis aus IronMen

KI, die mit dem User kommuniziert und Aufgaben erfüllt. Eine separate KI, die orchestriert.
Randbedingung: 
- System soll komplett modular erstellt werden, so dass, Module nach und nach hinzugefügt werden können. Ggf. irgendwann auch mal verkaufen
- Verwendung von claude (?) über CLI oder API?
- Zur Orchestrierung eher ein kleines schnelles LLM verwenden, erst bei komplexen Aufgaben in die größeren LLMs wechseln, je nach komplexität


Basis:
- Spracherkennung (der erkannte Text wird nur in einer ersten Debugühase angezeigt, später gar nicht mehr)
- Sprachausgabe, Antworten werden immer sehr kurz gehalten (1-2 Sätze)
- Anzeige für 
      - Lange Ausgaben, wie entscheidungen
      - Docs, PDFs, Bilder
      - Anzeige kannn weitere Anzeigen aufmachen, also zb erste Anzeige zeigt Galerie von Bildern, 2. Anzeige ein spezielles Bild
      - Kamerabild mit einblednungen
      - Anzeige ist nach Bedarf 3 geteilt
         - Zeilennummern etc. um schnelles Navigieren zu ermöglichen (nur wenn notwendig)
         - Arbeitsdokument
         - Befehlsumfang zum bearbeiten (einfügen, löschen, ....)
- Es gibt Befehle (Mute, Jarvis Weiter => hier lauscht Jarvis solange bis das "Jarvis weiter" kommt) und weitere

Aufteilung in Fähigkeiten, Werkzeuge, Organisation, Administration, Workflows

Fähigkeiten: Möglichkieten mit User zu Interagieren
- Basis
- später: Gestensteuerung über Kamera
- später: zusätzliches alternatives Interface über App auf dem Handy

Werkzeuge: Aufgaben auszuführen mittels
- Augumented Reality (später wenn Kamera vorhanden), zb. Herz des Users wird dargestellt in anzeige
- emails verarbeiten (löschen, verschieben, beantworten mit spracheingabe und/oder mit Vorschlag jarvis,...)
- Zugriff auf kalender (termine lesen, inhalt lesen, neue Termine ersrstellen,...)
- Zugriff auf Todo Liste
- Zugriff auf Obsidian
- Zugriff auf Handy, wenn angeschlossen (Downloads, DCIM-Ordner, Spezielle Tools: Workflow-Tool von mir erstellt)
- Zugriff auf SW-Factory
- Zugriff auf Hardware-Factory
- Zugriff auf 3D-Druck-Factory
- Erstellung und Ausführung von Programmen allgemein
- Zugriff auf eiegene SW mittels einer API oder so (aktenamangementsystem)
- Erstellung von weiteren Werkzeugen möglich, zur erweiterung der Fähigkeiten
- Zugang zum Internet
- Dokuemnete (libreOffice bearbeiten)
- Identifikation von weiteren MCP-Servern im Internet bei der erstellung von neuen Werkzeugen (nicht alles neu machen)
- verwendung von bestehenden mcp-servern wie rea etc.

Organisation: Memory
- kurz und langzeitgedächtnis (wie langzeit umsetzen) => MEMORY.md
- Angaben zum User merken (Name, Vorlieben, wichitige Daten) => <user>.md
- Infrastruktur (rechner und umgebung, Heimnetzwerk, IPs, ssh-zugänge auf anderen rehcnern, was läuft wuaf anderen rechner wie und wo) => INFRASTRUCTURE.md
- Bisherige Aufagebn die nicht abgeschlossen ist, Status und Infos zum Weitermachen

Administration:
- Usermanagement über Rechte (Creator, Admin, User, Gast)
- Erkennung über Sprache, Gesicht

Workflows/UseCases:
- Briefing: Kalender und Todos einlesen und zusammenfassen