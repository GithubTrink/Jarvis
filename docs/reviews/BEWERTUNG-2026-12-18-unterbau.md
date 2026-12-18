# Bewertung: Eigenbau oder Claude Code als Unterbau

- **Datum:** 2026-12-18
- **Frage des PO:** Claude Code bringt vieles schon mit. Ist es einfacher und schneller, nur die Ergänzungen zu bauen und Claude Code als Unterbau zu nutzen, oder soll Jarvis vollständig selbst gebaut werden? Gibt es weitere Wege?
- **Grundlage:** Konzept, ARCH-002, Spikes 014/044/063, Codestand `ebe9a0f`; Dokumentation zu Agent SDK, Rechten und `claude -p` (code.claude.com, abgerufen 2026-12-18)
- **Art:** Bewertung ohne eigene Messung. Was nicht belegt ist, steht in Abschnitt 7.

## 1 Empfehlung

Weder das eine noch das andere. Die Frage stellt zwei Dinge gegenüber, die sich kaum überschneiden:

- Was Jarvis **heute hat** (Sprache, Anzeige, Befehle, schneller Dialog), bringt Claude Code nicht mit.
- Was Jarvis **noch fehlt** (Werkzeugschleife, MCP-Anbindung, Rechte, Dateien, Programme, Web, Unteragenten), ist genau das, was Claude Code ist.

Empfohlen wird deshalb ein **zweispuriger Aufbau**: Der vorhandene schnelle Dialog bleibt, und für alles mit Werkzeugen arbeitet die Claude-Code-Laufzeit (Agent SDK) als Arbeiter im Hintergrund. Das ist keine neue Idee, sondern Option C aus ARCH-002, die dort für „vor Stufe 2“ ausdrücklich vorgemerkt ist, mit Messung als Bedingung.

Ein Neuanfang auf Claude Code wäre ein Rückschritt: Er würfe die gemessene Sprachkette weg und gewänne dort nichts. Der reine Eigenbau wäre ab Stufe 3 der Nachbau eines allgemeinen Agenten, also die Wiederholung des Fehlers aus dem ersten Befund in größerem Maßstab.

## 2 Was Jarvis braucht und wer es liefert

| Baustein | Stand in Jarvis | Bringt Claude Code es mit? |
|---|---|---|
| Mikrofon, Echo-Unterdrückung, Sprechpausen, Spracherkennung | gebaut und gemessen (Wortfehler 2,4 %) | nein |
| Sprachausgabe satzweise, Unterbrechen durch Sprechen | gebaut | nein |
| Feste Befehle ohne Modell, Mute | gebaut | nein |
| Anzeige mit Langfassung und Fenstern | gebaut | nein |
| Schneller Dialog (erster Satz nach rund 1 s) | gebaut, gemessen | nein, siehe 4.2 |
| Gedächtnis als Markdown, Verdichtung | gebaut (einfach) | ja (Sitzungen, Verdichtung, Gedächtnisdateien) |
| Werkzeugschleife | fehlt | ja |
| MCP-Server anbinden | fehlt | ja |
| Rechte: erlauben, fragen, verweigern je Aktion | fehlt | ja (Regeln, Hooks, Rückruf an das eigene Programm) |
| Dateien, Shell, Websuche, Seitenabruf | fehlt | ja |
| Unteragenten, größere Modelle für Schweres | nur Eskalation der Antwort | ja |
| Fähigkeiten nachladen (Skills, Plugins) | fehlt | ja |
| Kosten und Monatsbudget | in Arbeit | teilweise (Kosten je Lauf werden gemeldet) |

Die obere Hälfte ist der eigentliche Wert von Jarvis und fertig. Die untere Hälfte ist Massenware und fehlt.

## 3 Kritik am Vorhaben selbst

