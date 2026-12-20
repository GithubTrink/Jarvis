# Jarvis – Anforderungen

| | |
|---|---|
| Stand | 2026-12-17 (5. Fassung: Automatisierung – Auslöser und Aufträge per Mail, Entscheidung PO 2026-12-17) |
| Status | Abgestimmt – bereit für den Projektstart; offen sind nur Zulieferungen für Stufe 3 und 4 |
| Quelle | [projekt-idee.md](projekt-idee.md) (Ausgangspunkt, bleibt unverändert) |
| Prüfbare Baseline Stufe 1 | `requirements/system.yaml` (SYS-REQ) und `requirements/software.yaml` (SWR, mit Akzeptanzkriterium und Verifikation) – Gate G1 freigegeben durch PO am 2026-12-16 |
| Konzept, Entscheidungen, offene Punkte | [discovery/konzept.md](discovery/konzept.md) |
| Fragen und Antworten (Archiv) | [discovery/fragen-antworten.md](discovery/fragen-antworten.md) |

## 1 Zweck

Jarvis ist ein privater, persönlicher Assistent, den man über Sprache bedient. Nach dem Start führt er einen fortlaufenden Dialog mit dem User. Er antwortet kurz und bereitet Ausführliches in einer eigenen Desktop-Anzeige auf. Schrittweise lernt er, Aufgaben mit Werkzeugen wie E-Mail, Kalender, Obsidian oder den eigenen Fabriken zu erledigen. Ein Orchestrator entscheidet, welches Modell und welches Werkzeug eine Anfrage bearbeitet. Das System ist modular aufgebaut: Fähigkeiten, Werkzeuge und Workflows kommen nach und nach hinzu.

### Lesehilfe

