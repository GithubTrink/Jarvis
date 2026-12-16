# Kritische Bestandsaufnahme – Projektbeschreibung Jarvis

> Kritiker-Review in frischem Kontext. Das Dokument ist eine **Empfehlung**, keine Freigabe.

Stand 2026-12-16 · Prüfer: Kritiker-Agent, frischer Kontext · Commit: – (kein Git-Repository)
Quellen: `docs/projekt-beschreibung.md` (60 Z.), `docs/projekt-idee.md`, `docs/requirements.md` (§3–§8), `docs/discovery/konzept.md` (§1.1, §4, §8, §9.8, §10, §11, §12–§15), `docs/discovery/goal.md`, `process-profile.yaml`
Anlass: START.md „Projektbeschreibung ableiten und pflegen“, Schritt 2
Auftrag: Review der abgeleiteten Projektbeschreibung = Empfehlung
Bewusst nicht geprüft: `.env`, `fragen-antworten.md` im Wortlaut, PDF-Erzeugung

Schwere: **muss** (Widerspruch oder falsche Aussage) · **sollte** (Wesentliches fehlt/unklar) · **kann** (Feinschliff)

## Zusammenfassung in 60 Sekunden
Die Beschreibung trifft Kern, Ausbaustufen, Rahmen und Profilwerte (Stufe M, agent-system + desktop, GitHub privat, Timebox 2027-01-31, 5 USD je Ticket) richtig. Die größten Probleme: Das Gedächtnis ist falsch eingestuft. Die Beschreibung und goal.md schieben das Langzeitgedächtnis in eine spätere Stufe, obwohl MEM-02/03/10–12 als Muss in Stufe 1 stehen. Außerdem ist die Datenschutzaussage „bleiben lokal“ irreführend, und die Spracherkennung wird ohne den abgestimmten Ausweg über einen Cloud-Dienst als rein lokal festgelegt. Daneben fehlen einige Punkte aus der Idee (Werkzeugbau, Infrastrukturwissen, vorhandene MCP-Server einbinden, Dokument-/Bildanzeige mit Galerie).

## F-01 — Gedächtnis in Stufe 1 falsch abgebildet [muss]
**Befund.** projekt-beschreibung.md:27 nennt nur „Gesprächsverlauf des Tages“, und :32 stellt „Langzeitgedächtnis“ in Stufe 4. goal.md:33 schließt „Gedächtnis über den Tag hinaus“ aus. Laut requirements.md §8 umfasst Stufe 1 aber MEM-01–03 und MEM-10–12: Langzeitgedächtnis `MEMORY.md`, Nutzerprofil, eine dauerhafte Tageszusammenfassung, eine nächtliche Sicherung und ANZ-13 mit „heute, gestern …“. In Stufe 4 liegt nur MEM-04 (Suche nach Bedeutung).
**Was ändern.** Ergänze im MVP: „Kurz- und Langzeitgedächtnis in lesbaren Markdown-Dateien (`MEMORY.md`, Nutzerprofil); beim Aufräumen nach 10 Min. Pause wird Wichtiges übernommen; dauerhafte Tageszusammenfassungen, Verlauf auch für frühere Tage abrufbar; nächtliche Sicherung aufs Netzlaufwerk.“ Ersetze in Stufe 4 „Langzeitgedächtnis“ durch „Suche im Gedächtnis nach Bedeutung (lokaler Suchindex), Infrastrukturwissen, Vergessen auf Zuruf“. Ändere goal.md:33 in „Suche nach Bedeutung im Gedächtnis (Stufe 4)“, oder der PO legt die Ausnahme bewusst fest.

## F-02 — Datenschutzaussage irreführend [muss]
**Befund.** :44 „personenbezogene Daten (Mails, Termine, Gespräche) bleiben lokal“. Das stimmt nicht. Gesprächsinhalte gehen an die Claude-API, Kalender und WhatsApp liegen bei Dritten, E-53 erlaubt Datenversand an Dritte, Daten werden nächtlich aufs Netzlaufwerk gesichert, und im Ausweichfall geht Audio an eine Cloud-Spracherkennung (NFA-03). Zudem fehlt, dass Tageszusammenfassungen dauerhaft bleiben (konzept §8.3).
**Was ändern.** „Gedächtnis, Verlauf und Protokolle werden lokal unter `~/.local/share/jarvis/` gespeichert, die Sicherung liegt auf dem Netzlaufwerk. Zur Verarbeitung gehen Inhalte an die Claude-API (erlaubt). Audio wird lokal verarbeitet und nur im Debugmodus gespeichert. Wortlaut und technisches Protokoll werden 7 Tage aufbewahrt, Tageszusammenfassungen und Kostensummen dauerhaft.“