1. **Der Umfang ist das Hauptrisiko, nicht die Technik.** Sechs Stufen, rund zwanzig Werkzeuge, dazu Kamera, Gesten, Handy-App, mehrere Nutzer. Stufe 1 ist nach drei Tagen fast fertig; die Stufen 3 und 4 sind ein Vielfaches davon. Ohne fertigen Unterbau für Werkzeuge wird daraus ein Mehrjahresprojekt.
2. **Stufe 4 beschreibt Claude Code.** „Programme erstellen und ausführen“, „SW-Factory bedienen“, „MCP-Server suchen und einbinden“, „offene Aufgaben weiterführen“: Das selbst zu bauen heißt, ein schlechteres Claude Code zu schreiben.
3. **Das Antwortformat ist auf Reden gebaut.** Der Orchestrator kennt Befehl oder eine Antwort aus Sprechtext, Anzeige und Meta. Werkzeuge passen dort nicht hinein; Stufe 2 ist in jedem Fall ein Umbau des Kerns.
4. **Das Sicherheitsmodell trägt keine mächtigen Werkzeuge.** Bis Stufe 6 gilt jede Stimme im Raum als Creator, auch für „immer erlauben“. Bei Mail lesen ist das tragbar. Bei Shell, Bestellen und Senden reicht ein Fernseher, ein Gast oder ein Erkennungsfehler. Das gilt für jeden Weg, wird mit einem fertigen Agenten aber sofort real statt erst in Stufe 4.
5. **„Anbieter austauschbar“ kostet mehr, als es bringt.** Für den Dialog ist der Adapter billig und vorhanden. Für eine Werkzeugschleife ist Austauschbarkeit teuer und der Nutzen spekulativ. Das Prinzip sollte nur für die schnelle Spur gelten.

## 4 Die Wege im Vergleich

### 4.1 Weg A – alles selbst auf der Messages-API (heutiger Kurs)

- **Dafür:** volle Kontrolle über Prompt, Kosten und Antwortzeit; ein Prozess, eine Abhängigkeit; Anbieterwechsel bleibt möglich.
- **Dagegen:** Die Schleife selbst ist klein (rund 100 bis 200 Zeilen). Teuer ist alles darum herum: MCP-Client mit Start und Abschottung der Server, Kontextverwaltung bei langen Werkzeugläufen, Datei- und Dokumentwerkzeuge, Programme im Container, Unteragenten, Fehlerbehandlung. Das ist monatelange Arbeit an Dingen, die es fertig gibt.
- **Urteil:** für Stufe 1 richtig entschieden, ab Stufe 3 der langsamste und fehleranfälligste Weg.

### 4.2 Weg B – Claude Code als Unterbau für alles

Jarvis wäre nur noch Sprach- und Anzeigeschicht; jede Äußerung ginge an die Claude-Code-Laufzeit.

- **Dafür:** alle Werkzeuge sofort; Rechte, Sitzungen, Verdichtung, Skills geschenkt.
- **Dagegen:**
  - **Antwortzeit.** Die Laufzeit ist ein eigener Prozess mit eigenem, großem Systemprompt und allen Werkzeugbeschreibungen. Heute liegt das erste Token bei 0,7 s und der erste Satz bei rund 1 s; das Ziel von 2 s ist laut SPIKE-063 schon knapp (Median 1,98 s). Jede zusätzliche Schicht gefährdet es. Nicht gemessen.
  - **Kosten je Wortwechsel.** Der feste Vorspann der Laufzeit wird bei jeder Anfrage mitgeschickt. Mit Zwischenspeicher ist das günstig, aber ein Vielfaches des heutigen schlanken Prompts.
  - **Fremdes Verhalten.** Die Laufzeit lädt ohne Gegenmaßnahme die Einstellungen, Hooks, Skills und MCP-Server aus `~/.claude` und dem Arbeitsordner. Deine Entwicklerumgebung würde in Jarvis hineinwirken. Das lässt sich abschalten, muss aber sauber getrennt werden.
  - **Versionswechsel.** Claude Code ändert sich häufig. Ein Sprachassistent, der sich nach einem Update anders verhält, ist nicht robust. Version festnageln.
  - **Kurze Sprechantworten** müssten gegen einen Vorspann durchgesetzt werden, der für Programmierarbeit im Terminal geschrieben ist.
- **Urteil:** für die Unterhaltung ungeeignet, für Arbeit mit Werkzeugen ideal. Daraus folgt Weg C.

### 4.3 Weg C – zwei Spuren (Empfehlung)

```
Sprache → Befehl? → schnelle Spur (eigener Kern, Haiku, Messages-API)
                         │  Antwort in 1–2 s, Gedächtnis, Anzeige
                         └─ „das braucht Werkzeuge“ → Arbeitsspur
                                Agent SDK als eigener Prozess, eigene Konfiguration
                                MCP-Server, Dateien, Web, Programme
                                Rechte-Rückruf → Jarvis fragt per Stimme
                                Fortschritt und Ergebnis → Anzeige, Kurzfassung gesprochen
```