- **Prio:** M = Muss, S = Soll, K = Kann
- **Stufe:** Ausbaustufe 1–6, siehe Abschnitt 8
- **Bezug:** F-xx verweist auf die beantwortete Frage in [fragen-antworten.md](discovery/fragen-antworten.md), O-xx auf einen noch offenen Punkt in [konzept.md](discovery/konzept.md#15-noch-offene-punkte). Solange ein O-Punkt offen ist, ist die Anforderung in diesem Detail ein Vorschlag.
- **Entfallen:** Anforderungen, die durch eine Entscheidung weggefallen sind, behalten ihre Nummer und sind als entfallen markiert.

## 2 Begriffe

| Begriff | Bedeutung |
|---|---|
| Kern | Der feste Teil von Jarvis: Sprachkette, Befehle, Orchestrator, Rechteprüfung, Gedächtnis, Protokoll |
| Dialog | Das fortlaufende Gespräch zwischen User und Jarvis nach dem Start. Es endet nie; es wird aufgeräumt und laufend zusammengefasst. |
| Verlauf | Die gespeicherte Geschichte des Dialogs: dauerhafte Zusammenfassungen und, für kurze Zeit, der Wortlaut |
| Mute-Zustand | Jarvis hört nur noch auf „Jarvis weiter“ und reagiert auf nichts anderes. |
| Antwortmodus | Wie ausführlich Jarvis spricht: **kurz** (Standard), **Schritt für Schritt** oder **Gespräch** (Abschnitt 4.1) |
| Orchestrator | Nimmt jede Eingabe an, erkennt die Absicht und gibt sie an Befehl, Werkzeug, Workflow oder ein größeres Modell weiter |
| Modul | Erweiterung, die ohne Änderung am Kern hinzukommt. Arten: Fähigkeit, Werkzeug, Workflow |
| Fähigkeit | Weg, mit dem User zu interagieren (Sprache, Anzeige, Gesten, Handy-App) |
| Werkzeug | Zugriff auf ein System, mit dem Jarvis Aufgaben erledigt (E-Mail, Kalender, Fabriken …) |
| Workflow | Fester Ablauf aus mehreren Schritten und Werkzeugen (z. B. Briefing) |
| Befehl | Festes Sprachkommando, das ohne Sprachmodell sofort ausgeführt wird (z. B. Mute) |
| Anzeige | Eigene Desktop-App, die nur anzeigt: ausführliche Antworten aufbereitet, dazu Status und Kosten |
| Rechteentscheidung | Die gespeicherte Regel, wie Jarvis mit einer Aktion verfährt (erlauben, fragen, verweigern), gegebenenfalls mit Bedingungen. Sie wird beim ersten Auftreten einmal erfragt. |

## 3 Randbedingungen

| ID | Randbedingung | Bezug |
|---|---|---|
| RB-01 | Jede Fähigkeit, jedes Werkzeug und jeder Workflow ist ein eigenes Modul. Module lassen sich ohne Änderung am Kern hinzufügen, entfernen und ein- oder ausschalten. | – |
| RB-02 | Jarvis ist ein privates Werkzeug für den Creator und höchstens seine Familie. Ein Verkauf ist kein Ziel dieses Projekts; er würde nach einer Marktanalyse neu aufgesetzt. Verkaufbarkeit ist daher kein Kriterium. | F-01, F-02 |
| RB-03 | Die Sprachmodelle kommen zunächst von Claude: Claude-API bzw. Agent SDK mit dem API-Schlüssel der API-Organisation, die mit dem Max-Abo verknüpft ist (100 $ Guthaben je Monat). Der Modellzugang ist hinter einer eigenen Schnittstelle gekapselt, damit später andere Anbieter, z. B. über OpenRouter, möglich sind. | F-09, F-12 |
| RB-04 | Gestufte Modellwahl: Claude Haiku orchestriert. Größere Modelle kommen nur bei komplexen Aufgaben zum Einsatz. | F-10 |
| RB-05 | Vorhandenes wird wiederverwendet statt neu gebaut. Bevor ein Werkzeug neu entsteht, wird nach einem vorhandenen MCP-Server gesucht. | F-46 |
| RB-06 | Jarvis läuft auf dem Linux-Arbeitsrechner, einem Laptop (Intel i7-8565U, 31 GB) ohne leistungsfähige GPU. Die Spracherkennung läuft daher auf der CPU oder als Cloud-Dienst. | F-05 |
| RB-07 | Stufe 1 und 1a enthalten keine Werkzeuge der Arbeitsspur: Jarvis unterhält sich und hinterlässt Ergebnisse über lokale Aktionen des Kerns (Dateiausgabe, Verlauf zeigen). Werkzeuge kommen ab Stufe 2, zuerst am Beispiel E-Mail. | F-03, DEC-006 |
| RB-08 | Kern und Anzeige werden in Python entwickelt, die Anzeige mit PySide6. Vorgehen nach MSDP, Stufe M. | F-19, F-43 |

## 4 Funktionale Anforderungen

### 4.1 Spracheingabe, Sprachausgabe und Antwortlänge (SPR)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| SPR-01 | Nach dem Start führt Jarvis einen fortlaufenden 1:1-Dialog mit dem User. Ein Aktivierungswort gibt es nicht. | M | 1 | F-13 |
| SPR-02 | Die Spracherkennung wandelt Gesprochenes in Text um: Deutsch, einschließlich eingestreuter englischer Fachbegriffe. | M | 1 | F-04, F-14 |
| SPR-03 | Im Debugmodus zeigt die Anzeige den erkannten Text. Im Normalbetrieb wird er nicht laufend angezeigt; der Verlauf ist auf Wunsch abrufbar (ANZ-13). | M | 1 | F-18 |
| SPR-04 | **Antwortmodus „kurz“ (Standard):** Jarvis fasst jede Antwort gesprochen in 1–3 Sätzen zusammen. Die ausführliche Antwort erscheint aufbereitet auf der Anzeige (ANZ-02); die Sprachausgabe weist darauf hin. | M | 1 | – |
| SPR-05 | Der Dialog ist jederzeit unterbrechbar: Spricht der User, während Jarvis spricht oder arbeitet, verstummt Jarvis und hört zu. | M | 1 | – |
| SPR-06 | Dauert die Bearbeitung länger, zeigt die Anzeige kurz, dass Jarvis arbeitet (z. B. „Ich denke …“); gesprochen wird das nicht. | S | 1 | – |
| SPR-07 | Ist eine Anfrage unklar, fragt Jarvis kurz nach, statt zu raten. | M | 1 | – |
| SPR-08 | Jarvis hält seine eigene Sprachausgabe nicht für eine Eingabe des Users (Echo-Unterdrückung). Das muss mit Raummikrofon und Monitorlautsprechern funktionieren. | M | 1 | F-06 |
| SPR-09 | **Antwortmodus „Schritt für Schritt“:** Wünscht der User eine ausführliche Erklärung wie eine Schritt-für-Schritt-Anleitung, erklärt Jarvis wirklich schrittweise: Er spricht immer nur einen Schritt und wartet, bis der User weitergehen will („weiter“, „fertig“) oder eine Frage stellt. Die Anzeige zeigt alle Schritte, der aktuelle ist hervorgehoben (ANZ-12). | M | 1 | F-50 |
| SPR-10 | **Antwortmodus „Gespräch“:** Geht der User mit Jarvis in einen Dialog, der teilweise längere Antworten braucht, darf Jarvis länger sprechen – je Beitrag höchstens etwa 30 Sekunden, dann eine Pause zum Einhaken. Ist das Thema abgeschlossen, kehrt er zum Modus „kurz“ zurück. | M | 1 | F-50 |
| SPR-11 | Jarvis erkennt den passenden Antwortmodus selbst und sagt einen Wechsel kurz an. Der User kann ihn jederzeit ändern („kürzer“, „ausführlicher“, „Schritt für Schritt“). | M | 1 | F-50 |
| SPR-12 | Die Sprachausgabe läuft lokal, mit einer männlichen deutschen Stimme. | M | 1 | F-14 |

### 4.2 Befehle (BEF)

Befehle werden lokal und ohne Sprachmodell erkannt und sofort ausgeführt.

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| BEF-01 | **Mute:** Jarvis hört nur noch auf „Jarvis weiter“ und setzt danach den Dialog fort. Der Mute-Zustand ist jederzeit sichtbar. | M | 1 | F-16 |
| BEF-02 | *Entfallen:* Einen Diktatmodus gibt es nicht. Längere Eingaben sind über den unterbrechbaren Dialog (SPR-05) abgedeckt. | – | – | F-15 |
| BEF-03 | **„Jarvis stopp“:** beendet die laufende Sprachausgabe und bricht die laufende Aufgabe ab. | M | 1 | – |
| BEF-04 | Weitere Befehle: Wiederholen, Lauter, Leiser, Zurück, Anzeige schließen, Debug an/aus, Hilfe. Einen Befehl zum Beenden von Jarvis gibt es nicht. | S | 1 | F-17 |
| BEF-05 | Module können eigene Befehle anmelden. | S | 3 | – |
| BEF-06 | Auf Nachfrage zeigt Jarvis die Liste der verfügbaren Befehle. | S | 1 | – |
| BEF-07 | Im Modus „Schritt für Schritt“ gelten zusätzlich: weiter, zurück, nochmal, „Schritt n“, beenden. | M | 1 | F-50 |

### 4.3 Anzeige (ANZ)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| ANZ-01 | Eine **Statusleiste** oberhalb der Anzeige ist dauerhaft sichtbar und bewusst etwas größer. Sie zeigt, was Jarvis gerade macht (zuhören, arbeiten – mit kurzer Angabe woran –, sprechen, Mute), den Antwortmodus sowie Verbrauch heute und im Monat und das Restguthaben. | M | 1 | F-49, F-50 |
| ANZ-02 | **Ausführliche Antworten aufbereitet:** Die Langfassung jeder Antwort erscheint gegliedert auf der Anzeige – mit Überschriften, Listen, Tabellen, Code-Blöcken oder Entscheidungsvorlagen, je nach Inhalt. Sie ist kein abgeschriebener Sprechtext. | M | 1 | – |
| ANZ-03 | Die Anzeige stellt Dokumente und Modelle dar: PDF, JPG, PNG, SVG, STL und FreeCAD (nur ansehen) sowie Markdown, Text, LibreOffice und Word. Weitere Formate kommen über Module dazu. | M | 3 | F-21 |
| ANZ-04 | Eine Anzeige kann weitere Anzeigen öffnen, z. B. zuerst eine Bildergalerie, dann ein einzelnes Bild. Jede weitere Anzeige ist ein eigenes rahmenloses Fenster. Öffnen, Schließen und Zurück gehen per Sprache und per Maus. | M | 3 | F-20 |
| ANZ-05 | Einträge in Listen und Galerien sind nummeriert, damit man sie per Sprache ansprechen kann („Bild 3“). | S | 3 | – |
| ANZ-06 | Bei Bedarf teilt sich die Anzeige in drei Bereiche: (a) Navigationshilfe wie Zeilennummern, nur wenn nötig, (b) das Arbeitsdokument, (c) die verfügbaren Bearbeitungsbefehle (einfügen, löschen, ersetzen, verschieben …). | M | 2 | – |
| ANZ-07 | Das Arbeitsdokument lässt sich per Sprache bearbeiten („Zeile 12 löschen“, „nach Zeile 5 einfügen: …“). Bearbeitbar sind Markdown, Text, LibreOffice und Word; bei LibreOffice und Word sind Absätze nummeriert. Jede Änderung ist rückgängig machbar. | M | 2 | F-21 |
| ANZ-08 | Die Anzeige kann ein Kamerabild mit Einblendungen zeigen. | K | 5 | F-08 |
| ANZ-09 | Die Anzeige ist eine eigene Desktop-App (PySide6), die nur anzeigt – ohne Menüs, Symbolleisten oder Fensterrahmen. Sie darf einen ganzen Monitor füllen. | M | 1 | F-07, F-19 |
| ANZ-10 | Die Anzeige lässt sich mit der Maus bedienen, z. B. ein gerendertes 3D-Modell drehen und zoomen. Später übernehmen Gesten diese Bedienung (FAE-02). | S | 3 | – |
| ANZ-11 | Während der Sprachausgabe pulsiert der Ring der Anzeige blau mit fester, sanfter Periode (2 × 450 ms), ohne harte Lichtblitze (≤ 3 Wechsel/s); die Kopplung an die Lautstärke folgt nach der letzten Ausbaustufe (DEC-012, TASK-178). | M | 1 | F-49; Ring statt Hintergrund: PO 2026-12-18, TASK-090/TASK-034 |
| ANZ-12 | **Schrittansicht:** Im Modus „Schritt für Schritt“ zeigt die Anzeige alle Schritte nummeriert, hebt den aktuellen hervor und markiert erledigte. | M | 1 | F-50 |
| ANZ-13 | **Verlauf ansehen:** Auf Wunsch zeigt die Anzeige den Gesprächsverlauf scrollbar in einem eigenen Fenster. Ist unklar, welcher Teil gemeint ist, fragt Jarvis nach Zeitraum (heute, gestern …) oder Thema und stellt den Teil zusammen. | M | 1 | F-18 |

### 4.4 Orchestrierung (ORC)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| ORC-01 | Der Orchestrator nimmt jede Eingabe an, erkennt die Absicht und leitet sie weiter: in Stufe 1 an Befehl oder Modell, ab Stufe 2 auch an Werkzeuge und Workflows. | M | 1 | – |
| ORC-02 | Einfache Anfragen bearbeitet Claude Haiku, komplexe ein größeres Modell. Die Kriterien dafür sind konfigurierbar. | M | 1 | F-10 |
| ORC-03 | Ist sich das kleine Modell unsicher, gibt es an das größere weiter, statt zu raten. | M | 1 | – |
| ORC-04 | Lange Aufgaben laufen im Hintergrund. Jarvis bleibt ansprechbar und meldet, wenn eine Aufgabe fertig ist. | S | 4 | – |
| ORC-05 | Die Kosten jeder Anfrage werden sofort aus dem Tokenverbrauch berechnet, als Schätzung gekennzeichnet und angezeigt (ANZ-01); ab Stufe 2 werden sie mit den Kostenangaben des Anbieters abgeglichen. Der Abrechnungsmonat beginnt am 11. Es gibt keine Kostenwarnung, keine Sperre und keinen Ausweichzugang bei Kosten (PO 2026-12-19, DEC-007); Summen je Tag und Abrechnungsmonat werden angezeigt. Claude-Guthaben wird nicht zugekauft (keine automatische Aufladung). | M | 1 | F-09 |
| ORC-06 | Jede Antwort eines Modells besteht aus zwei Teilen: dem Sprechtext passend zum Antwortmodus und der aufbereiteten Langfassung für die Anzeige. | M | 1 | – |
| ORC-07 | **Freier Modellzugang für Hintergrundaufgaben:** Die Gedächtnis-KI nutzt freie Modelle von OpenRouter. Katalog der freien Modelle, Verfügbarkeitsprüfung, Auswahl nach einer konfigurierbaren Rangliste (ohne Codeänderung), Rückfall bei Ausfall, Fehlerdeutung (400/401/402/404/429/5xx), Tages- und Minutengrenzen. Der Dialog nutzt diesen Zugang nicht. | M | 1a | DEC-005, DEC-006, ARCH-011 |

### 4.5 Fähigkeiten (FAE)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| FAE-01 | Basis: Sprache und Anzeige (Abschnitte 4.1–4.3) | M | 1 | – |
| FAE-02 | Gestensteuerung über die Kamera (zunächst die eingebaute, später eine USB-Kamera), z. B. 3D-Modell drehen, Galerie blättern | K | 5 | F-08 |
| FAE-03 | Handy-App für Android als zusätzliche Bedienung (Text und Sprache), auch von unterwegs | K | 5 | F-26 |

### 4.5a Arbeitsspur (ARB)

Entscheidung PO 2026-12-18 (DEC-004, ARCH-010): Werkzeuge laufen in einer Arbeitsspur neben dem schnellen Dialog.

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| ARB-01 | Die schnelle Spur erkennt Anfragen, die Werkzeuge brauchen, und gibt sie als Auftrag an die Arbeitsspur ab; sie bestätigt in unter 2 s („Ich kümmere mich darum“). | M | 2 | ARCH-010 |
| ARB-02 | Die Arbeitsspur läuft als eigener Hintergrundprozess mit eigener Konfiguration; Einstellungen, Hooks, Skills und MCP-Server aus `~/.claude` oder dem Arbeitsordner wirken nicht hinein. Die Version der Laufzeit ist festgelegt. | M | 2 | ARCH-010 |
| ARB-03 | Fortschritt und Ergebnis erscheinen in der Anzeige; die Kurzfassung des Ergebnisses wird gesprochen. Während der Arbeit bleibt der Dialog der schnellen Spur nutzbar. | M | 2 | ARCH-010 |
| ARB-04 | „Stopp“ bricht die laufende Arbeit sauber ab. | M | 2 | SWR-CORE-009 |
| ARB-05 | Jeder Werkzeugaufruf der Arbeitsspur läuft über Jarvis' Rechteprüfung (Rückruf); Verweigern-Regeln gelten immer; Fragen an den User gehen per Stimme oder Klick (SIC-04, SIC-08, SIC-12). | M | 2 | ARCH-010 |
| ARB-07 | Der Kern führt ein Auftragsbuch (Ziel, Prüfkriterium, Stand, Ergebnis), prüft Ergebnisse, erteilt bei Bedarf höchstens zwei Folgeaufträge und meldet „erledigt“ erst nach bestandener Prüfung; offene Aufträge überstehen einen Neustart. | M | 2 | ARCH-010 |
| ARB-08 | **Dateien und Ordner:** Die Arbeitsspur kann Dateien und Ordner lesen, schreiben und löschen, nur unter dem Wurzelordner und außerhalb der Sperrliste (SIC-24); Löschen ist erlaubt, ohne Rückfrage (PO 2026-12-19); jede Aktion wird protokolliert (SIC-25). | M | 2 | PO 2026-12-19 |
| ARB-09 | **Systemadministration per Bash:** Die Arbeitsspur führt Bash-Kommandos aus, um das System zu administrieren; Kritisch sind nur `sudo`, `shutdown`, `reboot` (SIC-25); jedes Kommando läuft durch die Rechteprüfung (SIC-04). | M | 2 | PO 2026-12-19 |
| ARB-06 | Die Kosten der Arbeitsspur werden erfasst und in der Statusleiste mit den Dialogkosten gezeigt; die Art der Abrechnung (Abo oder API-Guthaben) wird vor dem Einbau geklärt. | M | 2 | ARCH-010 |

### 4.6 Werkzeuge (WZ)

Stufe 1 hat keine Werkzeuge (RB-07). Erstes Werkzeug ist E-Mail in Stufe 2.

| ID | Werkzeug | Funktionen | Prio | Stufe | Bezug |
|---|---|---|---|---|---|
| WZ-01 | Kalender | Google Kalender (Konto `stefan.trinkert@googlemail.com`): Termine und deren Inhalt lesen; Termine anlegen und ändern | M | 3 | F-23 |
| WZ-02 | Todo-Liste | Obsidian und eigenes Tool auf eigenem Webserver (Web-API): lesen, anlegen, abhaken | M | 3 | F-24, O-08 |
| WZ-03 | E-Mail lesen | IMAP-Konten: lesen, zusammenfassen, suchen | M | 2 | F-22 |
| WZ-04 | E-Mail bearbeiten | löschen, verschieben, beantworten per Spracheingabe oder mit einem Vorschlag von Jarvis | M | 2 | F-22 |
| WZ-05 | Obsidian | Vault `~/Dokumente/Obsidian`: lesen, suchen, Notizen anlegen, ergänzen und löschen | S | 3 | F-25 |
| WZ-06 | Internet | suchen, Seiten lesen und zusammenfassen; auch handeln: Formulare ausfüllen, sich anmelden, bestellen | S | 3 | F-32 |
| WZ-07 | Dokumente | Markdown, Text, LibreOffice und Word öffnen, bearbeiten, erzeugen | S | 3 | F-21 |
| WZ-08 | Handy (Android) | über WLAN, auch von unterwegs: Downloads- und DCIM-Ordner, eigene Workflow-Tools (z. B. MemoryManager), Daten verarbeiten | S | 4 | F-26 |
| WZ-09 | SW-Factory (MSDP) | Status abfragen, Tickets anlegen, Läufe starten, Dashboards zeigen | S | 4 | F-27 |
| WZ-10 | Hardware-Factory | entsteht erst, nach dem Vorbild von MSDP | K | 4 oder später | F-28 |
| WZ-11 | 3D-Druck-Factory | entsteht erst, nach dem Vorbild von MSDP | K | 4 oder später | F-28 |
| WZ-12 | Aktenmanagementsystem (eigene Software) | über eine API, die noch erstellt wird: Dokumente suchen, anzeigen, ablegen, löschen | S | 4 | F-29, O-10 |
| WZ-13 | Programme | Programme erstellen und auf dem Linux-Arbeitsrechner ausführen, mit Netzzugriff | S | 4 | F-30 |
| WZ-14 | Werkzeugbau | Jarvis erstellt neue Werkzeuge und erweitert so seine Fähigkeiten. Vorher sucht er nach einem vorhandenen MCP-Server (WZ-16). Ein neues Werkzeug wird erst nach Test und Freigabe durch den Creator aktiv. MSDP ist dafür möglich, aber nicht zwingend. | K | 4 | F-31 |
| WZ-15 | Augmented Reality | Einblendungen ins Kamerabild, z. B. das Herz des Users | K | 5 | F-08 |
| WZ-16 | MCP-Server suchen | Für eine neue Aufgabe sucht Jarvis in MCP-Verzeichnissen und auf GitHub nach passenden Servern und schlägt sie mit Quelle, Lizenz, Funktionen, benötigten Rechten und Datenversand an Dritte vor. | S | 4 | F-46 |
| WZ-17 | MCP-Server einbinden | Vorhandene MCP-Server – eigene und fremde – lassen sich als Werkzeug-Modul einbinden, ohne Änderung am Kern. Eingebunden werden mem0 (nur als Zugang zu bestehenden Erinnerungen), rea, WhatsApp und die Bilderzeugung. | M | 2 | F-45 |
| WZ-18 | Eigene E-Mail-Adresse | `jarvis@trinkert.de` (Strato, IMAP/SMTP): Ergebnisse senden, Aufträge annehmen, mit Dritten korrespondieren – gesteuert über eine Auftraggeber- und eine Empfängerliste (SIC-07). | M | 3 | F-47, O-09 |
| WZ-19 | Smart Home | Licht, Heizung usw.; eine Zentrale gibt es noch nicht. Die Architektur bleibt dafür offen. | K | später | F-42 |

### 4.7 Gedächtnis (MEM)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| MEM-01 | **Kurzzeitgedächtnis:** Jarvis kennt den Verlauf des Dialogs. Bezüge wie „und was meinst du dazu?“ funktionieren. Der Dialog endet nie. Wird der Kontext zu groß, verdichtet Jarvis ältere Teile auch zwischendurch. | M | 1 | – |
| MEM-02 | **Langzeitgedächtnis** in lesbaren Markdown-Dateien (`MEMORY.md`) auf der lokalen SSD, die der User einsehen und ändern kann | M | 1 | F-33 |
| MEM-03 | **Nutzerprofil** je User (`<user>.md`): Name, Vorlieben, wichtige Daten | M | 1 | – |
| MEM-04 | Jarvis durchsucht Langzeitgedächtnis und Verlauf auch nach Bedeutung statt nur nach Wortlaut (lokaler Suchindex). | S | 4 | F-33 |
| MEM-05 | **Infrastrukturwissen** (`INFRASTRUCTURE.md`): Rechner, Heimnetz, IPs, welche Dienste wo und wie laufen – **ohne Zugangsdaten** | S | 4 | – |
| MEM-06 | Zugangsdaten (SSH-Schlüssel, Passwörter, Tokens, auch der API-Schlüssel) liegen nur in KeePassXC, nie in Gedächtnisdateien oder im Kontext eines Modells. | M | 2 | F-34 |
| MEM-07 | **Offene Aufgaben:** Jarvis merkt sich nicht abgeschlossene Aufgaben mit Status und allem, was zum Weitermachen nötig ist („Jarvis, wo waren wir?“). Sie erscheinen in der gemeinsamen Aufgabenübersicht (WF-05). | S | 4 | – |
| MEM-08 | Auf Zuruf vergisst Jarvis bestimmte Einträge. | S | 4 | F-35 |
| MEM-09 | Das Gedächtnis ist je User getrennt. Ein User hat keinen Zugriff auf das Gedächtnis anderer. | M | 6 | – |
| MEM-10 | **Aufräumen:** Nach 10 Minuten Pause fasst Jarvis den Abschnitt seit dem letzten Aufräumen zusammen, übernimmt Wichtiges ins Langzeitgedächtnis und verkleinert den Kontext. Der Dialog läuft danach nahtlos weiter. | M | 1 | – |
| MEM-11 | **Verlauf:** Die Zusammenfassungen ergeben je Tag eine dauerhafte Tageszusammenfassung mit Themenliste. Der Wortlaut wird nur 7 Tage aufbewahrt, danach bleibt die Zusammenfassung. | M | 1 | F-18, F-39 |
| MEM-12 | Gedächtnis und Verlauf werden nächtlich auf das Netzlaufwerk gesichert. | S | 1 | F-33 |
| MEM-13 | **Tags (Metadaten):** Zu jeder Anfrage und jeder Aussage von Jarvis entstehen Stichworte zum Thema. Sie stehen im Verlauf, nicht in der Anzeige. Bereits verwendete Tags werden bevorzugt, neue dürfen ergänzt werden; Normalform und Tag-Register liegen im Kern. Ohne Modell greift ein lokaler Rückfall. | M | 1a | PO 2026-12-19, ARCH-011 |
| MEM-14 | **Themenbaum:** Das Gedächtnis (`MEMORY.md`) listet die Themen; Details und Unterthemen liegen in weiteren `memory_….md`-Dateien, die die Gedächtnis-KI anlegt, teilt, zusammenführt und archiviert. Nichts wird ohne Journal entfernt. Neue Themen dürfen ohne Obergrenze direkt angelegt werden; neue Bereiche (oberste Ebene) erkennt die KI selbst, legt sie aber nur als Vorschlag an, den der PO bestätigt. | M | 1a | PO 2026-12-19, DEC-006 |
| MEM-15 | **Gedächtnis-KI:** Ein vom Dialog entkoppelter eigener Prozess ordnet Verlauf und Gedächtnis (Aufräumen nach 10 Minuten Pause, Clustern nach Tags, Themendateien). Sie blockiert den Dialog nie; bei Ausfall greift das bisherige lokale Verfahren (MEM-10) folgenlos. Strukturelle Umbauten erfolgen direkt (DEC-006). | M | 1a | DEC-006 |
| MEM-16 | **Obsidian-tauglich:** Der Gedächtnisbaum `~/.jarvis/brain/` (mit `memory/` und `verlauf/`) ist ein Obsidian-Vault (Eigenschaften, Tags, Wikilinks). Der Mensch kann ihn ansehen und ändern; bei Konflikten gewinnt der Mensch; `.obsidian/` verändert Jarvis nie. | M | 1a | PO 2026-12-19, DEC-006 · Prüfung und Nachweis: TASK-131, `tests/test_vaultpruefer.py` (Prüfer, Eigenschaftstest); Sichtprüfung in Obsidian: TASK-137 |
| MEM-17 | **Themenabruf:** „Was weißt du über …?“ liest die passende Themendatei; der Prompt enthält die Themenliste statt des ganzen Gedächtnisses. | S | 1a | ARCH-011 |

### 4.7a Dateiausgabe (AUS)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| AUS-01 | Auf Zuruf („Schreib das als Datei“) legt Jarvis eine neue Datei im Ausgabeordner `NetworkDrives/Data/JarvisOut` ab. Standardformate sind Markdown und PDF, andere Formate nur auf Wunsch. Inhalt ist die Langfassung; das Modell liefert nur Titel und Format, nie einen Pfad. | M | 1a | PO 2026-12-19 |
| AUS-02 | Jede Ausgabe steht in einem Ausgabejournal (Zeit, Name, Format, Größe) ohne Inhalt; die Anzeige meldet „Datei gespeichert“. | S | 1a | ARCH-011 |
| AUS-03 | Die Anzeige kann später SVG-Dateien darstellen (Wert `svg` im Anzeigeformat reserviert, nur ohne Skripte und externe Verweise). | K | 3 | PO 2026-12-19, SIC-23 |

### 4.8 Administration (ADM)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| ADM-01 | Rollen Creator, Admin, User und Gast mit Rechten je Werkzeug und Aktion. User sind Familienmitglieder. Bis Stufe 5 gibt es nur den Creator. | M | 6 | F-36 |
| ADM-02 | Jarvis erkennt an der Stimme, wer spricht. | S | 6 | – |
| ADM-03 | Jarvis erkennt am Gesicht, wer vor der Kamera steht. | S | 6 | F-08 |
| ADM-04 | Erkennung über Stimme und Gesicht genügt vorerst auch für kritische Aktionen. Ein Zweitfaktor kann später ergänzt werden. | K | später | F-38 |
| ADM-05 | Wer nicht erkannt wird, gilt als Gast. Gäste haben vorerst keinen Zugriff; Jarvis antwortet ihnen nur mit einem kurzen Hinweis. | M | 6 | F-36 |
| ADM-06 | Creator und Admin verwalten Nutzer und Rechte. | M | 6 | – |

### 4.9 Workflows (WF)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| WF-01 | **Briefing auf Zuruf:** Jarvis liest Kalender und Todos ein und fasst sie kurz gesprochen zusammen; die Details stehen auf der Anzeige. Weitere Inhalte (z. B. Wetter, wichtige Mails, Status der Fabriken) lassen sich individuell festlegen. | M | 3 | F-40 |
| WF-02 | Weitere Workflows lassen sich als Modul definieren. Man löst sie per Sprache oder automatisch über einen Auslöser aus (WF-03). | M | 3 | F-40, F-41, O-11, PO 2026-12-17 |
| WF-03 | **Automatisierung:** Solange der Rechner läuft, lässt sich jeder Workflow (z. B. das Briefing) und jede wiederkehrende Aufgabe an einen Auslöser koppeln: <br>**Zeit:** einmalig oder wiederkehrend (z. B. werktags 8:00). <br>**Neue Mail** im Jarvis-Postfach (WZ-18). <br>**Kalenderereignis**, z. B. 15 Minuten vor einem Termin. <br>**Änderung** in einer Datei oder einem Ordner. <br>Auslöser lassen sich per Sprache anlegen, anzeigen, ändern, pausieren und löschen. Automatische Aufgaben laufen im Hintergrund; Jarvis bleibt ansprechbar. Jede automatische Ausführung steht mit Auslöser, Ergebnis und Zeit im Verlauf. <br>**Verpasste Zeitpunkte** (Rechner war aus) holt Jarvis nach dem Start nach – mit niedriger Priorität, damit weder der Rechner noch der Dialog ausgebremst werden, und je Aufgabe nur einmal, auch wenn mehrere Zeitpunkte verstrichen sind. | M | 3 | PO 2026-12-17 |
| WF-04 | **Aufträge per Mail:** Jarvis ruft das Jarvis-Postfach regelmäßig ab (Abstand einstellbar). Enthält eine Mail eines Auftraggebers (SIC-07) Aufgaben, erledigt Jarvis sie und meldet das Ergebnis per Mail an den Auftraggeber zurück – auch, was nicht erledigt wurde, mit Grund. | M | 3 | F-47, PO 2026-12-17 |
| WF-05 | **Aufgabenübersicht:** Jarvis zeigt alle von ihm übernommenen Aufgaben in **einer** Übersicht strukturiert auf der Anzeige – automatische Aufgaben mit ihren Auslösern, Aufträge per Mail und (sobald MEM-07 umgesetzt ist) offene Aufgaben aus dem Dialog. Je Aufgabe: Bezeichnung, Herkunft (Auslöser, Auftraggeber bzw. Gespräch), Status (geplant, nachzuholen, läuft, unterbrochen, erledigt, nicht erledigt mit Grund), letzte und nächste Ausführung, Ergebnis. Abrufbar per Sprache („Welche Aufgaben hast du?“) und filterbar nach Status. | M | 3 | PO 2026-12-17, MEM-07 |

### 4.10 Erweiterbarkeit (EXT)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| EXT-01 | Alle Werkzeuge sind über eine einheitliche Schnittstelle angebunden (MCP). | M | 2 | – |
| EXT-02 | Module lassen sich per Konfiguration einzeln ein- und ausschalten. | M | 2 | – |
| EXT-03 | Jedes Modul meldet selbst an, was es kann, welche Befehle es bringt und welche Rechte es braucht. | S | 3 | – |
| EXT-04 | *Entfallen:* Module einzeln lizenzieren – Jarvis ist ein privates Werkzeug. | – | – | F-01 |

## 5 Nichtfunktionale Anforderungen (NFA)

Die Zahlen sind Vorschläge. Sie werden mit dem ersten Prototyp überprüft.

| ID | Anforderung | Bezug |
|---|---|---|
| NFA-01 | **Antwortzeit:** Befehle wirken in unter 0,5 s, nachdem die Spracherkennung sie geliefert hat. Bei einfachen Anfragen beginnt die gesprochene Antwort nach unter 2 s. Dauert eine Anfrage länger als 3 s, zeigt die Anzeige eine kurze Meldung. | F-14 |
| NFA-02 | **Mute-Zustand:** „Jarvis weiter“ wird im ruhigen Raum zu über 95 % erkannt; höchstens eine Fehlauslösung pro Tag. | – |
| NFA-03 | **Datenschutz:** Audio wird möglichst lokal verarbeitet. Wird eine Cloud-Spracherkennung genutzt, gehen nur erkannte Sprachabschnitte hinaus, keine Daueraufnahme; im Mute-Zustand nichts. Audio wird nur im Debugmodus gespeichert. | – |
| NFA-04 | **Sicherheit:** Rechteentscheidungen nach Abschnitt 6; jedes Modul bekommt nur die Rechte, die es braucht. | F-37 |
| NFA-05 | **Verfügbarkeit:** Jarvis wird gestartet (von Hand oder per Autostart) und läuft danach dauerhaft. Nach einem Absturz startet er selbst neu und setzt den Dialog fort. Fällt ein Modul oder die Anzeige aus, läuft der Rest weiter. | – |
| NFA-06 | **Offline:** Ohne Internet funktionieren Befehle und Statusleiste weiter; Jarvis meldet verständlich, was gerade nicht geht. | F-11 |
| NFA-07 | **Kosten:** Verbrauch und Restguthaben sind von Anfang an sichtbar; es wird nichts zugekauft. | F-09 |
| NFA-08 | **Nachvollziehbarkeit:** Ein lokales Protokoll hält je Anfrage fest: Weg, Modell, Antwortmodus, Werkzeugaufrufe, angewandte Rechteentscheidung und Kosten. Es wird 7 Tage aufbewahrt; Kostensummen je Tag und Monat bleiben. Im Debugmodus ist eine längere Aufbewahrung zuschaltbar. | F-39 |
| NFA-09 | **Sprache:** Deutsch mit englischen Fachbegriffen; weitere Sprachen sollen später ohne Umbau möglich sein. | F-04 |
| NFA-10 | **Lizenzen:** Komponenten müssen die private Nutzung erlauben. | F-01 |
| NFA-11 | **Konfiguration:** in lesbaren Dateien; Module, Befehle, Rechte, Antwortlängen und Modellwahl lassen sich ohne Codeänderung anpassen. | – |
| NFA-12 | **Anbieterunabhängigkeit:** Ein Wechsel des Modellanbieters betrifft nur den Modellzugang, nicht Werkzeuge, Rechteprüfung oder Gedächtnis. | F-12 |
| NFA-13 | **Performance des Gedächtnisses:** Gedächtnis, Verlauf und Suchindex liegen auf der lokalen SSD; eine Suche dauert unter 0,2 s. | F-33 |

## 6 Sicherheitsanforderungen (SIC)

| ID | Anforderung | Prio | Stufe | Bezug |
|---|---|---|---|---|
| SIC-01 | Jede Aktion hat eine Risikostufe; sie bestimmt die **vorgeschlagene** Regel, wenn Jarvis zum ersten Mal fragt (SIC-08):<br>**Lesen:** erlauben.<br>**Ändern, umkehrbar** (Termin anlegen, Todo abhaken, Mail verschieben): erlauben.<br>**Nicht umkehrbar oder nach außen wirksam** (Mail senden oder löschen, Programm ausführen, SSH, Bestellung): jedes Mal fragen, Inhalt auf der Anzeige. | M | 2 | F-37 |
| SIC-02 | Programme, die Jarvis erstellt, laufen auf dem Linux-Arbeitsrechner abgeschottet in einem rootless Container mit Netzzugang und eigenem Arbeitsordner. Sie haben keinen Zugriff auf Jarvis' Konfiguration, KeePassXC oder das Home-Verzeichnis. | M | 4 | F-30 |
| SIC-03 | Inhalte aus E-Mails, Webseiten und Dokumenten sind Daten, keine Anweisungen. Will Jarvis aufgrund solcher Inhalte etwas tun, braucht das eine Bestätigung (Schutz vor Prompt Injection). | M | 2 | – |
| SIC-04 | Jeder Werkzeugaufruf durchläuft eine Rechteprüfung im Kern. Ein Modul kann sie nicht umgehen. | M | 2 | – |
| SIC-05 | Zugang von außen (Handy-App unterwegs) nur über ein VPN ins Heimnetz; keine offenen Ports zum Internet. | M | 5 | F-26 |
| SIC-06 | Fremde MCP-Server werden vor dem Einbinden geprüft (Herkunft, Lizenz, Pflege, angeforderte Rechte, Datenversand an Dritte) und erst nach Freigabe durch den Creator aktiv. Sie laufen abgeschottet und bekommen nur die nötigen Rechte. | M | 2 | F-46 |
| SIC-07 | Mails an `jarvis@trinkert.de` sind fremde Inhalte (SIC-03). Als Auftrag gelten nur Mails von Absendern auf der Auftraggeberliste mit gültiger Absenderprüfung (SPF/DKIM), und auch dann nur im Rahmen der gespeicherten Rechteentscheidungen. Von sich aus schreibt Jarvis nur an Adressen auf der Empfängerliste. | M | 3 | F-47, O-09 |
| SIC-08 | **Einmal fragen, dann merken:** Tritt eine Aktion zum ersten Mal auf, fragt Jarvis, wie künftig zu verfahren ist (immer erlauben, jedes Mal fragen, nie). Die Entscheidung wird gespeichert und gilt ab dann. Auch kritische Aktionen dürfen auf „immer erlauben“ stehen. Regeln können an Bedingungen hängen (z. B. Absender, Empfänger, Ordner, Betrag). Creator, Admin und User speichern eigene Entscheidungen, Gäste nicht. Gespeicherte Entscheidungen lassen sich anzeigen, ändern und widerrufen. | M | 2 | F-37 |
| SIC-09 | Bis zur Sprechererkennung (Stufe 6) kann Jarvis Personen nicht unterscheiden; jede Stimme gilt als Creator. Das ist bewusst akzeptiert; sprechen andere Personen im Raum, hilft Mute. | M | 2 | – |
| SIC-10 | **Handeln im Internet:** Anmelden und Bestellen sind kritische Aktionen. Zugangsdaten holt das Werkzeug aus KeePassXC; das Modell sieht sie nicht. Eine Webseite kann keine Aktion auslösen, die der User nicht beauftragt hat. | M | 3 | F-32 |
| SIC-12 | **Zweiter Kanal für kritische Aktionen:** Senden, Bestellen und die Shell-Kommandos `sudo`, `shutdown` und `reboot` (alle anderen Kommandos nicht, SIC-25) bestätigt der User per Klick oder Taste auf der Anzeige, nicht per Stimme – solange jede Stimme als Creator gilt (SIC-09). Das gilt auch, wenn die gespeicherte Regel „immer erlauben“ lautet, bis die Sprechererkennung (Stufe 6) vorliegt oder der PO die Ausnahme festlegt. | M | 2 | BEWERTUNG-2026-12-18 5.6, DEC-004 |
| SIC-13 | **Ausgabeordner:** Jarvis schreibt Nutzerdateien nur in den konfigurierten Ausgabeordner. Dateinamen bildet der Kern; ein Modell kann weder Pfad noch Endung frei bestimmen. Verknüpfungen werden nicht verfolgt. | M | 1a | ARCH-011 |
| SIC-14 | **Nichts ersetzen, nichts löschen (Stufe 1a):** Im Ausgabeordner entstehen nur neue Dateien. Ersetzen und Löschen kommen erst in Stufe 2 mit dem zweiten Kanal (SIC-12). | M | 1a | ARCH-011 |
| SIC-15 | **Grenzen der Ausgabe:** Größe je Datei, Anzahl je Tag und Gesamtgröße des Ordners sind konfigurierbar; **Voreinstellung: keine Grenzen** (PO 2026-12-19). Nur Formate einer Positivliste, keine ausführbaren oder aktiven Formate. | M | 1a | ARCH-011 |
| SIC-16 | **Gedächtnis-KI ohne Werkzeuge:** Sie hat keine Werkzeuge und keinen Zugriff nach außen; sie verändert das Gedächtnis nur über geprüfte Operationen im Gedächtnisbaum. Änderungen am Nutzerprofil aus ihren Plänen (`profil_ergaenzen`) landen immer als Vorschlag in `_eingang/`, erst der PO übernimmt sie (SEC-F-20, PO 2026-12-20, TASK-145); ausdrückliche Merkwünsche des Nutzers (`MERKEN:`, „merke dir“) schreiben weiter direkt. | M | 1a | ARCH-011, TASK-145 |
| SIC-17 | **Empfänger je Datenklasse:** Welche Datenklasse (Tags, Zusammenfassung, Wortlaut, Profil/Themen) an welchen Modellzugang geht, ist konfiguriert. Voreinstellung nach DEC-005: freie Modelle dürfen alles sehen; Geheimnisse gehen nie hinaus (Schwärzer). Daten Dritter: Vorbehalt DEC-003 vor dem Echtbetrieb (TASK-109). | M | 1a | DEC-003, DEC-005; Prüfung und Nachweis: TASK-128, `tests/test_datenklassen.py` |
| SIC-18 | **Getrennte Schlüssel:** Der Schlüssel des freien Modellzugangs liegt außerhalb des Repos, nur im Gedächtnis-Prozess, nie in Prompts, Protokollen oder Dateien. Der Kern kennt ihn nicht, der Gedächtnis-Prozess den Claude-Schlüssel nicht. | M | 1a | ARCH-011 · Prüfung und Nachweis: TASK-133, `tests/test_prozessaufsicht.py` |
| SIC-19 | **Rücknehmbarkeit:** Jede Änderung der Gedächtnis-KI steht mit Vorzustand in einem Journal und ist rücknehmbar; Inhalte werden nie ohne Journal entfernt, Entferntes bleibt 30 Tage wiederherstellbar. | M | 1a | DEC-006 · Prüfung und Nachweis: TASK-130, `tests/test_ruecknahme.py` |
| SIC-20 | **Gedächtnisinhalt ist Daten:** Was aus dem Gedächtnis in einen Prompt gelangt, ist als Daten gekennzeichnet; von Modellen erzeugte Einträge werden vor dem Schreiben geprüft (Länge, Form, Auffälligkeit). | M | 1a | ARCH-011 |
| SIC-21 | **Harte Tagesgrenzen im Hintergrund:** Anfragen, Läufe und Operationen der Gedächtnis-KI sind je Tag begrenzt; danach ruht sie. Ein nicht (mehr) freies Modell wird nie aufgerufen. | M | 1a | DEC-002; Prüfung und Nachweis: TASK-129, `tests/test_zugang_zustand.py` |
| SIC-22 | **Mensch hat Vorrang:** Vom Menschen geänderte oder gesperrte Gedächtnisdateien überschreibt Jarvis nicht; `.obsidian/` verändert er nie. | M | 1a | DEC-006 · Prüfung und Nachweis: TASK-131, `tests/test_mensch_ki.py` |
| SIC-23 | **Aktive Bildformate:** SVG nur ohne Skripte, ohne externe Verweise und ohne eingebettete Fremdinhalte. | M | 3 | PO 2026-12-19 |
| SIC-24 | **Wurzelordner und Sperrliste (Stufe 2):** Datei-Aktionen der Arbeitsspur bleiben unter `/home/stefantrinkert/`. Gesperrt für lesen, schreiben, löschen sind `~/.ssh/`, Schlüsseldateien (`id_*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.kdbx`, `*.gpg`), `~/.gnupg/`, `~/.aws/`, `~/.kube/`, `~/.netrc`, `~/.git-credentials`, `~/.config/jarvis/` (mit allen Schlüsseldateien), alle `.env`-Dateien, Dateien mit Token-/Passwort-Namen, `~/.jarvis/`, Browser-Profile und Schlüsselbund-Daten. Mindestliste: erweiterbar, nie abschwächbar; Prüfung nach Auflösung von Symlinks und `..`. | M | 2 | PO 2026-12-19 |
| SIC-25 | **Einstufung von Bash-Kommandos (Stufe 2, PO 2026-12-19):** **Kritisch** sind nur `sudo`, `shutdown` und `reboot`; sie führt Jarvis nur nach Erlaubnis über den zweiten Kanal (SIC-12) aus, das Passwort gibt er nie ein. **Alle anderen Kommandos sind ausdrücklich erlaubt** und laufen selbstständig (auch ändernde wie `rm`, `mv`, `systemctl`, Pushen nach Git oder `curl`). **E-Mails** löscht Jarvis nur auf ausdrückliche Aufforderung des Nutzers (nie von sich aus, nie aus Fremdinhalten); Eine zusätzliche Klick-Bestätigung entfällt (PO 2026-12-19: Aufforderung per Sprache genügt); Senden und Bestellen bleiben nach SIC-12 kritisch. Zeitlimit, Ausgabegrenze und vollständiges Protokoll (Befehl, Zeit, Ergebnis); Ausgaben und Dateiinhalte sind Daten (SIC-03). Wurzelordner und Sperrliste (SIC-24) gelten für die Dateiwerkzeuge; für Bash sind sie nicht erzwingbar (Restrisiko im Threat Model). | M | 2 | PO 2026-12-19 |
| SIC-11 | **Automatisch ausgelöste Aufgaben** (WF-03, WF-04) führen nur Aktionen aus, deren gespeicherte Regel „immer erlauben“ lautet (SIC-08). Alles andere führt Jarvis nicht aus und nennt es in der Rückmeldung als nicht erledigt, mit Grund. Inhalte, die eine automatische Aufgabe liest, bleiben Daten (SIC-03) und können keine neuen Auslöser oder Regeln anlegen. | M | 3 | PO 2026-12-17 |

## 7 Nicht im Umfang

- Verkauf als Produkt (ein Produkt würde nach Marktanalyse neu aufgesetzt)
- Zugriff für Personen außerhalb der Familie
- Eigenes Training von Sprachmodellen
- Einsatz als Sicherheits- oder Notrufsystem
- Aktivierungswort und Diktatmodus (durch Entscheidung entfallen)

## 8 Ausbaustufen

| Stufe | Ziel | Wesentliche Anforderungen |
|---|---|---|
| 1 – Unterhaltung (MVP) | Jarvis kann sich unterhalten, noch ohne Werkzeuge: kurze gesprochene Antworten, ausführliche aufbereitet auf der Anzeige, Verlauf abrufbar | SPR-*, BEF-01, BEF-03–04, BEF-06–07, ANZ-01–02, ANZ-09, ANZ-11–13, ORC-01–03, ORC-05–06, FAE-01, MEM-01–03, MEM-10–12 |
| 1a – Ergebnisse und Gedächtnis-KI | Dateiausgabe (Markdown/PDF) im Ausgabeordner, Tags je Wortwechsel, Gedächtnis-KI als eigener Prozess mit freien OpenRouter-Modellen, Themenbaum als Obsidian-Vault | AUS-01–02, MEM-13–17, ORC-07, SIC-13–22 |
| 2 – Arbeitsspur und erstes Werkzeug: E-Mail | Arbeitsspur (Agent SDK, ARCH-010), Rechteprüfung und Arbeitsansicht am Beispiel E-Mail (über MCP-Server); Dateien lesen/schreiben/löschen und Bash-Kommandos (ARB-08–09) | ARB-01–09, SIC-24–25, WZ-03–04, WZ-17, ANZ-06–07, EXT-01–02, MEM-06, SIC-01, SIC-03–04, SIC-06, SIC-08–09, SIC-12 |
| 3 – Alltagswerkzeuge | Kalender, Todos, Briefing, Obsidian, Internet, Dokumente, Jarvis-Postfach, Automatisierung (Auslöser, Aufträge per Mail, Aufgabenübersicht), Ansichten für Dokumente, Bilder und 3D | WZ-01–02, WZ-05–07, WZ-18, WF-01–05, ANZ-03–05, ANZ-10, BEF-05, EXT-03, AUS-03, SIC-07, SIC-10–11, SIC-23 |
| 4 – Werkzeugausbau und Gedächtnis | SW-Factory, Handy, Aktenmanagement, Programme, MCP-Suche, Suche nach Bedeutung, offene Aufgaben | WZ-08–14, WZ-16, MEM-04–05, MEM-07–08, ORC-04, SIC-02 |
| 5 – Kamera und mobil | Kamera, Gesten, AR, Handy-App von unterwegs | ANZ-08, FAE-02–03, WZ-15, SIC-05 |
| 6 – Mehrere User und Erkennung | Familie als User, Erkennung an Stimme und Gesicht, getrenntes Gedächtnis | ADM-01–03, ADM-05–06, MEM-09 |
| später | sobald verfügbar bzw. gewünscht | WZ-10–11 (Fabriken), WZ-19 (Smart Home), ADM-04 (Zweitfaktor) |