## F-03 — Spracherkennung als „lokal“ festgelegt [muss]
**Befund.** :22 und :43 legen „lokale Spracherkennung … auf dem Prozessor“ fest. RB-06/E-11 lassen dagegen „CPU oder Cloud-Dienst“ zu, konzept §4.1 nennt den Cloud-Dienst als Ausweg, und goal.md SPIKE-002 vergleicht ausdrücklich auch einen Cloud-Dienst.
**Was ändern.** „Spracherkennung bevorzugt lokal auf der CPU (Favorit faster-whisper); ein Cloud-Dienst ist der Ausweg, Auswahl per Spike.“

## F-04 — Reaktionszeit: goal.md weicht von den Anforderungen ab [sollte]
**Befund.** goal.md:21 nennt im Mittel ≤ ~3 s. NFA-01 und konzept §4.1 nennen < 2 s bis zum Beginn der Antwort bei einfachen Anfragen (Meldung nach 3 s). Die Beschreibung nennt keinen Wert.
**Was ändern.** Gleiche goal.md an (< 2 s, Zwischenmeldung nach 3 s) oder begründe die Abweichung dort ausdrücklich. Optional: Den Zielwert unter Risiken in der Beschreibung nennen.

## F-05 — Kostenregeln von Stufe 1 fehlen, Budget-Herkunft unklar [sollte]
**Befund.** :45 fehlen die Tagesgrenze von 3 USD (`security.agent_daily_cost_limit`, goal-Kriterium 8) und das Verhalten nach ORC-05 (Warnung bei 80 %, Stopp der Modellaufrufe bei 0, Befehle und Statusleiste laufen weiter). Bei „Max-Plan“ ist unklar, dass es um das **API-Guthaben** der verknüpften API-Organisation geht (E-45). Neben dem Betriebsbudget wirkt die Angabe „5 USD je Ticket“ so, als würde auch die Entwicklung aus diesem Guthaben bezahlt. Laut Profil läuft die Entwicklung aber über das Claude-Abo.
**Was ändern.** „Betrieb: 100 USD API-Guthaben/Monat (Max 5x, verknüpfte API-Organisation), Tagesgrenze 3 USD, Warnung ab 80 %, Stopp bei 0, keine Aufladung. Entwicklung: über das Claude-Abo; autarke Ticketläufe ≤ 5 USD je Ticket.“ Nimm Warnung und Stopp in den MVP auf.

## F-06 — Fehlende Punkte aus der Idee in „Später“ [sollte]
**Befund.** Diese Punkte aus projekt-idee.md fehlen:
- Werkzeugbau, also Jarvis erstellt neue Werkzeuge (Idee :43, WZ-14).
- Infrastrukturwissen `INFRASTRUCTURE.md` (Idee :52, MEM-05).
- Bestehende MCP-Server einbinden, z. B. rea (Idee :47, WZ-17 Muss in Stufe 2: mem0, rea, WhatsApp, Bilderzeugung).
- Anzeige von Docs, PDFs und Bildern, die weitere Fenster öffnet, z. B. Galerie → Bild (Idee :15–16, ANZ-03/04/05 Stufe 3). Die Beschreibung nennt nur „3D-Modelle“.
**Was ändern.**
- Stufe 2 um „vorhandene MCP-Server einbinden (mem0 nur lesend, rea, WhatsApp, Bilderzeugung) nach Prüfung und Freigabe; Module ein-/ausschaltbar“ ergänzen.
- Stufe 3: „Anzeige von PDF, Bildern, SVG, STL/FreeCAD; weitere Fenster wie Galerie → Bild; nummerierte Einträge“.
- Stufe 4: „Werkzeugbau nach Test und Freigabe“, „Infrastrukturwissen“, „Hintergrundaufgaben“, „weitere Workflows, auch zeitgesteuert“.