- Die schnelle Spur bleibt, wie sie ist. Sie entscheidet nur zusätzlich, ob eine Anfrage Arbeit ist, und gibt sie dann ab („Ich kümmere mich darum.“).
- Die Arbeitsspur läuft im Hintergrund und ist unterbrechbar. Wartezeit ist dort annehmbar, weil Jarvis sie ansagt und die Anzeige den Fortschritt zeigt.
- **„Einmal fragen, dann merken“** passt auf das Rechtemodell der Laufzeit: Regeln für erlauben, fragen und verweigern, und für alles Übrige ein Rückruf ins eigene Programm. In diesem Rückruf sitzt Jarvis' Rechteprüfung mit den feinen Bedingungen (Absender, Betrag) und der Frage per Stimme. Verweigern-Regeln gelten laut Dokumentation in jedem Modus.
- **Eigene Module** bleiben MCP-Server mit `module.yaml`; der Modul-Loader erzeugt daraus die Serverliste und die Rechte-Regeln für die Laufzeit.
- **Offene Schwachstelle:** einfache Einzelabfragen wie „Was steht morgen an?“. Über die Arbeitsspur dauern sie vermutlich mehrere Sekunden. Erst messen. Nur wenn es stört, bekommt die schnelle Spur eine kleine eigene Schleife für eine Handvoll lesender Werkzeuge; dieselben MCP-Server bedienen dann beide Spuren.
- **Preis:** zwei Laufzeiten, zwei Abrechnungswege, eine Übergabestelle, die sauber geschnitten sein muss (Auftrag hinein; Fortschritt, Rückfrage, Ergebnis heraus).

### 4.4 Weg D – Managed Agents (Agent läuft bei Anthropic)

Anthropic betreibt Schleife und Arbeitsumgebung. Jarvis' Werkzeuge liegen aber auf dem Laptop und im Heimnetz; dafür bräuchte es eine selbst betriebene Umgebung oder eigene Werkzeuge mit Rückweg. Dazu kommen Laufzeitkosten je Sitzung, Beta-Status und gespeicherte Sitzungsverläufe. Für einen lokalen, privaten Assistenten ohne Vorteil. Nicht weiterverfolgen.

## 5 Weitere Möglichkeiten, die bisher nicht bedacht sind

1. **Vorhandene MCP-Server nutzen statt E-Mail neu zu bauen.** In deiner Claude-Code-Umgebung laufen bereits Server für Thunderbird (Mail, Kalender, Aufgaben, Kontakte) und WhatsApp. Stufe 2 plant E-Mail über eigenes IMAP/SMTP. Mit der Arbeitsspur wäre der Thunderbird-Server der kürzeste Weg zu Stufe 2 und zu Teilen von Stufe 3.
2. **Umgekehrte Richtung als Versuch: Jarvis als Stimme für Claude Code.** Sprache und Anzeige als kleine MCP-Werkzeuge („sprich“, „zeige“) in eine normale Claude-Code-Sitzung hängen. Kein tragfähiger Endzustand (Unterbrechen und Antwortzeit lägen bei Claude Code), aber in einem Tag gebaut und ein guter Test, wie sich Arbeit per Stimme anfühlt.
3. **Abo statt API-Guthaben für die Arbeitsspur.** Laut Dokumentation nutzt `claude -p` ohne den Schalter `--bare` die Abo-Anmeldung; nur der Bare-Modus verlangt einen API-Schlüssel. Schwere Arbeit mit Sonnet oder Opus ginge dann über das Max-Abo und nicht über die 100 USD. Das wäre der größte Kostenhebel des Projekts. Einschränkung: Anthropic erlaubt Dritten nicht, die claude.ai-Anmeldung in eigenen Produkten anzubieten; für dein eigenes, privates Werkzeug auf deinem Rechner ist das vor dem Einbau zu klären (Abschnitt 7).
4. **Fertige Rahmenwerke für Sprachdialoge** (zum Beispiel Pipecat, LiveKit Agents) liefern Sprecherwechsel, Unterbrechen und die Kette aus Erkennung und Ausgabe. Für Jarvis kommt das zu spät: Die Kette ist gebaut und gemessen. Nur dann wieder ansehen, wenn `core/dialog.py` dauerhaft Ärger macht. Aus meinem Wissen, nicht geprüft.
5. **Hardware gegen das Echo-Risiko.** Ein Konferenzlautsprecher mit eingebauter Echo-Unterdrückung steht schon als Ausweg im Konzept. Er macht den heikelsten Teil der Sprachkette robuster als jede Software und kostet wenig.
6. **Kritische Aktionen an einen zweiten Kanal binden.** Solange jede Stimme als Creator gilt: Senden, Löschen, Bestellen und Shell nur mit Bestätigung per Klick auf der Anzeige oder Taste, nicht per Stimme. Wenige Zeilen, schließt die größte Lücke bis Stufe 6.
7. **Stufen neu zuschneiden.** Mit der Arbeitsspur fallen die Stufen 2 bis 4 weitgehend zusammen: Nicht mehr „ein Werkzeug nach dem anderen bauen“, sondern „ein Werkzeug nach dem anderen freigeben“. Der Aufwand je Werkzeug sinkt auf Beschreibung, Rechte und Anzeige.