## F-07 — Erkannter Text: Wortlaut der Idee statt der Entscheidung [sollte]
**Befund.** :40 „nur in einer ersten Debugphase“ übernimmt die Idee. Entschieden ist ein zuschaltbarer Debugmodus („Debug an/aus“, BEF-04), in dem die Statusleiste den erkannten Text zeigt (SPR-03, konzept §10). Im Normalbetrieb ist der Verlauf abrufbar.
**Was ändern.** „Laufende Anzeige des erkannten Textes im Normalbetrieb (nur im zuschaltbaren Debugmodus).“

## F-08 — „Nicht Bestandteil“ unvollständig [sollte]
**Befund.** requirements §7 nennt zusätzlich: eigenes Training von Sprachmodellen, Einsatz als Sicherheits- oder Notrufsystem, Zugriff für Personen außerhalb der Familie. „Betrieb für Dritte“ ist als Formulierung nicht belegt.
**Was ändern.** Übernimm die drei Punkte und ersetze „Betrieb für Dritte“ durch „Zugriff für Personen außerhalb der Familie“.

## F-09 — Wesentliche Stufe-1-Regeln fehlen im MVP [kann]
**Befund.** Im MVP fehlen:
- Nachfragen statt Raten (SPR-07, ORC-03),
- Antwort in zwei Teilen, also Sprechtext und Langfassung (ORC-06),
- Statusleiste mit Antwortmodus und Mute-Zustand, Schrittansicht (ANZ-12),
- weitere Befehle wie Wiederholen, Lauter/Leiser, Hilfe und Befehlsliste (BEF-04/06), kein Befehl zum Beenden,
- Neustart nach Absturz und Weiterlaufen ohne Anzeige (NFA-05), Offline-Verhalten (NFA-06),
- die Regel „Warnungen immer im Sprechtext“ (konzept §13).
**Was ändern.** Ergänze im MVP höchstens einen Sammelpunkt je Thema. Für die Details reicht der Verweis auf requirements §8.

## F-10 — Kleinere Unschärfen [kann]
- :26 „Eskalation … über einen Modell-Adapter“ vermischt zwei Dinge. Der Adapter kapselt den Anbieter (NFA-12), nicht die Eskalation. Vorschlag: „Haiku orchestriert und gibt komplexe oder unsichere Anfragen an Sonnet/Opus ab; der Modellzugang ist gekapselt, damit später andere Anbieter (z. B. OpenRouter) möglich sind.“
- :18 Mausbedienung ist für Stufe 1 nicht gefordert (ANZ-10 erst ab Stufe 3). Der eigene Monitor, den die Anzeige ganz füllen darf (E-18), fehlt.
- :17 Der Gerätename „LAPTOP-STEFAN“ steht in keinem der abgestimmten Dokumente, nur in goal.md und PROJECT_CONTEXT.md. Unschädlich, aber ein Zusatz.
- :31 „Internet“ umfasst laut WZ-06 auch Handeln (Formulare, Anmelden, Bestellen). Ein Hinweis darauf passt zu den Risiken.
- :52 Beim Dauer-Zuhören fehlt der Aspekt, dass bei Cloud-Erkennung fremde Gespräche hinausgehen (konzept §13).
- goal.md:27 nennt N ≥ 10 Messungen, konzept §4.1 nennt 20 eigene Sätze. Angleichen.

## Geprüft ohne Fund
Profilwerte (Stufe M, agent-system + desktop, GitHub privat, Timebox 2027-01-31, 5 USD je Ticket), die Abgrenzung der Ausbaustufen 1–6 und der späteren Fabriken bzw. Smart Home, offene Punkte O-08 bis O-11, Antwortmodi, Befehle Mute/„Jarvis weiter“/Stopp, Statusleiste mit blauem Pulsieren, Aufräumen nach 10 Min., Name „Jarvis“, Lizenzprüfung nur für private Nutzung, `.env`/KeePassXC.

## Vorgeschlagene Reihenfolge
1. F-01 (inkl. goal.md), F-02, F-03
2. F-05, F-04
3. F-06, F-07, F-08
4. F-09, F-10 nach Ermessen

## Entscheidung (PO / Tech Lead)
| Fund | Entscheidung (umsetzen → Ticket / zurückstellen / ablehnen) | Ticket |
|---|---|---|
| F-01 – F-10 | | |