## 6 Vorschlag für das weitere Vorgehen

1. **Stufe 1 abschließen** wie geplant (Kosten, Verlauf, Sicherung). Nichts daran hängt an dieser Entscheidung.
2. **Ein Spike von ein bis zwei Tagen vor Stufe 2** (in ARCH-002 schon als Bedingung genannt). Aufbau: Agent SDK mit eigener, getrennter Konfiguration, ein MCP-Server (Thunderbird), Auftrag „Was ist heute an Mails gekommen?“ und „Verschiebe die Mail von X“. Gemessen wird:
   - Zeit bis zum ersten verwertbaren Text und bis zum Ergebnis, mit Haiku und Sonnet
   - Kosten je Auftrag
   - ob der Rechte-Rückruf die Frage per Stimme und die gespeicherte Regel trägt
   - ob wirklich nichts aus `~/.claude` hineinwirkt
   - ob Abbrechen per „Stopp“ sauber funktioniert
3. **Danach entscheiden (PO):** Weg C, oder bei schlechten Messwerten Weg A mit kleiner eigener Schleife. Das ist eine Architekturänderung und braucht eine neue ADR.
4. **Unabhängig davon:** Punkt 5.6 (zweiter Kanal für kritische Aktionen) in die Planung von Stufe 2 aufnehmen.

## 7 Was nicht belegt ist

- **Antwortzeit und Kosten der Claude-Code-Laufzeit** sind nicht gemessen. Die Aussagen in 4.2 und 4.3 sind begründete Erwartungen; der Spike klärt sie.
- **Abrechnung über das Abo** (5.3): Belegt ist nur der Satz der Dokumentation, dass der Bare-Modus die Abo-Anmeldung nicht nutzt, und das Verbot für Produkte Dritter. Ob ein dauerhaft laufender privater Assistent darunter zulässig ist und wie er auf die Abo-Grenzen wirkt, habe ich nicht geklärt.
- **Dass der Thunderbird- und der WhatsApp-Server sich aus einer eigenen Laufzeit starten lassen**, ist nicht geprüft; ich sehe sie nur in dieser Sitzung.
- **Streaming von Teilantworten** aus dem Agent SDK (für frühes Sprechen in der Arbeitsspur) habe ich nicht nachgelesen.
- **Pipecat und LiveKit** (5.4) sind aus dem Gedächtnis genannt.

## 8 Entscheidung des PO (2026-12-18)

Weg C ist gewählt (DEC-004, ARCH-010). Angepasst wurden: Konzept (§4, §12, Entscheidung E-60), Anforderungen (Abschnitt 4.5a ARB-01–06, SIC-12, Stufentabelle), Architektur (Leitlinie 7, ARCH-050, P-01), ARCH-002, `docs/third-party.md`, `docs/stufe2/README.md`, Projektbeschreibung. Neue Tickets: SPIKE-104 (Messung vor Stufe 2), TASK-105 (zweiter Kanal), TASK-106 (Port Arbeitsspur), TASK-107 (Rechte-Rückruf, Modul-Loader), STORY-108 (Stufe 2). Stufe 1 (Kosten, Verlauf, Sicherung) läuft unverändert weiter.
